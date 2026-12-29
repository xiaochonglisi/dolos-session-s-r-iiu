from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime

from build_independent_sessions_v1 import OUTPUTS, WORK, load_asr, read_csv, write_csv


START_PATTERNS = (
    r"\byou(?:'re| are) (?:first|next|up)\b",
    r"\byour turn\b",
    r"\bpossession\b",
    r"\bwould you (?:read|like to read)\b",
    r"\bread (?:the|your) card\b",
    r"\bwhere would you like to start\b",
    r"\bwho would you like to start\b",
    r"\bwhat(?:'s| is) your relationship with\b",
    r"\bwhat is [a-z]+ to you\b",
    r"\bhow do you know [a-z]+\b",
    r"\bcould you explain how you know\b",
    r"\btell us your fact\b",
    r"\bstart(?:ing)? with\b",
    r"\bit is you that is next\b",
    r"\b[a-z]+,? (?:you(?:'re| are)|your|is) next\b",
    r"^\s*next[\s.,!]+[a-z]+\b",
)

END_PATTERNS = (
    r"\btruth or lie\b", r"\btrue or lie\b", r"\bwhat do you think\b",
    r"\bwhat are you thinking\b", r"\bfinal answer\b", r"\bplease reveal\b",
    r"\breveal your true identity\b", r"\bwere you telling the truth\b",
    r"\bare you telling the truth\b", r"\btelling the truth or telling a lie\b",
    r"\bwas (?:it|that) (?:true|the truth|a lie)\b", r"\bis .* telling the truth\b",
    r"\bit (?:was|is) (?:true|a lie|in fact a lie)\b", r"\bit(?:'s| is) (?:true|a lie)\b",
    r"\byou were (?:telling the truth|lying)\b", r"\btell us the truth\b",
    r"\bi(?:'m| am) telling the truth\b", r"\blet(?:'s| us) move on\b",
)

NEXT_STORY_PATTERNS = (
    r"^\s*next[\s.,!]+[a-z]+\b",
    r"\b[a-z]+,? (?:you(?:'re| are)|your|is) next\b",
    r"\bit is you that is next\b",
    r"\bstart(?:ing)? with[\s.,]+[a-z]+\b",
    r"\bbrings us to (?:our|the) final round\b",
    r"\bour final round\b",
    r"\bquick fire lies\b",
    r"\bpossession\b",
)


def matches(text: str, patterns: tuple[str, ...]) -> bool:
    value = re.sub(r"\s+", " ", (text or "").lower()).strip()
    return any(re.search(pattern, value, flags=re.I) for pattern in patterns)


