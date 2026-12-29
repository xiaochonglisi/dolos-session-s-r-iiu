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
DIRECT_MATCH_THRESHOLD = 0.55
HIGH_MATCH_THRESHOLD = 0.72
SAME_CLAIM_MAX_GAP = 300.0
CLAIM_PROPAGATION_MAX_GAP = 180.0
TEMPORAL_FALLBACK_GAP = 60.0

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


def text_match(claim: str, clip: str) -> float:
    q = content_words(claim)
    c = content_words(clip)
    if not q or not c:
        return 0.0
    ratio = SequenceMatcher(None, " ".join(q), " ".join(c)).ratio()
    qset, cset = set(q), set(c)
    overlap = len(qset & cset)
    recall = overlap / len(qset)
    precision = overlap / len(cset)
    return max(ratio, 0.72 * recall + 0.28 * precision, 0.86 * precision)


def strip_outcome_suffix(text: str) -> str:
    # Some Wiki overview bullets append the revealed outcome to the prose.
    # It is source metadata, not dialogue, and must not participate in recovery.
    return re.sub(r"\s+(?:true|truth|lie)\s*$", "", (text or "").strip(), flags=re.I)


def direct_claim(clip_text: str, participant: str, episode: str, wiki_by_episode: dict[str, list[dict]]):
    candidates = [row for row in wiki_by_episode.get(episode, []) if name_match(participant, row["speaker_raw"]) >= 0.75]
    scored = sorted(((text_match(row["text"], clip_text), row) for row in candidates), key=lambda item: item[0], reverse=True)
    if not scored or scored[0][0] < DIRECT_MATCH_THRESHOLD:
        return None, scored[0][0] if scored else 0.0
    return scored[0][1], scored[0][0]


