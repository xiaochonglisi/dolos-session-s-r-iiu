from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[1]
OUTPUTS = WORKSPACE / "outputs"
WORK = WORKSPACE / "work"

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "for", "from",
    "had", "has", "have", "he", "her", "his", "i", "in", "is", "it", "me", "my", "of",
    "on", "or", "she", "that", "the", "their", "them", "they", "this", "to", "was", "we",
    "were", "with", "you", "your",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def words(text: str) -> list[str]:
    value = (text or "").lower().replace("’", "'").replace("-", " ")
    value = value.replace("favorite", "favourite").replace("box of shorts", "boxer shorts")
    return re.findall(r"[a-z0-9]+", value)


def content_words(text: str) -> list[str]:
    return [word for word in words(text) if word not in STOPWORDS and len(word) > 1]


def name_match(participant: str, speaker: str) -> float:
    p = words(participant)
    s = words(speaker)
    if not p or not s:
        return 0.0
    aliases = {"lee": "lee mack", "david": "david mitchell", "rob": "rob brydon"}
    p_text = aliases.get(" ".join(p), " ".join(p))
    s_text = " ".join(s)
    if p_text == s_text:
        return 1.0
    if p[-1] == s[-1] or p[0] == s[0]:
        return 0.9
    return SequenceMatcher(None, p_text, s_text).ratio()


def text_match(query: str, candidate: str) -> float:
    q = content_words(query)
    c = content_words(candidate)
    if not q or not c:
        return 0.0
    ratio = SequenceMatcher(None, " ".join(q), " ".join(c)).ratio()
    qset, cset = set(q), set(c)
    recall = len(qset & cset) / len(qset)
    precision = len(qset & cset) / len(cset)
    # Precision is important when a short DOLOS clip contains only the opening
    # fragment of a much longer Wiki claim (common in the Possession round).
    return max(ratio, 0.72 * recall + 0.28 * precision, 0.86 * precision)


def confidence(score: float, high: float = 0.72, medium: float = 0.55) -> str:
    if score >= high:
        return "high"
    if score >= medium:
        return "medium"
    if score >= 0.38:
        return "low"
    return "unmatched"


def strip_outcome_suffix(text: str) -> str:
    return re.sub(r"\s+(?:true|truth|lie)\s*$", "", (text or "").strip(), flags=re.I)


