from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
WORK = ROOT / "work"


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(OUTPUTS / name, dtype=str).fillna("")


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = [
        "priority", "asset", "record_id", "issue_type", "legacy_session_id",
        "v10_claim_session_id", "clip_id", "detail", "suggested_review", "source_diff_file",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def add(queue: list[dict], priority: str, asset: str, record_id: str, issue_type: str,
        legacy_session_id: str = "", v10_claim_session_id: str = "", clip_id: str = "",
        detail: str = "", suggested_review: str = "", source: str = "") -> None:
    queue.append(
        {
            "priority": priority,
            "asset": asset,
            "record_id": record_id,
            "issue_type": issue_type,
            "legacy_session_id": legacy_session_id,
            "v10_claim_session_id": v10_claim_session_id,
            "clip_id": clip_id,
            "detail": detail,
            "suggested_review": suggested_review,
            "source_diff_file": source,
        }
    )


def main() -> None:
    queue = []

    old_cross = load("DOLOS_legacy_session_to_v10_crosswalk_v11.csv")
    for row in old_cross.to_dict("records"):
        change = row["change_type"]
        if change == "one_v10_claim_session":
            continue
        add(
            queue, "A", "legacy_session", row["legacy_session_id"], change,
            row["legacy_session_id"], row["v10_claim_session_ids"], "",
            f"legacy clips={row['legacy_clip_count']}; v10 sessions={row['v10_session_count']}; unmapped={row['unmapped_clip_count']}",
            "check whether the old LLM Session joined different programme claims or whether v10 duplicated a partial/canonical Session",
            "DOLOS_legacy_session_to_v10_crosswalk_v11.csv",
        )

    new_cross = load("DOLOS_v10_to_legacy_session_crosswalk_v11.csv")
    for row in new_cross[new_cross.change_type.eq("v10_merges_multiple_legacy_sessions")].to_dict("records"):
        add(
            queue, "B", "v10_session", row["v10_claim_session_id"], row["change_type"],
            row["legacy_session_ids"], row["v10_claim_session_id"], "",
            f"claim owner={row['claim_owner']}; round={row['wiki_round']}; legacy session count={row['legacy_session_count']}",
            "confirm the legacy fragments are one claim round; then remap dependent IIU/S-R records together",
            "DOLOS_v10_to_legacy_session_crosswalk_v11.csv",
        )

    topics = load("DOLOS_v10_vs_legacy_topic_session_differences_v11.csv")
    for row in topics.to_dict("records"):
        if row["structure_change"] != "legacy_topic_maps_one_v10_session":
            priority = "A"
            issue = row["structure_change"]
        elif row["text_change"] in {"substantial_legacy_text_not_found_in_v10", "legacy_text_missing"}:
            priority = "A"
            issue = row["text_change"]
        elif row["text_change"] == "partial_legacy_text_coverage" or "new_starts_later" in row["boundary_change"]:
            priority = "B"
            issue = row["text_change"] if row["text_change"] == "partial_legacy_text_coverage" else row["boundary_change"]
        else:
            # Expected enlargement to include full interrogation is recorded in
            # the detailed table, but does not need an individual action row.
            continue
        add(
            queue, priority, "legacy_topic_session", row["legacy_topic_id"], issue,
            row["legacy_session_ids"], row["v10_claim_session_ids"], "",
            f"legacy protagonist={row['legacy_protagonist']}; boundary={row['boundary_change']}; text={row['text_change']}; old token coverage={row['legacy_token_coverage_in_v10']}",
            "compare the opening claim, programme-round boundary and transcript text; do not use truth/lie metadata to decide",
            "DOLOS_v10_vs_legacy_topic_session_differences_v11.csv",
        )

    speakers = load("DOLOS_v10_vs_legacy_speaker_differences_v11.csv")
    for row in speakers.to_dict("records"):
        issue = row["difference_type"]
        if issue == "legacy_protagonist_v10_assigns_different_speaker":
            priority = "A"
        elif issue == "legacy_other_v10_assigns_protagonist":
            priority = "B"
        else:
            priority = "C"
        add(
            queue, priority, "speaker_turn", f"{row['legacy_topic_id']}@{row['start_sec']}", issue,
            row["legacy_topic_id"], row["v10_claim_session_id"], "",
            f"legacy role={row['legacy_role']} ({row['legacy_protagonist']}); v10 speaker={row['v10_speaker']}; basis={row['v10_speaker_basis']}; text={row['legacy_text']}",
            "review speaker attribution only; C means evidence gap rather than confirmed error",
            "DOLOS_v10_vs_legacy_speaker_differences_v11.csv",
        )

    iiu_sessions = load("DOLOS_IIU_session_to_v10_crosswalk_v11.csv")
    for row in iiu_sessions.to_dict("records"):
        change = row["change_type"]
        if change == "stable_one_to_one":
            continue
        priority = "A" if change in {"iiu_session_split_across_v10_sessions", "iiu_session_unmapped"} else "B"
        add(
            queue, priority, "iiu_session", row["legacy_iiu_session_id"], change,
            row["legacy_iiu_session_id"], row["v10_claim_session_ids"], "",
            f"clips={row['clip_count']}; new sessions={row['v10_session_count']}; unmapped={row['unmapped_clip_count']}",
            "review session_id first, then only the within-session related_question_id and related_unit_id links",
            "DOLOS_IIU_session_to_v10_crosswalk_v11.csv",
        )

    iiu_questions = load("DOLOS_IIU_question_differences_v11.csv")
    for row in iiu_questions.to_dict("records"):
        issue = row["difference_type"]
        priority = "A" if issue in {"question_text_or_relation_differs", "no_v10_nearest_question", "clip_unmapped_in_v10"} else "B"
        add(
            queue, priority, "iiu_question", row["legacy_question_id"], issue,
            row["legacy_iiu_session_id"], row["v10_claim_session_id"], row["clip_id"],
            f"similarity={row['text_similarity']}; old={row['legacy_question_text']}; v10={row['v10_nearest_question_text']}",
            "check the actual timed dialogue before changing the question link",
            "DOLOS_IIU_question_differences_v11.csv",
        )

    sr = load("DOLOS_SR_session_stimulus_differences_v11.csv")
    for row in sr.to_dict("records"):
        reasons = set(row["difference_types"].split(";"))
        if reasons & {"hash_not_bridged_to_original_clip", "clip_unmapped_in_v10", "legacy_sr_session_split"}:
            priority = "A"
        else:
            priority = "B"
        add(
            queue, priority, "sr_event", row["hashed_clip_id"], row["difference_types"],
            row["legacy_sr_session_id"], row["v10_claim_session_id"], row["original_clip_id"],
            f"old stimulus={row['legacy_stimulus_text']}; v10 question={row['v10_nearest_question_text']}",
            "review stimulus/session grouping; v10 question availability is a candidate, not an automatic replacement",
            "DOLOS_SR_session_stimulus_differences_v11.csv",
        )

    # A source row can surface through more than one comparison branch.  Keep
    # one assistant task per stable action key, preferring the row carrying the
    # most complete context.  This only cleans the handoff queue; source audit
    # tables remain unchanged.
    raw_action_rows = len(queue)
    deduplicated = {}
    for row in queue:
        key = (row["priority"], row["asset"], row["record_id"], row["issue_type"])
        current = deduplicated.get(key)
        completeness = sum(bool(row.get(field)) for field in row) + len(row.get("detail", ""))
        current_completeness = (
            sum(bool(current.get(field)) for field in current) + len(current.get("detail", ""))
            if current else -1
        )
        if completeness > current_completeness:
            deduplicated[key] = row
    queue = list(deduplicated.values())

    priority_rank = {"A": 0, "B": 1, "C": 2}
    queue.sort(key=lambda row: (priority_rank[row["priority"]], row["asset"], row["record_id"]))
    write_csv(OUTPUTS / "DOLOS_legacy_comparison_action_queue_v11.csv", queue)
    write_csv(OUTPUTS / "DOLOS_legacy_comparison_priority_A_v11.csv", [row for row in queue if row["priority"] == "A"])

    counts = Counter((row["priority"], row["asset"]) for row in queue)
    summary = {
        "action_rows": len(queue),
        "raw_action_rows": raw_action_rows,
        "duplicate_rows_removed": raw_action_rows - len(queue),
        "priority_counts": dict(Counter(row["priority"] for row in queue)),
        "priority_asset_counts": {f"{priority}:{asset}": count for (priority, asset), count in sorted(counts.items())},
        "no_automatic_corrections": True,
    }
    (WORK / "legacy_diff_handoff_checkpoint_v11.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
