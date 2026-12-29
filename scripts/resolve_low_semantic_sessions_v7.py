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
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "for", "from", "had",
    "has", "have", "he", "her", "his", "i", "in", "is", "it", "me", "my", "of", "on", "or",
    "she", "that", "the", "their", "them", "they", "this", "to", "was", "we", "were", "with",
    "you", "your",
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


def content(text: str) -> list[str]:
    return [word for word in words(text) if word not in STOPWORDS and len(word) > 1]


def norm_name(value: str) -> str:
    text = " ".join(words(value))
    aliases = {
        "lee": "lee mack", "david": "david mitchell", "rob": "rob brydon",
        "carol voderman": "carol vorderman", "russel howard": "russell howard",
        "ronnie corbert": "ronnie corbett", "gabbie": "gabby", "mckinsey": "mackenzie",
        "rod": "rhod", "grey": "greg", "claire": "clare", "jon": "john",
        "catherine": "katherine", "xander": "alexander", "ashley": "aisling", "shawn": "seann",
    }
    text = aliases.get(text, text)
    return " ".join(token for token in text.split() if token not in {"dr", "sir", "dame"})


def name_score(left: str, right: str) -> float:
    a, b = norm_name(left), norm_name(right)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    aa, bb = a.split(), b.split()
    if len(aa) == 1 and aa[0] in bb or len(bb) == 1 and bb[0] in aa:
        return 0.92
    if aa[-1] == bb[-1] or aa[0] == bb[0]:
        return 0.9
    return SequenceMatcher(None, a, b).ratio()


def strip_outcome(text: str) -> str:
    return re.sub(r"\s+(?:true|truth|lie)\s*$", "", (text or "").strip(), flags=re.I)


def match_score(claim: str, window: str) -> float:
    q = content(claim)
    w = content(window)
    if len(q) < 2 or len(w) < 2:
        return 0.0
    qset, wset = set(q), set(w)
    overlap = len(qset & wset)
    recall = overlap / len(qset)
    precision = overlap / len(wset)
    seq = SequenceMatcher(None, " ".join(q), " ".join(w)).ratio()
    return max(seq, 0.78 * recall + 0.22 * precision, 0.88 * precision)


def best_window(claim: str, turns: list[dict]) -> tuple[float, int, int, str]:
    best = (0.0, -1, -1, "")
    texts = [row["text"] for row in turns]
    for start in range(len(texts)):
        combined = ""
        for width in range(1, 7):
            end = start + width
            if end > len(texts):
                break
            combined = (combined + " " + texts[end - 1]).strip()
            score = match_score(claim, combined)
            if score > best[0]:
                best = (score, start, end - 1, combined)
    return best