def main() -> None:
    sessions = read_csv(OUTPUTS / "DOLOS_independent_sessions_v1.csv")
    turns = read_csv(OUTPUTS / "DOLOS_independent_session_turns_v1.csv")
    clip_map = read_csv(OUTPUTS / "DOLOS_independent_clip_to_session_v1.csv")
    clip_transcripts = read_csv(OUTPUTS / "DOLOS_existing_clip_transcripts_inventory_v1.csv")
    wiki_items = read_csv(OUTPUTS / "DOLOS_WILTY_Wiki_overview_named_items.csv")

    turns_by_session: dict[str, list[dict]] = defaultdict(list)
    for row in turns:
        turns_by_session[row["session_id"]].append(row)
    clips_by_session: dict[str, list[dict]] = defaultdict(list)
    for row in clip_map:
        clips_by_session[row["session_id"]].append(row)
    transcript_by_anchor = {row["anchor_id"]: row for row in clip_transcripts}
    wiki_by_episode: dict[str, list[dict]] = defaultdict(list)
    for row in wiki_items:
        cleaned = dict(row)
        cleaned["text"] = strip_outcome_suffix(row["text"])
        wiki_by_episode[row["episode_code"]].append(cleaned)

    qa_rows: list[dict] = []
    clip_roles: dict[str, dict] = {}
    enriched_sessions: list[dict] = []

    for session in sessions:
        sid = session["session_id"]
        session_clips = sorted(clips_by_session[sid], key=lambda r: float(r["clip_start_sec"]))
        session_turns = sorted(turns_by_session.get(sid, []), key=lambda r: (float(r["start_sec_youtube"]), float(r["end_sec_youtube"])))
        clip_texts = []
        for clip in session_clips:
            inventory = transcript_by_anchor.get(clip["anchor_id"], {})
            text = inventory.get("clip_transcript_text", "")
            if text:
                clip_texts.append(text)
        combined_clip_text = " ".join(clip_texts)

        candidates = [
            item for item in wiki_by_episode.get(session["actual_episode_code"], [])
            if name_match(session["target_participant"], item["speaker_raw"]) >= 0.75
        ]
        scored = sorted(
            ((text_match(item["text"], combined_clip_text), item) for item in candidates),
            key=lambda pair: pair[0], reverse=True,
        )
        wiki_score, wiki_best = scored[0] if scored else (0.0, None)
        wiki_conf = confidence(wiki_score)
        if wiki_conf == "unmatched":
            wiki_best = None

        qa_count = 0
        opening_claim_count = 0
        for clip in session_clips:
            inventory = transcript_by_anchor.get(clip["anchor_id"], {})
            answer_text = inventory.get("clip_transcript_text", "")
            start = float(clip["clip_start_sec"])
            end = float(clip["clip_end_sec"])

            clip_claim_score = text_match(wiki_best["text"], answer_text) if wiki_best else 0.0
            if wiki_best and clip_claim_score >= 0.55:
                role = "opening_claim"
                opening_claim_count += 1
                question = None
                relation = "claim_statement"
                qa_conf = confidence(clip_claim_score, high=0.75, medium=0.55)
            else:
                prior_questions = [
                    turn for turn in session_turns
                    if turn["is_question_candidate"] == "yes"
                    and float(turn["end_sec_youtube"]) <= start + 1.0
                    and float(turn["end_sec_youtube"]) >= start - 60.0
                ]
                question = prior_questions[-1] if prior_questions else None
                if question and answer_text:
                    gap = max(0.0, start - float(question["end_sec_youtube"]))
                    role = "answer_to_prior_question"
                    relation = "nearest_prior_question_candidate"
                    qa_conf = "high" if gap <= 12 else ("medium" if gap <= 30 else "low")
                    qa_count += 1
                elif answer_text:
                    role = "target_statement_unpaired"
                    relation = "no_question_within_60s"
                    qa_conf = "low"
                else:
                    role = "clip_text_missing"
                    relation = "unresolved"
                    qa_conf = "unresolved"

            clip_roles[clip["clip_id"] + "|" + clip["anchor_id"]] = {
                "role": role,
                "text": answer_text,
                "confidence": qa_conf,
            }
            qa_rows.append(
                {
                    "session_id": sid,
                    "anchor_id": clip["anchor_id"],
                    "clip_id": clip["clip_id"],
                    "participant": session["target_participant"],
                    "clip_start_sec": f"{start:.3f}",
                    "clip_end_sec": f"{end:.3f}",
                    "clip_text": answer_text,
                    "clip_text_role": role,
                    "question_start_sec": question["start_sec_youtube"] if question else "",
                    "question_end_sec": question["end_sec_youtube"] if question else "",
                    "question_text": question["text"] if question else "",
                    "relation": relation,
                    "relation_confidence": qa_conf,
                    "wiki_claim_text": wiki_best["text"] if wiki_best else "",
                    "wiki_claim_clip_match_score": f"{clip_claim_score:.4f}",
                    "generation_basis": "independent clip ASR + independent full transcript + WILTY Wiki; no old Session/S-R/IIU",
                }
            )

        enriched = dict(session)
        enriched.update(
            {
                "clip_transcript_available_count": sum(bool(transcript_by_anchor.get(c["anchor_id"], {}).get("clip_transcript_text")) for c in session_clips),
                "clip_transcript_combined": combined_clip_text,
                "wiki_round": wiki_best["round"] if wiki_best else "",
                "wiki_claim_speaker": wiki_best["speaker_raw"] if wiki_best else "",
                "wiki_claim_text": wiki_best["text"] if wiki_best else "",
                "wiki_claim_match_score": f"{wiki_score:.4f}",
                "wiki_claim_match_confidence": wiki_conf,
                "opening_claim_clip_count": opening_claim_count,
                "qa_pair_candidate_count": qa_count,
                "text_enrichment_status": "enriched" if combined_clip_text else "clip_text_unavailable",
            }
        )
        enriched_sessions.append(enriched)

    enriched_turns = []
    for turn in turns:
        updated = dict(turn)
        overlap_ids = [value.strip() for value in turn["overlapping_clip_ids"].split(";") if value.strip()]
        sid = turn["session_id"]
        matching_clips = [clip for clip in clips_by_session[sid] if clip["clip_id"] in overlap_ids]
        role_records = [clip_roles.get(clip["clip_id"] + "|" + clip["anchor_id"], {}) for clip in matching_clips]
        role_records = [record for record in role_records if record]
        updated["clip_grounded_text"] = " | ".join(record["text"] for record in role_records if record["text"])
        updated["clip_text_roles"] = "; ".join(record["role"] for record in role_records)
        updated["clip_text_role_confidence"] = "; ".join(record["confidence"] for record in role_records)
        if role_records:
            if any(record["role"] == "opening_claim" for record in role_records):
                updated["role_v2"] = "opening_claim_clip_overlap"
            elif any(record["role"] == "answer_to_prior_question" for record in role_records):
                updated["role_v2"] = "target_answer_clip_overlap"
            else:
                updated["role_v2"] = "target_clip_overlap_unpaired"
        else:
            updated["role_v2"] = turn["role"]
        enriched_turns.append(updated)

    write_csv(OUTPUTS / "DOLOS_independent_sessions_v2_text_enriched.csv", enriched_sessions, list(enriched_sessions[0]))
    write_csv(OUTPUTS / "DOLOS_independent_session_turns_v2_text_enriched.csv", enriched_turns, list(enriched_turns[0]))
    write_csv(OUTPUTS / "DOLOS_independent_clip_qa_candidates_v2.csv", qa_rows, list(qa_rows[0]))

    summary = {
        "stage": "independent_session_text_enrichment_v2",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generation_used_old_session_annotations": False,
        "sessions": len(enriched_sessions),
        "sessions_with_clip_text": sum(row["text_enrichment_status"] == "enriched" for row in enriched_sessions),
        "wiki_claim_match_confidence": dict(Counter(row["wiki_claim_match_confidence"] for row in enriched_sessions)),
        "clip_text_roles": dict(Counter(row["clip_text_role"] for row in qa_rows)),
        "qa_relation_confidence": dict(Counter(row["relation_confidence"] for row in qa_rows)),
        "note": "Nearest-question relations remain candidates; role corrections are only promoted where clip-local text exists. Wiki outcome labels are not used.",
    }
    (WORK / "independent_session_text_enrichment_checkpoint_v2.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