def main() -> None:
    anchors = read_csv(OUTPUTS / "DOLOS_independent_session_anchor_index_v1.csv")
    clip_text_rows = read_csv(OUTPUTS / "DOLOS_existing_clip_transcripts_inventory_v1.csv")
    old_map = read_csv(OUTPUTS / "DOLOS_independent_clip_to_session_v1.csv")
    wiki_items = read_csv(OUTPUTS / "DOLOS_WILTY_Wiki_overview_named_items.csv")
    text_by_anchor = {row["anchor_id"]: row for row in clip_text_rows}
    old_session_by_anchor = {row["anchor_id"]: row["session_id"] for row in old_map}
    wiki_by_episode: dict[str, list[dict]] = defaultdict(list)
    for row in wiki_items:
        cleaned = dict(row)
        cleaned["text"] = strip_outcome_suffix(row["text"])
        wiki_by_episode[row["episode_code"]].append(cleaned)

    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for anchor in anchors:
        grouped[(anchor["youtube_id"], anchor["participant"])].append(anchor)

    assignment_rows: list[dict] = []
    provisional_groups: list[list[dict]] = []
    for (video_id, participant), rows in sorted(grouped.items()):
        rows.sort(key=lambda row: (float(row["clip_start_sec"]), float(row["clip_end_sec"]), row["anchor_id"]))
        enriched = []
        for row in rows:
            clip_text = text_by_anchor.get(row["anchor_id"], {}).get("clip_transcript_text", "")
            item, score = direct_claim(clip_text, participant, row["actual_episode_code"], wiki_by_episode)
            enriched.append(
                {
                    **row,
                    "clip_text": clip_text,
                    "direct_item": item,
                    "direct_score": score,
                    "assigned_item": item,
                    "assignment_method": "direct_clip_text_match" if item else "unassigned",
                }
            )

        # Propagate a directly matched opening claim forward through its Q&A,
        # stopping at the next different directly matched claim or a long gap.
        active_item = None
        active_end = None
        for row in enriched:
            start = float(row["clip_start_sec"])
            end = float(row["clip_end_sec"])
            if row["direct_item"]:
                active_item = row["direct_item"]
                active_end = end
            elif active_item and active_end is not None and start - active_end <= CLAIM_PROPAGATION_MAX_GAP:
                row["assigned_item"] = active_item
                row["assignment_method"] = "propagated_from_prior_direct_claim"
                active_end = end
            elif active_item and active_end is not None and start - active_end > CLAIM_PROPAGATION_MAX_GAP:
                active_item = None
                active_end = None

        current: list[dict] = []
        current_group_end = None
        for row in enriched:
            if not current:
                current = [row]
                current_group_end = float(row["clip_end_sec"])
                continue
            previous = current[-1]
            # Use the furthest valid end already seen. One source row has an
            # inverted interval; it must not create a false semantic split.
            gap = float(row["clip_start_sec"]) - float(current_group_end)
            previous_item = previous["assigned_item"]
            current_item = row["assigned_item"]
            if previous_item and current_item:
                same_claim = previous_item["sequence"] == current_item["sequence"] and previous_item["episode_code"] == current_item["episode_code"]
                keep = same_claim and gap <= SAME_CLAIM_MAX_GAP
            elif previous_item or current_item:
                keep = gap <= TEMPORAL_FALLBACK_GAP
            else:
                keep = gap <= TEMPORAL_FALLBACK_GAP
            if keep:
                current.append(row)
                current_group_end = max(float(current_group_end), float(row["clip_end_sec"]))
            else:
                provisional_groups.append(current)
                current = [row]
                current_group_end = float(row["clip_end_sec"])
        if current:
            provisional_groups.append(current)

    provisional_groups.sort(key=lambda group: (group[0]["youtube_id"], float(group[0]["clip_start_sec"]), group[0]["participant"]))
    new_group_by_anchor = {}
    plan_rows = []
    for index, group in enumerate(provisional_groups, start=1):
        group_id = f"SEM_SESS_{index:04d}"
        for row in group:
            new_group_by_anchor[row["anchor_id"]] = group_id
        assigned = [row["assigned_item"] for row in group if row["assigned_item"]]
        claim = assigned[0] if assigned and all(item["sequence"] == assigned[0]["sequence"] for item in assigned) else None
        direct_scores = [row["direct_score"] for row in group if row["direct_item"]]
        if direct_scores and max(direct_scores) >= HIGH_MATCH_THRESHOLD and claim:
            semantic_confidence = "high"
        elif direct_scores and claim:
            semantic_confidence = "medium"
        elif any(row["clip_text"] for row in group):
            semantic_confidence = "low_temporal_only"
        else:
            semantic_confidence = "unresolved_no_clip_text"
        old_sessions = sorted({old_session_by_anchor[row["anchor_id"]] for row in group})
        plan_rows.append(
            {
                "semantic_session_id": group_id,
                "youtube_id": group[0]["youtube_id"],
                "actual_episode_code": group[0]["actual_episode_code"],
                "target_participant": group[0]["participant"],
                "core_start_sec": f"{min(float(r['clip_start_sec']) for r in group):.3f}",
                "core_end_sec": f"{max(float(r['clip_end_sec']) for r in group):.3f}",
                "clip_count": len(group),
                "clip_ids": "; ".join(row["clip_id"] for row in group),
                "source_v1_sessions": "; ".join(old_sessions),
                "wiki_round": claim["round"] if claim else "",
                "wiki_claim_sequence": claim["sequence"] if claim else "",
                "wiki_claim_speaker": claim["speaker_raw"] if claim else "",
                "wiki_claim_text": claim["text"] if claim else "",
                "semantic_confidence": semantic_confidence,
                "generation_basis": "clip-local ASR + DOLOS time/person + Wiki claim text; outcome labels excluded",
            }
        )
        for row in group:
            item = row["assigned_item"]
            assignment_rows.append(
                {
                    "anchor_id": row["anchor_id"],
                    "clip_id": row["clip_id"],
                    "semantic_session_id": group_id,
                    "source_v1_session_id": old_session_by_anchor[row["anchor_id"]],
                    "youtube_id": row["youtube_id"],
                    "participant": row["participant"],
                    "clip_start_sec": row["clip_start_sec"],
                    "clip_end_sec": row["clip_end_sec"],
                    "clip_text": row["clip_text"],
                    "wiki_claim_sequence": item["sequence"] if item else "",
                    "wiki_claim_text": item["text"] if item else "",
                    "direct_match_score": f"{row['direct_score']:.4f}",
                    "assignment_method": row["assignment_method"],
                }
            )

    new_groups_by_old: dict[str, set[str]] = defaultdict(set)
    old_groups_by_new: dict[str, set[str]] = defaultdict(set)
    for row in assignment_rows:
        new_groups_by_old[row["source_v1_session_id"]].add(row["semantic_session_id"])
        old_groups_by_new[row["semantic_session_id"]].add(row["source_v1_session_id"])
    decision_rows = []
    all_pairs = sorted({(row["source_v1_session_id"], row["semantic_session_id"]) for row in assignment_rows})
    for old_id, new_id in all_pairs:
        split = len(new_groups_by_old[old_id]) > 1
        merge = len(old_groups_by_new[new_id]) > 1
        action = "boundary_restructure" if split and merge else ("split" if split else ("merge" if merge else "unchanged"))
        decision_rows.append(
            {
                "source_v1_session_id": old_id,
                "semantic_session_id": new_id,
                "action": action,
                "source_v1_split_into_count": len(new_groups_by_old[old_id]),
                "semantic_session_merged_from_count": len(old_groups_by_new[new_id]),
            }
        )

    write_csv(OUTPUTS / "DOLOS_independent_semantic_clip_assignments_v3.csv", assignment_rows, list(assignment_rows[0]))
    write_csv(OUTPUTS / "DOLOS_independent_semantic_session_plan_v3.csv", plan_rows, list(plan_rows[0]))
    write_csv(OUTPUTS / "DOLOS_independent_semantic_regroup_decisions_v3.csv", decision_rows, list(decision_rows[0]))

    summary = {
        "stage": "independent_semantic_regroup_plan_v3",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generation_used_old_session_annotations": False,
        "source_v1_session_count": len(set(old_session_by_anchor.values())),
        "semantic_session_count": len(plan_rows),
        "semantic_confidence": dict(Counter(row["semantic_confidence"] for row in plan_rows)),
        "direct_clip_claim_matches": sum(row["assignment_method"] == "direct_clip_text_match" for row in assignment_rows),
        "propagated_clip_claim_assignments": sum(row["assignment_method"] == "propagated_from_prior_direct_claim" for row in assignment_rows),
        "regroup_actions": dict(Counter(row["action"] for row in decision_rows)),
        "parameters": {
            "direct_match_threshold": DIRECT_MATCH_THRESHOLD,
            "high_match_threshold": HIGH_MATCH_THRESHOLD,
            "same_claim_max_gap_seconds": SAME_CLAIM_MAX_GAP,
            "claim_propagation_max_gap_seconds": CLAIM_PROPAGATION_MAX_GAP,
            "temporal_fallback_gap_seconds": TEMPORAL_FALLBACK_GAP,
        },
        "note": "This file is a semantic regroup plan. It does not overwrite v1/v2 and should be audited before promoting boundaries to final.",
    }
    (WORK / "independent_semantic_regroup_checkpoint_v3.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