def main() -> None:
    sessions = read_csv(OUTPUTS / "DOLOS_independent_sessions_v6_team_aware.csv")
    turns = read_csv(OUTPUTS / "DOLOS_independent_session_turns_v6_team_aware.csv")
    wiki = read_csv(OUTPUTS / "DOLOS_WILTY_Wiki_overview_named_items.csv")
    roster = read_csv(OUTPUTS / "DOLOS_WILTY_team_roster_v1.csv")

    turns_by_session: dict[str, list[dict]] = defaultdict(list)
    for row in turns:
        turns_by_session[row["semantic_session_id"]].append(row)
    for rows in turns_by_session.values():
        rows.sort(key=lambda row: int(row["turn_index"]))

    team_by_person_episode = {}
    for row in roster:
        team_by_person_episode[(row["episode_code"], norm_name(row["person"]))] = row["team"]
    wiki_by_episode: dict[str, list[dict]] = defaultdict(list)
    for row in wiki:
        cleaned = dict(row)
        cleaned["text"] = strip_outcome(row["text"])
        wiki_by_episode[row["episode_code"]].append(cleaned)

    result_rows = []
    for session in sessions:
        if session["semantic_confidence"] != "low_temporal_only":
            continue
        sid = session["semantic_session_id"]
        episode = session["actual_episode_code"]
        target = session["target_participant"]
        target_team = session["target_team"]
        candidates = []
        for item in wiki_by_episode.get(episode, []):
            nscore = name_score(target, item["speaker_raw"])
            item_team = team_by_person_episode.get((episode, norm_name(item["speaker_raw"])), "")
            if nscore >= 0.72:
                constraint = "same_person"
            elif target_team and item_team == target_team:
                # Team agreement can keep a candidate for audit, but cannot by
                # itself promote another person's claim to the target.
                constraint = "same_team_only"
            else:
                continue
            score, start, end, window = best_window(item["text"], turns_by_session.get(sid, []))
            candidates.append((score, nscore, constraint, item, start, end, window, item_team))
        candidates.sort(key=lambda value: (value[0], value[1]), reverse=True)
        best = candidates[0] if candidates else None
        second_score = candidates[1][0] if len(candidates) > 1 else 0.0
        if best:
            score, nscore, constraint, item, start, end, window, item_team = best
            margin = score - second_score
            if constraint == "same_person" and score >= 0.75 and margin >= 0.06:
                status = "resolved_high"
            elif constraint == "same_person" and score >= 0.58 and margin >= 0.04:
                status = "resolved_medium"
            elif score >= 0.50:
                status = "ambiguous_candidate"
            else:
                status = "unmatched"
        else:
            score = nscore = margin = second_score = 0.0
            constraint = ""
            item = None
            start = end = -1
            window = item_team = ""
            status = "unmatched"
        turn_rows = turns_by_session.get(sid, [])
        result_rows.append(
            {
                "semantic_session_id": sid,
                "youtube_id": session["youtube_id"],
                "actual_episode_code": episode,
                "target_participant": target,
                "target_team": target_team,
                "resolution_status": status,
                "candidate_constraint": constraint,
                "wiki_claim_sequence": item["sequence"] if item else "",
                "wiki_round": item["round"] if item else "",
                "wiki_claim_speaker": item["speaker_raw"] if item else "",
                "wiki_claim_speaker_team": item_team,
                "wiki_claim_text": item["text"] if item else "",
                "full_transcript_match_score": f"{score:.4f}",
                "person_name_match_score": f"{nscore:.4f}",
                "second_candidate_score": f"{second_score:.4f}",
                "score_margin": f"{margin:.4f}",
                "matched_turn_start_index": turn_rows[start]["turn_index"] if 0 <= start < len(turn_rows) else "",
                "matched_turn_end_index": turn_rows[end]["turn_index"] if 0 <= end < len(turn_rows) else "",
                "matched_window_text": window,
                "generation_basis": "full timed dialogue + target identity/team + Wiki claim text; outcome labels excluded",
            }
        )

    write_csv(OUTPUTS / "DOLOS_low_semantic_session_resolutions_v7.csv", result_rows, list(result_rows[0]))

    resolution_by_session = {row["semantic_session_id"]: row for row in result_rows}
    updated_sessions = []
    for session in sessions:
        updated = dict(session)
        resolution = resolution_by_session.get(session["semantic_session_id"])
        if resolution and resolution["resolution_status"] in {"resolved_high", "resolved_medium"}:
            updated["wiki_round"] = resolution["wiki_round"]
            updated["wiki_claim_sequence"] = resolution["wiki_claim_sequence"]
            updated["wiki_claim_speaker"] = resolution["wiki_claim_speaker"]
            updated["wiki_claim_text"] = resolution["wiki_claim_text"]
            updated["semantic_confidence_v7"] = "high_full_dialogue_match" if resolution["resolution_status"] == "resolved_high" else "medium_full_dialogue_match"
            updated["semantic_resolution_source_v7"] = "full_dialogue_wiki_person_team_match"
        else:
            updated["semantic_confidence_v7"] = session["semantic_confidence"]
            updated["semantic_resolution_source_v7"] = "unchanged"
        updated["semantic_resolution_status_v7"] = resolution["resolution_status"] if resolution else "not_targeted"
        updated_sessions.append(updated)
    write_csv(OUTPUTS / "DOLOS_independent_sessions_v7_semantic_resolved.csv", updated_sessions, list(updated_sessions[0]))

    summary = {
        "stage": "resolve_low_semantic_sessions_v7",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generation_used_old_session_annotations": False,
        "target_low_sessions": len(result_rows),
        "resolution_status": dict(Counter(row["resolution_status"] for row in result_rows)),
        "note": "Only same-person Wiki matches can promote a session. Same-team-only matches remain audit candidates.",
    }
    (WORK / "low_semantic_resolution_checkpoint_v7.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
