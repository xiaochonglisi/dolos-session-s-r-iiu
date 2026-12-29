from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
WORK = ROOT / "work"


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


def unique(values) -> str:
    result = []
    for value in values:
        for part in str(value or "").split(";"):
            part = part.strip()
            if part and part not in result:
                result.append(part)
    return ";".join(result)


def main() -> None:
    sessions = read_csv(OUTPUTS / "DOLOS_claim_anchored_sessions_v9.csv")
    turns = read_csv(OUTPUTS / "DOLOS_claim_anchored_session_turns_v9.csv")
    clip_map = read_csv(OUTPUTS / "DOLOS_clip_to_claim_session_v9.csv")
    recovery = read_csv(OUTPUTS / "DOLOS_claim_anchored_v9_partial_edit_recovery.csv")
    old_sessions = read_csv(OUTPUTS / "DOLOS_independent_sessions_v8_semantic_merged.csv")
    old_turns = read_csv(OUTPUTS / "DOLOS_independent_session_turns_v8_semantic_merged.csv")

    session_by_id = {row["claim_session_id"]: row for row in sessions}
    old_session_by_id = {row["semantic_session_id"]: row for row in old_sessions}
    old_turns_by_id: dict[str, list[dict]] = defaultdict(list)
    for row in old_turns:
        old_turns_by_id[row["semantic_session_id"]].append(row)

    high = [row for row in recovery if row["recovery_status"] == "recovered_high_cross_version"]
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in high:
        grouped[(row["youtube_id"], row["candidate_claim_session_id"])].append(row)

    partial_sessions = []
    partial_turns = []
    clip_to_partial = {}
    for index, ((video, candidate_id), rows) in enumerate(sorted(grouped.items()), 1):
        partial_id = f"PARTIAL_CLAIM_SESS_{index:04d}"
        candidate = session_by_id[candidate_id]
        old_ids = unique(row["source_v8_session_id"] for row in rows)
        old_id_list = old_ids.split(";")
        relevant_turns = []
        for old_id in old_id_list:
            relevant_turns.extend(old_turns_by_id.get(old_id, []))
        best_by_key = {}
        for turn in relevant_turns:
            key = (turn["start_sec_youtube"], turn["end_sec_youtube"], turn["text"])
            best_by_key.setdefault(key, turn)
        deduped = sorted(best_by_key.values(), key=lambda row: (num(row["start_sec_youtube"]), num(row["end_sec_youtube"])))
        for turn_index, turn in enumerate(deduped, 1):
            partial_turns.append(
                {
                    "claim_session_id": partial_id,
                    "turn_index": turn_index,
                    "start_sec_youtube": turn["start_sec_youtube"],
                    "end_sec_youtube": turn["end_sec_youtube"],
                    "speaker": turn["speaker"],
                    "speaker_confidence": turn["speaker_confidence"],
                    "role": turn["role"],
                    "is_question_candidate": turn["is_question_candidate"],
                    "text": turn["text"],
                    "overlapping_clip_ids": turn["overlapping_clip_ids"],
                    "source": turn["source"],
                    "source_style": turn["source_style"],
                    "claim_owner": candidate["claim_owner"],
                    "wiki_claim_text": candidate["wiki_claim_text"],
                }
            )
        clip_ids = unique(row["clip_ids"] for row in rows)
        for clip_id in clip_ids.split(";"):
            clip_to_partial[clip_id] = partial_id
        old_meta = [old_session_by_id[old_id] for old_id in old_id_list if old_id in old_session_by_id]
        partial_sessions.append(
            {
                **candidate,
                "claim_session_id": partial_id,
                "youtube_id": video,
                "claim_anchor_start_sec_youtube": "",
                "claim_anchor_end_sec_youtube": "",
                "session_end_sec_youtube": f"{max((num(row['end_sec_youtube']) for row in deduped), default=0.0):.3f}",
                "anchor_match_score": min(num(row["dialogue_window_match_score"]) for row in rows),
                "anchor_confidence": "high_cross_version_partial_edit",
                "clip_protagonists": unique(row["clip_protagonists"] for row in rows),
                "clip_count": sum(int(row["clip_count"]) for row in rows),
                "clip_ids": clip_ids,
                "source_v8_session_ids": old_ids,
                "turn_count": len(deduped),
                "question_candidate_count": sum(str(row["is_question_candidate"]).lower() in {"yes", "true"} for row in deduped),
                "transcript_source": unique(row["transcript_source"] for row in old_meta),
                "timeline_confidence": unique(row["timeline_confidence"] for row in old_meta),
                "generation_basis": "cross-version dialogue recovery; claim identity high confidence; opening absent in target edit; no truth labels",
                "claim_anchor_available_in_target_video": "no",
                "canonical_claim_session_reference": candidate_id,
            }
        )

    consolidated_sessions = []
    for row in sessions:
        updated = dict(row)
        updated["claim_anchor_available_in_target_video"] = "yes"
        updated["canonical_claim_session_reference"] = row["claim_session_id"]
        consolidated_sessions.append(updated)
    consolidated_sessions.extend(partial_sessions)
    consolidated_turns = turns + partial_turns

    consolidated_clips = []
    for row in clip_map:
        updated = dict(row)
        partial_id = clip_to_partial.get(row["clip_id"])
        if partial_id:
            partial = next(item for item in partial_sessions if item["claim_session_id"] == partial_id)
            updated["v9_claim_session_id"] = partial_id
            updated["v9_mapping_status"] = "recovered_high_cross_version_partial_edit"
            updated["v9_unresolved_reason"] = ""
            updated["claim_owner"] = partial["claim_owner"]
            updated["wiki_claim_sequence_v9"] = partial["wiki_claim_sequence"]
            updated["wiki_claim_text_v9"] = partial["wiki_claim_text"]
        consolidated_clips.append(updated)

    remaining = [row for row in consolidated_clips if not row["v9_claim_session_id"]]
    write_csv(OUTPUTS / "DOLOS_claim_anchored_sessions_v9_1_consolidated.csv", consolidated_sessions, list(consolidated_sessions[0]))
    write_csv(OUTPUTS / "DOLOS_claim_anchored_session_turns_v9_1_consolidated.csv", consolidated_turns, list(consolidated_turns[0]))
    write_csv(OUTPUTS / "DOLOS_clip_to_claim_session_v9_1_consolidated.csv", consolidated_clips, list(consolidated_clips[0]))
    write_csv(OUTPUTS / "DOLOS_claim_anchored_v9_1_remaining_unresolved.csv", remaining, list(remaining[0]))

    summary = {
        "stage": "claim_sessions_v9_1_consolidated",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "full_claim_anchored_sessions": len(sessions),
        "partial_edit_recovered_sessions": len(partial_sessions),
        "consolidated_sessions": len(consolidated_sessions),
        "directly_mapped_clip_rows": sum(row["v9_mapping_status"] == "mapped_by_claim_interval" for row in consolidated_clips),
        "cross_version_recovered_clip_rows": len(clip_to_partial),
        "remaining_unresolved_clip_rows": len(remaining),
        "remaining_reasons": dict(Counter(row["v9_unresolved_reason"] for row in remaining)),
        "truth_lie_labels_used": False,
    }
    (WORK / "claim_sessions_checkpoint_v9_1.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
