from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime

from build_independent_sessions_v1 import (
    OUTPUTS,
    WORK,
    choose_boundaries,
    is_question,
    load_asr,
    overlap_seconds,
    read_csv,
    write_csv,
)


def main(boundary_refinement_path=None, output_suffix: str = "v3_semantic") -> None:
    plans = read_csv(OUTPUTS / "DOLOS_independent_semantic_session_plan_v3.csv")
    assignments = read_csv(OUTPUTS / "DOLOS_independent_semantic_clip_assignments_v3.csv")
    anchors = read_csv(OUTPUTS / "DOLOS_independent_session_anchor_index_v1.csv")
    alignments = {row["youtube_id"]: row for row in read_csv(OUTPUTS / "DOLOS_independent_timeline_alignment_v1.csv")}
    subsaga = read_csv(OUTPUTS / "DOLOS_Subsaga_dialogue_full.csv")
    qa_rows = read_csv(OUTPUTS / "DOLOS_independent_clip_qa_candidates_v2.csv")
    boundary_overrides = {}
    if boundary_refinement_path:
        boundary_overrides = {
            row["semantic_session_id"]: row for row in read_csv(boundary_refinement_path)
        }

    assignment_by_session: dict[str, list[dict]] = defaultdict(list)
    for row in assignments:
        assignment_by_session[row["semantic_session_id"]].append(row)
    anchor_by_id = {row["anchor_id"]: row for row in anchors}
    qa_by_anchor = {row["anchor_id"]: row for row in qa_rows}
    subs_by_episode: dict[str, list[dict]] = defaultdict(list)
    for row in subsaga:
        subs_by_episode[row["episode_code"]].append(row)

    asr_cache = {}
    session_rows = []
    turn_rows = []
    clip_map_rows = []
    issue_rows = []

    for plan in plans:
        sid = plan["semantic_session_id"]
        clips = sorted(assignment_by_session[sid], key=lambda row: float(row["clip_start_sec"]))
        first_anchor = anchor_by_id[clips[0]["anchor_id"]]
        video_id = plan["youtube_id"]
        episode = plan["actual_episode_code"]
        participant = plan["target_participant"]
        core_start = float(plan["core_start_sec"])
        core_end = float(plan["core_end_sec"])

        if video_id not in asr_cache:
            asr_cache[video_id] = load_asr(first_anchor["raw_asr_path"])
        asr = asr_cache[video_id]
        start, end, start_method, end_method = choose_boundaries(core_start, core_end, asr)
        if sid in boundary_overrides:
            override = boundary_overrides[sid]
            start = float(override["new_session_start_sec"])
            end = float(override["new_session_end_sec"])
            start_method = override["new_start_method"]
            end_method = override["new_end_method"]
        alignment = alignments[video_id]

        source_rows = []
        transcript_source = "none"
        timeline_confidence = "unavailable"
        if alignment["alignment_confidence"] == "high":
            offset = float(alignment["offset_seconds_subsaga_minus_youtube"])
            source_rows = [
                {
                    "start": float(row["start_seconds"]) - offset,
                    "end": float(row["end_seconds"]) - offset,
                    "text": row["plain_text"].replace("\n", " ").strip(),
                    "source": "subsaga_ass_aligned",
                    "source_style": row["style"],
                }
                for row in subs_by_episode.get(episode, [])
            ]
            transcript_source = "subsaga_ass_aligned"
            timeline_confidence = "high"
        elif asr:
            source_rows = asr
            transcript_source = "youtube_raw_asr"
            timeline_confidence = "medium"
        elif subs_by_episode.get(episode):
            source_rows = [
                {
                    "start": float(row["start_seconds"]),
                    "end": float(row["end_seconds"]),
                    "text": row["plain_text"].replace("\n", " ").strip(),
                    "source": "subsaga_ass_same_clock_unverified",
                    "source_style": row["style"],
                }
                for row in subs_by_episode[episode]
            ]
            start = max(0.0, core_start - 75.0)
            end = core_end + 90.0
            start_method = "fixed_pre_context_unaligned"
            end_method = "fixed_post_context_unaligned"
            transcript_source = "subsaga_ass_same_clock_unverified"
            timeline_confidence = "low"

        selected = [row for row in source_rows if row["end"] >= start and row["start"] <= end]
        selected.sort(key=lambda row: (row["start"], row["end"]))
        target_turns = 0
        question_turns = 0
        for turn_index, row in enumerate(selected, start=1):
            overlaps = []
            for clip in clips:
                seconds = overlap_seconds(row["start"], row["end"], float(clip["clip_start_sec"]), float(clip["clip_end_sec"]))
                if seconds > 0:
                    overlaps.append((clip, seconds))
            question = is_question(row["text"])
            if question:
                question_turns += 1
            grounded_texts = []
            clip_roles = []
            if overlaps:
                target_turns += 1
                for clip, _ in overlaps:
                    qa = qa_by_anchor.get(clip["anchor_id"], {})
                    grounded_texts.append(qa.get("clip_text", ""))
                    clip_roles.append(qa.get("clip_text_role", "target_clip_overlap"))
                if "opening_claim" in clip_roles:
                    role = "opening_claim_clip_overlap"
                elif "answer_to_prior_question" in clip_roles:
                    role = "target_answer_clip_overlap"
                else:
                    role = "target_clip_overlap_unpaired"
                speaker = participant
                row_duration = max(0.001, row["end"] - row["start"])
                fraction = sum(item[1] for item in overlaps) / row_duration
                speaker_confidence = "medium" if fraction >= 0.8 and len(overlaps) == 1 else "low"
            elif row["end"] <= core_start:
                role = "prior_question" if question else "prior_context"
                speaker = "OTHER_UNKNOWN"
                speaker_confidence = "unknown"
            elif row["start"] >= core_end:
                role = "followup_question" if question else "post_context"
                speaker = "OTHER_UNKNOWN"
                speaker_confidence = "unknown"
            else:
                role = "intervening_question" if question else "intervening_other_speech"
                speaker = "OTHER_UNKNOWN"
                speaker_confidence = "unknown"
            turn_rows.append(
                {
                    "semantic_session_id": sid,
                    "turn_index": turn_index,
                    "start_sec_youtube": f"{row['start']:.3f}",
                    "end_sec_youtube": f"{row['end']:.3f}",
                    "speaker": speaker,
                    "speaker_confidence": speaker_confidence,
                    "role": role,
                    "is_question_candidate": "yes" if question else "no",
                    "text": row["text"],
                    "clip_grounded_text": " | ".join(text for text in grounded_texts if text),
                    "overlapping_clip_ids": "; ".join(item[0]["clip_id"] for item in overlaps),
                    "source": row["source"],
                    "source_style": row.get("source_style", ""),
                    "wiki_claim_text": plan["wiki_claim_text"],
                    "generation_basis": "independent semantic v3; no old Session/S-R/IIU",
                }
            )

        semantic_confidence = plan["semantic_confidence"]
        evidenced_start = start_method in {
            "lexical_start_cue", "semantic_start_cue_before_opening_claim",
            "expanded_semantic_start_cue", "opening_claim_text_start",
        }
        evidenced_end = end_method in {
            "lexical_end_cue", "semantic_decision_or_reveal_cue", "next_different_claim_start",
            "expanded_decision_or_reveal_cue", "next_story_or_round_transition",
        }
        if semantic_confidence == "high" and timeline_confidence == "high" and evidenced_start and evidenced_end:
            final_confidence = "high"
        elif semantic_confidence in {"high", "medium"} and timeline_confidence in {"high", "medium"} and selected:
            final_confidence = "medium"
        elif selected:
            final_confidence = "low"
        else:
            final_confidence = "unresolved"

        session_rows.append(
            {
                **plan,
                "session_start_sec_youtube": f"{start:.3f}",
                "session_end_sec_youtube": f"{end:.3f}",
                "transcript_source": transcript_source,
                "timeline_confidence": timeline_confidence,
                "boundary_start_method": start_method,
                "boundary_end_method": end_method,
                "final_session_confidence": final_confidence,
                "turn_count": len(selected),
                "question_candidate_count": question_turns,
                "target_overlap_turn_count": target_turns,
            }
        )
        for clip in clips:
            qa = qa_by_anchor.get(clip["anchor_id"], {})
            clip_map_rows.append(
                {
                    "anchor_id": clip["anchor_id"],
                    "clip_id": clip["clip_id"],
                    "semantic_session_id": sid,
                    "source_v1_session_id": clip["source_v1_session_id"],
                    "participant": participant,
                    "clip_start_sec": clip["clip_start_sec"],
                    "clip_end_sec": clip["clip_end_sec"],
                    "clip_text": qa.get("clip_text", ""),
                    "clip_text_role": qa.get("clip_text_role", ""),
                    "wiki_claim_text": plan["wiki_claim_text"],
                    "final_session_confidence": final_confidence,
                }
            )
        if not selected:
            issue_rows.append({"semantic_session_id": sid, "issue_type": "no_timed_transcript", "severity": "high", "details": "No safely usable timed transcript."})
        if semantic_confidence.startswith("low") or semantic_confidence.startswith("unresolved"):
            issue_rows.append({"semantic_session_id": sid, "issue_type": "semantic_assignment_not_confirmed", "severity": "medium", "details": semantic_confidence})
        if start_method.startswith("fixed_") or end_method.startswith("fixed_"):
            issue_rows.append({"semantic_session_id": sid, "issue_type": "heuristic_boundary", "severity": "medium", "details": f"start={start_method}; end={end_method}"})

    write_csv(OUTPUTS / f"DOLOS_independent_sessions_{output_suffix}.csv", session_rows, list(session_rows[0]))
    write_csv(OUTPUTS / f"DOLOS_independent_session_turns_{output_suffix}.csv", turn_rows, list(turn_rows[0]))
    write_csv(OUTPUTS / f"DOLOS_independent_clip_to_session_{output_suffix}.csv", clip_map_rows, list(clip_map_rows[0]))
    write_csv(OUTPUTS / f"DOLOS_independent_session_issues_{output_suffix}.csv", issue_rows, ["semantic_session_id", "issue_type", "severity", "details"])

    summary = {
        "stage": f"independent_semantic_sessions_{output_suffix}",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generation_used_old_session_annotations": False,
        "sessions": len(session_rows),
        "turns": len(turn_rows),
        "clips": len(clip_map_rows),
        "final_session_confidence": dict(Counter(row["final_session_confidence"] for row in session_rows)),
        "semantic_confidence": dict(Counter(row["semantic_confidence"] for row in session_rows)),
        "issues": dict(Counter(row["issue_type"] for row in issue_rows)),
        "warning": "High/medium rows are suitable for focused audit; low/unresolved rows remain candidates and are not final truth.",
    }
    (WORK / f"independent_semantic_sessions_checkpoint_{output_suffix}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