def main() -> None:
    base = read_csv(OUTPUTS / "DOLOS_independent_session_boundary_refinements_v4.csv")
    assignments = read_csv(OUTPUTS / "DOLOS_independent_semantic_clip_assignments_v3.csv")
    anchors = read_csv(OUTPUTS / "DOLOS_independent_session_anchor_index_v1.csv")
    anchor_by_id = {row["anchor_id"]: row for row in anchors}
    by_session: dict[str, list[dict]] = defaultdict(list)
    for row in assignments:
        by_session[row["semantic_session_id"]].append(row)

    asr_cache = {}
    output = []
    for row in base:
        sid = row["semantic_session_id"]
        clips = sorted(by_session[sid], key=lambda item: float(item["clip_start_sec"]))
        first_anchor = anchor_by_id[clips[0]["anchor_id"]]
        video_id = row["youtube_id"]
        if video_id not in asr_cache:
            asr_cache[video_id] = load_asr(first_anchor["raw_asr_path"])
        transcript = asr_cache[video_id]

        core_start = float(row["core_start_sec"])
        core_end = float(row["core_end_sec"])
        start = float(row["new_session_start_sec"])
        end = float(row["new_session_end_sec"])
        start_method = row["new_start_method"]
        end_method = row["new_end_method"]
        start_evidence = row["start_evidence_text"]
        end_evidence = row["end_evidence_text"]
        old_start, old_end = start, end
        old_start_method, old_end_method = start_method, end_method

        direct_here = [item for item in clips if item["assignment_method"] == "direct_clip_text_match"]
        opening_time = min((float(item["clip_start_sec"]) for item in direct_here), default=None)
        if start_method.startswith("fixed_") and opening_time is not None and opening_time <= core_start + 5.0 and transcript:
            cues = [item for item in transcript if item["start"] <= opening_time and item["end"] >= opening_time - 90 and matches(item["text"], START_PATTERNS)]
            if cues:
                chosen = cues[-1]
                start = chosen["start"]
                start_method = "expanded_semantic_start_cue"
                start_evidence = chosen["text"]
            else:
                covering = [item for item in transcript if item["end"] >= opening_time and item["start"] <= opening_time + 2]
                if covering:
                    chosen = covering[0]
                    start = min(opening_time, chosen["start"])
                    start_method = "opening_claim_text_start"
                    start_evidence = chosen["text"]

        if end_method.startswith("fixed_") and transcript:
            upper = core_end + 300.0
            reveals = [item for item in transcript if item["end"] >= core_end and item["start"] <= upper and matches(item["text"], END_PATTERNS)]
            if reveals:
                chosen = reveals[0]
                end = max(core_end, chosen["end"] + 5.0)
                end_method = "expanded_decision_or_reveal_cue"
                end_evidence = chosen["text"]
            else:
                transitions = [
                    item for item in transcript
                    if item["start"] >= core_end + 5.0 and item["start"] <= core_end + 240.0 and matches(item["text"], NEXT_STORY_PATTERNS)
                ]
                if transitions:
                    chosen = transitions[0]
                    end = max(core_end, chosen["start"])
                    end_method = "next_story_or_round_transition"
                    end_evidence = chosen["text"]

        changed_start = abs(start - old_start) > 0.01 or start_method != old_start_method
        changed_end = abs(end - old_end) > 0.01 or end_method != old_end_method
        if changed_start and changed_end:
            status = "refined_both_v5"
        elif changed_start:
            status = "refined_start_v5"
        elif changed_end:
            status = "refined_end_v5"
        else:
            status = "unchanged_from_v4"
        output.append(
            {
                "semantic_session_id": sid,
                "youtube_id": video_id,
                "target_participant": row["target_participant"],
                "wiki_claim_sequence": row["wiki_claim_sequence"],
                "wiki_claim_text": row["wiki_claim_text"],
                "core_start_sec": row["core_start_sec"],
                "core_end_sec": row["core_end_sec"],
                "v4_session_start_sec": f"{old_start:.3f}",
                "new_session_start_sec": f"{start:.3f}",
                "v4_start_method": old_start_method,
                "new_start_method": start_method,
                "start_evidence_text": start_evidence,
                "v4_session_end_sec": f"{old_end:.3f}",
                "new_session_end_sec": f"{end:.3f}",
                "v4_end_method": old_end_method,
                "new_end_method": end_method,
                "end_evidence_text": end_evidence,
                "refinement_status": status,
            }
        )

    write_csv(OUTPUTS / "DOLOS_independent_session_boundary_refinements_v5.csv", output, list(output[0]))
    summary = {
        "stage": "independent_semantic_boundary_refinement_v5",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generation_used_old_session_annotations": False,
        "sessions": len(output),
        "refinement_status": dict(Counter(item["refinement_status"] for item in output)),
        "new_start_methods": dict(Counter(item["new_start_method"] for item in output)),
        "new_end_methods": dict(Counter(item["new_end_method"] for item in output)),
        "remaining_fixed_start": sum(item["new_start_method"].startswith("fixed_") for item in output),
        "remaining_fixed_end": sum(item["new_end_method"].startswith("fixed_") for item in output),
    }
    (WORK / "independent_semantic_boundary_checkpoint_v5.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
