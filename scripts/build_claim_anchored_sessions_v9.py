from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
WORK = ROOT / "work"

STOP = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "for", "from",
    "had", "has", "have", "he", "her", "his", "i", "in", "is", "it", "me", "my", "of",
    "on", "or", "she", "that", "the", "their", "them", "they", "this", "to", "was", "we",
    "were", "with", "you", "your", "once", "always",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def num(value, default=0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def tokens(text: str) -> list[str]:
    value = (text or "").lower().replace("’", "'").replace("-", " ")
    value = re.sub(r"\[[^\]]+\s+([^\]]+)\]", r"\1", value)
    value = value.replace("favorite", "favourite").replace("cafeteria", "cafetiere")
    return re.findall(r"[a-z0-9]+", value)


def content(text: str) -> list[str]:
    return [word for word in tokens(text) if word not in STOP and len(word) > 1]


def score_text(claim: str, window: str) -> float:
    q, w = content(claim), content(window)
    if len(q) < 2 or len(w) < 2:
        return 0.0
    qs, ws = set(q), set(w)
    overlap = len(qs & ws)
    recall = overlap / len(qs)
    precision = overlap / len(ws)
    seq = SequenceMatcher(None, " ".join(q), " ".join(w)).ratio()
    return max(seq, 0.80 * recall + 0.20 * precision, 0.90 * precision)


def is_question(text: str) -> bool:
    low = (text or "").lower().strip()
    return "?" in low or bool(re.match(r"^(who|what|when|where|why|how|did|do|does|is|are|was|were|can|could|would|have|has)\b", low))


def load_asr(path: str) -> list[dict]:
    if not path:
        return []
    source = Path(path)
    if not source.exists():
        return []
    rows = read_csv(source)
    result = []
    for row in rows:
        start = row.get("start") or row.get("start_sec") or row.get("start_seconds")
        end = row.get("end") or row.get("end_sec") or row.get("end_seconds")
        text = row.get("text") or row.get("plain_text") or row.get("transcript") or row.get("utterance")
        if start not in (None, "") and end not in (None, "") and text:
            result.append({"start": num(start), "end": num(end), "text": text.strip(), "style": ""})
    return result


def build_source(video: str, episode: str, alignment: dict, subs: list[dict], raw_asr_path: str) -> tuple[list[dict], str, str]:
    if alignment.get("alignment_confidence") == "high" and subs:
        offset = num(alignment.get("offset_seconds_subsaga_minus_youtube"))
        rows = [
            {
                "start": num(row["start_seconds"]) - offset,
                "end": num(row["end_seconds"]) - offset,
                "text": row["plain_text"].replace("\n", " ").strip(),
                "style": row.get("style", ""),
            }
            for row in subs
        ]
        return rows, "subsaga_ass_aligned", "high"
    asr = load_asr(raw_asr_path)
    if asr:
        return asr, "youtube_raw_asr", "medium"
    if subs:
        rows = [
            {
                "start": num(row["start_seconds"]),
                "end": num(row["end_seconds"]),
                "text": row["plain_text"].replace("\n", " ").strip(),
                "style": row.get("style", ""),
            }
            for row in subs
        ]
        return rows, "subsaga_ass_same_clock_unverified", "low"
    return [], "none", "unavailable"


def candidate_windows(claim: str, rows: list[dict], limit: int = 30) -> list[dict]:
    query = content(claim)
    query_set = set(query)
    if len(query_set) < 2:
        return []
    candidates = []
    for start in range(len(rows)):
        combined = ""
        for width in range(1, 7):
            end = start + width
            if end > len(rows):
                break
            combined = (combined + " " + rows[end - 1]["text"]).strip()
            window_words = content(combined)
            window_set = set(window_words)
            overlap = len(query_set & window_set)
            if not overlap:
                continue
            recall = overlap / len(query_set)
            precision = overlap / max(1, len(window_set))
            cheap_score = max(0.80 * recall + 0.20 * precision, 0.90 * precision)
            if cheap_score >= 0.16:
                candidates.append(
                    {
                        "cheap_score": cheap_score,
                        "start_index": start,
                        "end_index": end - 1,
                        "start": rows[start]["start"],
                        "end": rows[end - 1]["end"],
                        "text": combined,
                    }
                )
    candidates.sort(key=lambda row: (row["cheap_score"], -row["start"]), reverse=True)
    # Retain diverse timestamps, not six near-identical widths at one location.
    shortlist = []
    for row in candidates:
        if any(abs(row["start"] - other["start"]) < 2.0 for other in shortlist):
            continue
        shortlist.append(row)
        if len(shortlist) >= 80:
            break
    kept = []
    for row in shortlist:
        refined = dict(row)
        refined["score"] = score_text(claim, row["text"])
        if refined["score"] >= 0.22:
            kept.append(refined)
    kept.sort(key=lambda row: (row["score"], -row["start"]), reverse=True)
    kept = kept[:limit]
    return kept


def align_claims(claims: list[dict], rows: list[dict]) -> list[dict]:
    candidates = [candidate_windows(claim["text"], rows) for claim in claims]
    # Beam search enforces programme order while allowing Wiki items that cannot
    # be found in a particular edit to remain unmatched.
    beam = [(0.0, -1.0, [])]
    for claim_candidates in candidates:
        expanded = []
        for total, last_start, path in beam:
            expanded.append((total - 0.05, last_start, path + [None]))
            for candidate in claim_candidates:
                if candidate["start"] <= last_start + 3.0:
                    continue
                reward = candidate["score"] - 0.34
                expanded.append((total + reward, candidate["start"], path + [candidate]))
        expanded.sort(key=lambda item: item[0], reverse=True)
        # Keep score leaders with varied last positions.
        next_beam = []
        for state in expanded:
            if any(abs(state[1] - other[1]) < 1.0 and state[2][-1] is not None for other in next_beam):
                continue
            next_beam.append(state)
            if len(next_beam) >= 250:
                break
        beam = next_beam
    return beam[0][2] if beam else [None] * len(claims)


def unique(values) -> str:
    result = []
    for value in values:
        value = str(value or "").strip()
        if value and value not in result:
            result.append(value)
    return ";".join(result)


def main() -> None:
    old_sessions = read_csv(OUTPUTS / "DOLOS_independent_sessions_v8_semantic_merged.csv")
    clips = read_csv(OUTPUTS / "DOLOS_independent_clip_to_session_v8_semantic_merged.csv")
    wiki = read_csv(OUTPUTS / "DOLOS_WILTY_Wiki_overview_named_items.csv")
    alignments = {row["youtube_id"]: row for row in read_csv(OUTPUTS / "DOLOS_independent_timeline_alignment_v1.csv")}
    anchors = read_csv(OUTPUTS / "DOLOS_independent_session_anchor_index_v1.csv")
    subsaga = read_csv(OUTPUTS / "DOLOS_Subsaga_dialogue_full.csv")

    episode_by_video = {}
    video_by_old_session = {}
    for row in old_sessions:
        episode_by_video[row["youtube_id"]] = row["actual_episode_code"]
        video_by_old_session[row["semantic_session_id"]] = row["youtube_id"]
    raw_path_by_video = {}
    for row in anchors:
        if row.get("raw_asr_path"):
            raw_path_by_video.setdefault(row["youtube_id"], row["raw_asr_path"])
    subs_by_episode = defaultdict(list)
    for row in subsaga:
        subs_by_episode[row["episode_code"]].append(row)
    wiki_by_episode = defaultdict(list)
    for row in wiki:
        if row["row_type"] == "round_guest_identity":
            continue
        wiki_by_episode[row["episode_code"]].append(row)
    for rows in wiki_by_episode.values():
        rows.sort(key=lambda row: int(row["sequence"]))
    clips_by_video = defaultdict(list)
    for row in clips:
        video = video_by_old_session[row["semantic_session_id"]]
        enriched = dict(row)
        enriched["youtube_id"] = video
        clips_by_video[video].append(enriched)

    anchor_audit = []
    session_rows = []
    turn_rows = []
    clip_rows = []
    old_to_new_pairs = defaultdict(set)
    session_counter = 0

    for video in sorted(clips_by_video):
        episode = episode_by_video[video]
        source, transcript_source, timeline_confidence = build_source(
            video,
            episode,
            alignments.get(video, {}),
            subs_by_episode.get(episode, []),
            raw_path_by_video.get(video, ""),
        )
        source.sort(key=lambda row: (row["start"], row["end"]))
        claims = wiki_by_episode.get(episode, [])
        matches = align_claims(claims, source) if source else [None] * len(claims)
        matched_individual = []
        for claim, match in zip(claims, matches):
            confidence = "unmatched"
            if match:
                confidence = "high" if match["score"] >= 0.72 else "medium" if match["score"] >= 0.52 else "low"
                if confidence in {"high", "medium"}:
                    matched_individual.append((claim, match, confidence))
            anchor_audit.append(
                {
                    "youtube_id": video,
                    "actual_episode_code": episode,
                    "wiki_claim_sequence": claim["sequence"],
                    "wiki_round": claim["round"],
                    "claim_owner": claim["speaker_raw"],
                    "wiki_claim_text": claim["text"],
                    "anchor_start_sec_youtube": f"{match['start']:.3f}" if match else "",
                    "anchor_end_sec_youtube": f"{match['end']:.3f}" if match else "",
                    "anchor_match_score": f"{match['score']:.4f}" if match else "0.0000",
                    "anchor_confidence": confidence,
                    "matched_opening_text": match["text"] if match else "",
                    "transcript_source": transcript_source,
                    "timeline_confidence": timeline_confidence,
                }
            )

        # The three competing Connections in "This is My..." form one shared
        # interrogation round. They must not become three separate Sessions.
        groups = []
        connection_items = [item for item in matched_individual if item[0]["round"] == "This is My..."]
        connection_claims_all = [claim for claim in claims if claim["round"] == "This is My..."]
        used_connections = False
        for claim, match, confidence in sorted(matched_individual, key=lambda item: int(item[0]["sequence"])):
            if claim["round"] == "This is My...":
                if used_connections:
                    continue
                used_connections = True
                ordered_matches = sorted(connection_items, key=lambda item: int(item[0]["sequence"]))
                if not ordered_matches:
                    continue
                ordered_claims = sorted(connection_claims_all, key=lambda item: int(item["sequence"]))
                first_by_time = min(ordered_matches, key=lambda item: item[1]["start"])
                groups.append(
                    {
                        "group_key": ";".join(item["sequence"] for item in ordered_claims),
                        "sequence": ";".join(item["sequence"] for item in ordered_claims),
                        "round": "This is My...",
                        "owners": unique(item["speaker_raw"] for item in ordered_claims),
                        "texts": " || ".join(item["text"] for item in ordered_claims),
                        "match": first_by_time[1],
                        "opening_ranges": [(item[1]["start_index"], item[1]["end_index"]) for item in ordered_matches],
                        "confidence": (
                            "high" if len(ordered_matches) == len(ordered_claims) and all(item[2] == "high" for item in ordered_matches)
                            else "medium" if any(item[2] in {"high", "medium"} for item in ordered_matches)
                            else "low"
                        ),
                    }
                )
            else:
                groups.append(
                    {
                        "group_key": claim["sequence"],
                        "sequence": claim["sequence"],
                        "round": claim["round"],
                        "owners": claim["speaker_raw"],
                        "texts": claim["text"],
                        "match": match,
                        "opening_ranges": [(match["start_index"], match["end_index"])],
                        "confidence": confidence,
                    }
                )

        groups.sort(key=lambda item: item["match"]["start"])
        intervals = []
        for index, group in enumerate(groups):
            end = groups[index + 1]["match"]["start"] - 0.001 if index + 1 < len(groups) else (source[-1]["end"] if source else group["match"]["end"])
            intervals.append({**group, "end": end})

        assigned_by_sequence = defaultdict(list)
        for clip in clips_by_video[video]:
            midpoint = (num(clip["clip_start_sec"]) + num(clip["clip_end_sec"])) / 2
            containing = [item for item in intervals if item["match"]["start"] - 2.0 <= midpoint <= item["end"] + 2.0]
            if containing:
                chosen = containing[-1]
                assigned_by_sequence[chosen["group_key"]].append(clip)
            else:
                # No reliable claim anchor covers this clip. Preserve it as an
                # unresolved row instead of forcing a claim.
                clip_rows.append(
                    {
                        **clip,
                        "actual_episode_code": episode,
                        "v9_claim_session_id": "",
                        "v9_mapping_status": "unresolved_no_claim_interval",
                        "v9_unresolved_reason": (
                            "no_timed_transcript_source"
                            if not source else "claim_opening_not_reliably_located_in_this_video_edit"
                        ),
                        "v9_transcript_source": transcript_source,
                        "v9_timeline_confidence": timeline_confidence,
                        "claim_owner": "",
                        "wiki_claim_sequence_v9": "",
                        "wiki_claim_text_v9": "",
                    }
                )

        interval_by_sequence = {item["group_key"]: item for item in intervals}
        for sequence, assigned_clips in sorted(assigned_by_sequence.items(), key=lambda pair: interval_by_sequence[pair[0]]["match"]["start"]):
            interval = interval_by_sequence[sequence]
            match = interval["match"]
            anchor_confidence = interval["confidence"]
            session_end = interval["end"]
            claim_owner = interval["owners"]
            claim_text = interval["texts"]
            session_counter += 1
            sid = f"CLAIM_SESS_{session_counter:04d}"
            participants = unique(clip["participant"] for clip in assigned_clips)
            clip_ids = unique(clip["clip_id"] for clip in assigned_clips)
            old_ids = unique(clip["semantic_session_id"] for clip in assigned_clips)
            selected = [row for row in source if row["end"] >= match["start"] and row["start"] <= session_end]
            for turn_index, row in enumerate(selected, 1):
                overlaps = [
                    clip for clip in assigned_clips
                    if min(row["end"], num(clip["clip_end_sec"])) > max(row["start"], num(clip["clip_start_sec"]))
                ]
                source_index = source.index(row)
                opening = any(left <= source_index <= right for left, right in interval["opening_ranges"])
                if opening:
                    speaker = claim_owner if ";" not in claim_owner else "CLAIM_OWNER_SET"
                    speaker_confidence = "wiki_claim_anchor_high" if anchor_confidence == "high" else "wiki_claim_anchor_medium"
                    role = "opening_claim"
                elif overlaps:
                    overlap_people = unique(clip["participant"] for clip in overlaps)
                    speaker = overlap_people if ";" not in overlap_people else "MULTIPLE_CLIP_PROTAGONISTS"
                    speaker_confidence = "dolos_clip_overlap_high"
                    role = "clip_protagonist_response_or_statement"
                else:
                    speaker = "OTHER_UNKNOWN"
                    speaker_confidence = "unknown"
                    role = "question_candidate" if is_question(row["text"]) else "session_dialogue"
                turn_rows.append(
                    {
                        "claim_session_id": sid,
                        "turn_index": turn_index,
                        "start_sec_youtube": f"{row['start']:.3f}",
                        "end_sec_youtube": f"{row['end']:.3f}",
                        "speaker": speaker,
                        "speaker_confidence": speaker_confidence,
                        "role": role,
                        "is_question_candidate": "yes" if is_question(row["text"]) else "no",
                        "text": row["text"],
                        "overlapping_clip_ids": unique(clip["clip_id"] for clip in overlaps),
                        "source": transcript_source,
                        "source_style": row.get("style", ""),
                        "claim_owner": claim_owner,
                        "wiki_claim_text": claim_text,
                    }
                )
            session_rows.append(
                {
                    "claim_session_id": sid,
                    "youtube_id": video,
                    "actual_episode_code": episode,
                    "wiki_claim_sequence": interval["sequence"],
                    "wiki_round": interval["round"],
                    "claim_owner": claim_owner,
                    "wiki_claim_text": claim_text,
                    "claim_anchor_start_sec_youtube": f"{match['start']:.3f}",
                    "claim_anchor_end_sec_youtube": f"{match['end']:.3f}",
                    "session_end_sec_youtube": f"{session_end:.3f}",
                    "anchor_match_score": f"{match['score']:.4f}",
                    "anchor_confidence": anchor_confidence,
                    "clip_protagonists": participants,
                    "clip_count": len(assigned_clips),
                    "clip_ids": clip_ids,
                    "source_v8_session_ids": old_ids,
                    "turn_count": len(selected),
                    "question_candidate_count": sum(is_question(row["text"]) for row in selected),
                    "transcript_source": transcript_source,
                    "timeline_confidence": timeline_confidence,
                    "generation_basis": "episode-level Wiki claim anchor -> full timed Q/A interval -> DOLOS clip placement; no truth labels",
                }
            )
            for clip in assigned_clips:
                old_to_new_pairs[clip["semantic_session_id"]].add(sid)
                clip_rows.append(
                    {
                        **clip,
                        "actual_episode_code": episode,
                        "v9_claim_session_id": sid,
                        "v9_mapping_status": "mapped_by_claim_interval",
                        "v9_unresolved_reason": "",
                        "v9_transcript_source": transcript_source,
                        "v9_timeline_confidence": timeline_confidence,
                        "claim_owner": claim_owner,
                        "wiki_claim_sequence_v9": interval["sequence"],
                        "wiki_claim_text_v9": claim_text,
                    }
                )

    crosswalk = []
    for old in old_sessions:
        ids = sorted(old_to_new_pairs.get(old["semantic_session_id"], set()))
        crosswalk.append(
            {
                "v8_semantic_session_id": old["semantic_session_id"],
                "v9_claim_session_ids": ";".join(ids),
                "v9_session_count": len(ids),
                "change_type": "unmapped" if not ids else "one_to_one" if len(ids) == 1 else "v8_split_across_claims",
            }
        )

    write_csv(OUTPUTS / "DOLOS_WILTY_claim_anchor_audit_v9.csv", anchor_audit, list(anchor_audit[0]))
    write_csv(OUTPUTS / "DOLOS_claim_anchored_sessions_v9.csv", session_rows, list(session_rows[0]))
    write_csv(OUTPUTS / "DOLOS_claim_anchored_session_turns_v9.csv", turn_rows, list(turn_rows[0]))
    write_csv(OUTPUTS / "DOLOS_clip_to_claim_session_v9.csv", clip_rows, list(clip_rows[0]))
    unresolved_clip_rows = [row for row in clip_rows if row["v9_mapping_status"] != "mapped_by_claim_interval"]
    write_csv(
        OUTPUTS / "DOLOS_claim_anchored_v9_unresolved_clips.csv",
        unresolved_clip_rows,
        list(unresolved_clip_rows[0]),
    )
    write_csv(OUTPUTS / "DOLOS_v8_to_v9_session_crosswalk.csv", crosswalk, list(crosswalk[0]))

    summary = {
        "stage": "claim_anchored_sessions_v9",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "videos": len(clips_by_video),
        "wiki_claim_anchor_attempts": len(anchor_audit),
        "claim_anchor_confidence": dict(Counter(row["anchor_confidence"] for row in anchor_audit)),
        "output_claim_sessions_with_dolos_clips": len(session_rows),
        "clip_rows": len(clip_rows),
        "clip_mapping_status": dict(Counter(row["v9_mapping_status"] for row in clip_rows)),
        "unresolved_reasons": dict(Counter(row["v9_unresolved_reason"] for row in unresolved_clip_rows)),
        "v8_crosswalk_change_type": dict(Counter(row["change_type"] for row in crosswalk)),
        "truth_lie_labels_used": False,
        "old_session_annotations_used": False,
    }
    (WORK / "claim_anchored_sessions_checkpoint_v9.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
