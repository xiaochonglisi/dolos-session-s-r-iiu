from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[1]
OUTPUTS = WORKSPACE / "outputs"
WORK = WORKSPACE / "work"
AUTO_MERGE_MAX_CORE_GAP_SEC = 120.0


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def number(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def unique_join(values, separator: str = ";") -> str:
    seen = []
    for value in values:
        for part in str(value or "").split(separator):
            part = part.strip()
            if part and part not in seen:
                seen.append(part)
    return separator.join(seen)


def main() -> None:
    sessions = read_csv(OUTPUTS / "DOLOS_independent_sessions_v7_semantic_resolved.csv")
    turns = read_csv(OUTPUTS / "DOLOS_independent_session_turns_v6_team_aware.csv")
    clips = read_csv(OUTPUTS / "DOLOS_independent_clip_to_session_v6_team_aware.csv")
    resolutions = read_csv(OUTPUTS / "DOLOS_low_semantic_session_resolutions_v7.csv")

    session_by_id = {row["semantic_session_id"]: row for row in sessions}
    resolved = [row for row in resolutions if row["resolution_status"] in {"resolved_high", "resolved_medium"}]
    grouped: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for row in resolved:
        key = (row["youtube_id"], row["target_participant"], row["wiki_claim_sequence"])
        grouped[key].append(row)

    merge_plan = []
    remap = {sid: sid for sid in session_by_id}
    groups_to_merge: dict[str, list[str]] = {}
    for (youtube_id, target, claim_sequence), rows in grouped.items():
        if len(rows) < 2:
            continue
        rows.sort(key=lambda row: number(session_by_id[row["semantic_session_id"]]["core_start_sec"]))
        ids = [row["semantic_session_id"] for row in rows]
        gaps = []
        for left, right in zip(ids, ids[1:]):
            gaps.append(
                number(session_by_id[right]["core_start_sec"])
                - number(session_by_id[left]["core_end_sec"])
            )
        max_gap = max(gaps) if gaps else 0.0
        same_episode = len({session_by_id[sid]["actual_episode_code"] for sid in ids}) == 1
        auto_merge = same_episode and max_gap <= AUTO_MERGE_MAX_CORE_GAP_SEC
        canonical = ids[0]
        if auto_merge:
            groups_to_merge[canonical] = ids
            for sid in ids:
                remap[sid] = canonical
        first_resolution = rows[0]
        merge_plan.append(
            {
                "youtube_id": youtube_id,
                "actual_episode_code": session_by_id[canonical]["actual_episode_code"],
                "target_participant": target,
                "wiki_claim_sequence": claim_sequence,
                "wiki_claim_text": first_resolution["wiki_claim_text"],
                "member_session_ids": ";".join(ids),
                "member_count": len(ids),
                "core_gap_seconds": f"{max_gap:.3f}",
                "decision": "auto_merge" if auto_merge else "manual_review_long_gap",
                "canonical_session_id": canonical if auto_merge else "",
                "decision_rule": "same video + same target + same Wiki claim; auto only when all adjacent core gaps <= 120 sec",
            }
        )

    # Merge session metadata while retaining the first/earliest ID as a stable anchor.
    members_by_canonical: dict[str, list[str]] = defaultdict(list)
    for sid in session_by_id:
        members_by_canonical[remap[sid]].append(sid)
    merged_sessions = []
    for canonical, ids in members_by_canonical.items():
        rows = [session_by_id[sid] for sid in ids]
        rows.sort(key=lambda row: number(row["core_start_sec"]))
        out = dict(rows[0])
        out["semantic_session_id"] = canonical
        if len(rows) > 1:
            out["core_start_sec"] = f"{min(number(row['core_start_sec']) for row in rows):.3f}"
            out["core_end_sec"] = f"{max(number(row['core_end_sec']) for row in rows):.3f}"
            out["session_start_sec_youtube"] = f"{min(number(row['session_start_sec_youtube']) for row in rows):.3f}"
            out["session_end_sec_youtube"] = f"{max(number(row['session_end_sec_youtube']) for row in rows):.3f}"
            out["clip_ids"] = unique_join(row["clip_ids"] for row in rows)
            out["clip_count"] = len(out["clip_ids"].split(";")) if out["clip_ids"] else 0
            out["source_v1_sessions"] = unique_join(row["source_v1_sessions"] for row in rows)
            out["wiki_round"] = next((row["wiki_round"] for row in rows if row["wiki_round"]), "")
            out["wiki_claim_sequence"] = next((row["wiki_claim_sequence"] for row in rows if row["wiki_claim_sequence"]), "")
            out["wiki_claim_speaker"] = next((row["wiki_claim_speaker"] for row in rows if row["wiki_claim_speaker"]), "")
            out["wiki_claim_text"] = next((row["wiki_claim_text"] for row in rows if row["wiki_claim_text"]), "")
            confidence_values = {row["semantic_confidence_v7"] for row in rows}
            out["semantic_confidence_v7"] = (
                "high_full_dialogue_match" if confidence_values == {"high_full_dialogue_match"}
                else "medium_full_dialogue_match"
            )
        out["v8_member_session_ids"] = ";".join(ids)
        out["v8_merge_status"] = "merged_same_resolved_claim" if len(rows) > 1 else "unchanged"
        out["v8_merge_basis"] = (
            "same video + same target + same Wiki claim + adjacent core gap <= 120 sec"
            if len(rows) > 1 else "not merged"
        )
        merged_sessions.append(out)

    # Merge and deduplicate timed turns. Exact timing/text duplicates are common
    # because the old session windows overlap.
    turns_by_canonical: dict[str, list[dict]] = defaultdict(list)
    confidence_rank = {"high": 5, "explicit": 5, "medium": 4, "team_level": 3, "low": 2, "": 0}
    for row in turns:
        canonical = remap[row["semantic_session_id"]]
        updated = dict(row)
        updated["semantic_session_id"] = canonical
        turns_by_canonical[canonical].append(updated)
    merged_turns = []
    for canonical, rows in turns_by_canonical.items():
        best_by_key = {}
        for row in rows:
            key = (row["start_sec_youtube"], row["end_sec_youtube"], row["text"].strip())
            current = best_by_key.get(key)
            if current is None or confidence_rank.get(row["speaker_confidence"], 1) > confidence_rank.get(current["speaker_confidence"], 1):
                best_by_key[key] = row
            elif current is not None:
                current["overlapping_clip_ids"] = unique_join(
                    [current["overlapping_clip_ids"], row["overlapping_clip_ids"]]
                )
        deduped = sorted(
            best_by_key.values(),
            key=lambda row: (number(row["start_sec_youtube"]), number(row["end_sec_youtube"]), row["text"]),
        )
        for index, row in enumerate(deduped, 1):
            row["turn_index"] = index
            merged_turns.append(row)

    turn_counts = Counter(row["semantic_session_id"] for row in merged_turns)
    question_counts = Counter(
        row["semantic_session_id"] for row in merged_turns if row["is_question_candidate"].lower() == "true"
    )
    target_overlap_counts = Counter(
        row["semantic_session_id"] for row in merged_turns if row["overlapping_clip_ids"].strip()
    )
    for row in merged_sessions:
        sid = row["semantic_session_id"]
        row["turn_count"] = turn_counts[sid]
        row["question_candidate_count"] = question_counts[sid]
        row["target_overlap_turn_count"] = target_overlap_counts[sid]

    resolution_by_id = {row["semantic_session_id"]: row for row in resolutions}
    manual_review_ids = {
        sid
        for row in merge_plan
        if row["decision"] == "manual_review_long_gap"
        for sid in row["member_session_ids"].split(";")
    }
    open_issues = []
    for row in merged_sessions:
        sid = row["semantic_session_id"]
        resolution = resolution_by_id.get(sid, {})
        issues = []
        if row["semantic_confidence_v7"] == "low_temporal_only":
            if resolution.get("resolution_status") == "ambiguous_candidate":
                issues.append("ambiguous_wiki_claim_candidate")
            else:
                issues.append("no_reliable_wiki_claim_match")
        if row["semantic_confidence_v7"] == "unresolved_no_clip_text":
            issues.append("missing_clip_text_semantic_anchor")
        if row["timeline_confidence"] == "low":
            issues.append("low_timeline_confidence")
        elif row["timeline_confidence"] == "unavailable":
            issues.append("timed_source_unavailable")
        if sid in manual_review_ids:
            issues.append("possible_same_claim_split_long_gap")
        if not issues:
            continue
        open_issues.append(
            {
                "semantic_session_id": sid,
                "youtube_id": row["youtube_id"],
                "actual_episode_code": row["actual_episode_code"],
                "target_participant": row["target_participant"],
                "core_start_sec": row["core_start_sec"],
                "core_end_sec": row["core_end_sec"],
                "semantic_confidence_v7": row["semantic_confidence_v7"],
                "semantic_resolution_status_v7": row["semantic_resolution_status_v7"],
                "timeline_confidence": row["timeline_confidence"],
                "issue_types": ";".join(issues),
                "candidate_wiki_claim_sequence": resolution.get("wiki_claim_sequence", ""),
                "candidate_wiki_claim_speaker": resolution.get("wiki_claim_speaker", ""),
                "candidate_wiki_claim_text": resolution.get("wiki_claim_text", ""),
                "candidate_match_score": resolution.get("full_transcript_match_score", ""),
                "candidate_score_margin": resolution.get("score_margin", ""),
                "recommended_action": (
                    "manual transcript/clip review"
                    if "possible_same_claim_split_long_gap" in issues or "ambiguous_wiki_claim_candidate" in issues
                    else "retain unresolved until stronger source is available"
                ),
            }
        )

    merged_clips = []
    for row in clips:
        updated = dict(row)
        updated["source_semantic_session_id_v6"] = row["semantic_session_id"]
        updated["semantic_session_id"] = remap[row["semantic_session_id"]]
        updated["v8_remap_status"] = (
            "remapped_to_merged_session"
            if updated["semantic_session_id"] != updated["source_semantic_session_id_v6"] else "unchanged"
        )
        merged_clips.append(updated)

    merged_sessions.sort(key=lambda row: (row["youtube_id"], number(row["core_start_sec"]), row["semantic_session_id"]))
    merge_plan.sort(key=lambda row: (row["decision"], row["youtube_id"], number(row["core_gap_seconds"])))
    write_csv(OUTPUTS / "DOLOS_independent_semantic_merge_plan_v8.csv", merge_plan, list(merge_plan[0]))
    write_csv(OUTPUTS / "DOLOS_independent_sessions_v8_semantic_merged.csv", merged_sessions, list(merged_sessions[0]))
    write_csv(OUTPUTS / "DOLOS_independent_session_turns_v8_semantic_merged.csv", merged_turns, list(merged_turns[0]))
    write_csv(OUTPUTS / "DOLOS_independent_clip_to_session_v8_semantic_merged.csv", merged_clips, list(merged_clips[0]))
    write_csv(OUTPUTS / "DOLOS_independent_sessions_v8_open_issues.csv", open_issues, list(open_issues[0]))

    summary = {
        "stage": "merge_resolved_semantic_sessions_v8",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "input_sessions": len(sessions),
        "output_sessions": len(merged_sessions),
        "duplicate_resolved_claim_groups": len(merge_plan),
        "auto_merged_groups": sum(row["decision"] == "auto_merge" for row in merge_plan),
        "manual_review_long_gap_groups": sum(row["decision"] != "auto_merge" for row in merge_plan),
        "absorbed_session_count": len(sessions) - len(merged_sessions),
        "output_turns_after_deduplication": len(merged_turns),
        "sessions_with_any_open_issue": len(open_issues),
        "open_issue_types": dict(
            Counter(issue for row in open_issues for issue in row["issue_types"].split(";"))
        ),
        "generation_used_old_session_annotations": False,
        "truth_lie_labels_used": False,
        "rule": "same video, target, and Wiki claim; auto-merge only when adjacent core gap <= 120 seconds",
    }
    (WORK / "semantic_merge_checkpoint_v8.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
