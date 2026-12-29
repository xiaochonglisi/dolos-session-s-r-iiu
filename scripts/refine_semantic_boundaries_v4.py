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
    r"\btell us your fact\b",
    r"\bthis is [a-z]",
)
END_PATTERNS = (
    r"\btruth or lie\b",
    r"\btrue or lie\b",
    r"\bwhat do you think\b",
    r"\bwhat are you thinking\b",
    r"\bfinal answer\b",
    r"\bplease reveal\b",
    r"\bwere you telling the truth\b",
    r"\bwas (?:it|that) (?:true|the truth|a lie)\b",
    r"\bis .* telling the truth\b",
    r"\bit (?:was|is) (?:true|a lie)\b",
    r"\bit(?:'s| is) (?:true|a lie)\b",
    r"\byou were (?:telling the truth|lying)\b",
    r"\blet(?:'s| us) move on\b",
    r"\bnext up\b",
)


def matches(text: str, patterns: tuple[str, ...]) -> bool:
    value = re.sub(r"\s+", " ", (text or "").lower())
    return any(re.search(pattern, value, flags=re.I) for pattern in patterns)


def main() -> None:
    sessions = read_csv(OUTPUTS / "DOLOS_independent_sessions_v3_semantic.csv")
    assignments = read_csv(OUTPUTS / "DOLOS_independent_semantic_clip_assignments_v3.csv")
    anchors = read_csv(OUTPUTS / "DOLOS_independent_session_anchor_index_v1.csv")
    anchor_by_id = {row["anchor_id"]: row for row in anchors}
    by_session: dict[str, list[dict]] = defaultdict(list)
    for row in assignments:
        by_session[row["semantic_session_id"]].append(row)

    # Direct Wiki-claim matches are independent story-start anchors.
    direct_by_video: dict[str, list[dict]] = defaultdict(list)
    for row in assignments:
        if row["assignment_method"] == "direct_clip_text_match" and row["wiki_claim_sequence"]:
            direct_by_video[row["youtube_id"]].append(row)
    for rows in direct_by_video.values():
        rows.sort(key=lambda row: float(row["clip_start_sec"]))

    asr_cache = {}
    output = []
    for session in sessions:
        sid = session["semantic_session_id"]
        clips = sorted(by_session[sid], key=lambda row: float(row["clip_start_sec"]))
        first_anchor = anchor_by_id[clips[0]["anchor_id"]]
        video_id = session["youtube_id"]
        core_start = float(session["core_start_sec"])
        core_end = float(session["core_end_sec"])
        old_start = float(session["session_start_sec_youtube"])
        old_end = float(session["session_end_sec_youtube"])
        old_start_method = session["boundary_start_method"]
        old_end_method = session["boundary_end_method"]

        if video_id not in asr_cache:
            asr_cache[video_id] = load_asr(first_anchor["raw_asr_path"])
        transcript = asr_cache[video_id]

        direct_here = [row for row in clips if row["assignment_method"] == "direct_clip_text_match" and row["wiki_claim_sequence"]]
        opening_time = min((float(row["clip_start_sec"]) for row in direct_here), default=None)
        claim_key = session["wiki_claim_sequence"]

        new_start = old_start
        new_start_method = old_start_method
        start_evidence = ""
        if old_start_method.startswith("fixed_") and opening_time is not None and transcript:
            candidates = [
                row for row in transcript
                if row["start"] <= opening_time and row["end"] >= opening_time - 90.0 and matches(row["text"], START_PATTERNS)
            ]
            if candidates:
                chosen = candidates[-1]
                new_start = chosen["start"]
                new_start_method = "semantic_start_cue_before_opening_claim"
                start_evidence = chosen["text"]

        next_claim = None
        if claim_key:
            later = [
                row for row in direct_by_video.get(video_id, [])
                if float(row["clip_start_sec"]) > core_end + 1.0 and row["wiki_claim_sequence"] != claim_key
            ]
            if later:
                next_claim = later[0]
        else:
            later = [row for row in direct_by_video.get(video_id, []) if float(row["clip_start_sec"]) > core_end + 1.0]
            if later:
                next_claim = later[0]

        if next_claim and float(next_claim["clip_start_sec"]) > core_end + 300.0:
            next_claim = None

        upper = core_end + 300.0
        if next_claim:
            upper = min(upper, float(next_claim["clip_start_sec"]))
        new_end = old_end
        new_end_method = old_end_method
        end_evidence = ""
        if old_end_method.startswith("fixed_") and transcript:
            candidates = [
                row for row in transcript
                if row["end"] >= core_end and row["start"] <= upper and matches(row["text"], END_PATTERNS)
            ]
            if candidates:
                chosen = candidates[0]
                new_end = max(core_end, chosen["end"] + 5.0)
                new_end_method = "semantic_decision_or_reveal_cue"
                end_evidence = chosen["text"]
            elif next_claim:
                # A different, directly text-matched Wiki claim is a strong
                # upper boundary even when the reveal wording is absent in ASR.
                new_end = max(core_end, float(next_claim["clip_start_sec"]) - 1.0)
                new_end_method = "next_different_claim_start"
                end_evidence = next_claim["clip_text"]

        changed_start = abs(new_start - old_start) > 0.01 or new_start_method != old_start_method
        changed_end = abs(new_end - old_end) > 0.01 or new_end_method != old_end_method
        if changed_start and changed_end:
            status = "refined_both"
        elif changed_start:
            status = "refined_start"
        elif changed_end:
            status = "refined_end"
        else:
            status = "unchanged_no_new_evidence"
        output.append(
            {
                "semantic_session_id": sid,
                "youtube_id": video_id,
                "target_participant": session["target_participant"],
                "wiki_claim_sequence": claim_key,
                "wiki_claim_text": session["wiki_claim_text"],
                "core_start_sec": f"{core_start:.3f}",
                "core_end_sec": f"{core_end:.3f}",
                "old_session_start_sec": f"{old_start:.3f}",
                "new_session_start_sec": f"{new_start:.3f}",
                "old_start_method": old_start_method,
                "new_start_method": new_start_method,
                "start_evidence_text": start_evidence,
                "old_session_end_sec": f"{old_end:.3f}",
                "new_session_end_sec": f"{new_end:.3f}",
                "old_end_method": old_end_method,
                "new_end_method": new_end_method,
                "end_evidence_text": end_evidence,
                "refinement_status": status,
            }
        )

    write_csv(OUTPUTS / "DOLOS_independent_session_boundary_refinements_v4.csv", output, list(output[0]))
    summary = {
        "stage": "independent_semantic_boundary_refinement_v4",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generation_used_old_session_annotations": False,
        "sessions": len(output),
        "refinement_status": dict(Counter(row["refinement_status"] for row in output)),
        "new_start_methods": dict(Counter(row["new_start_method"] for row in output)),
        "new_end_methods": dict(Counter(row["new_end_method"] for row in output)),
        "remaining_fixed_start": sum(row["new_start_method"].startswith("fixed_") for row in output),
        "remaining_fixed_end": sum(row["new_end_method"].startswith("fixed_") for row in output),
        "note": "Only explicit start/reveal cues or the start of a different directly matched claim can replace an existing fixed boundary.",
    }
    (WORK / "independent_semantic_boundary_checkpoint_v4.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
