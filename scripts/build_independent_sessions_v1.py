from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[1]
OUTPUTS = WORKSPACE / "outputs"
WORK = WORKSPACE / "work"
CLUSTER_GAP_SECONDS = 60.0
FALLBACK_PRE_CONTEXT_SECONDS = 75.0
FALLBACK_POST_CONTEXT_SECONDS = 90.0
BOUNDARY_SEARCH_SECONDS = 180.0


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def is_question(text: str) -> bool:
    value = clean(text).lower()
    if not value:
        return False
    if "?" in value:
        return True
    starters = (
        "who ", "what ", "when ", "where ", "why ", "how ", "which ",
        "did ", "do ", "does ", "is ", "are ", "was ", "were ",
        "have ", "has ", "had ", "can ", "could ", "would ", "will ",
        "tell us ", "explain ", "and you ",
    )
    return value.startswith(starters)


START_CUES = (
    "you are first", "you're first", "you are up", "you're up", "your turn",
    "where would you like to start", "who would you like to start", "what have you got",
    "possession", "this is my", "this is ", "read out", "statement from the card",
)
END_CUES = (
    "truth or lie", "true or lie", "what do you think", "what are you thinking",
    "please reveal", "were you telling the truth", "was it true", "was it a lie",
    "it was true", "it was a lie", "next up", "let's move on", "let us move on",
)


def contains_any(text: str, cues: tuple[str, ...]) -> bool:
    value = clean(text).lower()
    return any(cue in value for cue in cues)


def cluster_anchors(anchors: list[dict]) -> list[list[dict]]:
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in anchors:
        grouped[(row["youtube_id"], row["participant"])].append(row)
    clusters: list[list[dict]] = []
    for _, rows in sorted(grouped.items()):
        rows.sort(key=lambda r: (float(r["clip_start_sec"]), float(r["clip_end_sec"]), r["anchor_id"]))
        current: list[dict] = []
        last_end = None
        for row in rows:
            start = float(row["clip_start_sec"])
            end = float(row["clip_end_sec"])
            if current and last_end is not None and start - last_end > CLUSTER_GAP_SECONDS:
                clusters.append(current)
                current = []
            current.append(row)
            last_end = max(last_end if last_end is not None else end, end)
        if current:
            clusters.append(current)
    clusters.sort(key=lambda rs: (rs[0]["youtube_id"], min(float(r["clip_start_sec"]) for r in rs), rs[0]["participant"]))
    return clusters


def load_asr(path: str) -> list[dict]:
    if not path:
        return []
    rows = read_csv(Path(path))
    return [
        {"start": float(r["start_sec"]), "end": float(r["end_sec"]), "text": clean(r["utterance"]), "source": "youtube_raw_asr"}
        for r in rows
    ]


def choose_boundaries(core_start: float, core_end: float, transcript: list[dict]) -> tuple[float, float, str, str]:
    before = [r for r in transcript if r["start"] <= core_start and r["end"] >= core_start - BOUNDARY_SEARCH_SECONDS]
    start_matches = [r for r in before if contains_any(r["text"], START_CUES)]
    if start_matches:
        start = start_matches[-1]["start"]
        start_method = "lexical_start_cue"
    else:
        start = max(0.0, core_start - FALLBACK_PRE_CONTEXT_SECONDS)
        start_method = "fixed_pre_context"

    after = [r for r in transcript if r["end"] >= core_end and r["start"] <= core_end + BOUNDARY_SEARCH_SECONDS]
    end_matches = [r for r in after if contains_any(r["text"], END_CUES)]
    if end_matches:
        match = end_matches[0]
        end = match["end"] + 5.0
        end_method = "lexical_end_cue"
    else:
        end = core_end + FALLBACK_POST_CONTEXT_SECONDS
        end_method = "fixed_post_context"
    return start, end, start_method, end_method


def overlap_seconds(a0: float, a1: float, b0: float, b1: float) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def main() -> None:
    anchors = read_csv(OUTPUTS / "DOLOS_independent_session_anchor_index_v1.csv")
    alignments = {r["youtube_id"]: r for r in read_csv(OUTPUTS / "DOLOS_independent_timeline_alignment_v1.csv")}
    subsaga_rows = read_csv(OUTPUTS / "DOLOS_Subsaga_dialogue_full.csv")
    subs_by_episode: dict[str, list[dict]] = defaultdict(list)
    for row in subsaga_rows:
        subs_by_episode[row["episode_code"]].append(row)

    asr_cache: dict[str, list[dict]] = {}
    clusters = cluster_anchors(anchors)
    session_rows: list[dict] = []
    turn_rows: list[dict] = []
    clip_map_rows: list[dict] = []
    issue_rows: list[dict] = []

    for number, cluster in enumerate(clusters, start=1):
        session_id = f"IND_SESS_{number:04d}"
        first = cluster[0]
        video_id = first["youtube_id"]
        participant = first["participant"]
        episode = first["actual_episode_code"]
        core_start = min(float(r["clip_start_sec"]) for r in cluster)
        core_end = max(float(r["clip_end_sec"]) for r in cluster)
        alignment = alignments[video_id]

        if video_id not in asr_cache:
            asr_cache[video_id] = load_asr(first["raw_asr_path"])
        asr = asr_cache[video_id]
        boundary_transcript = asr
        session_start, session_end, start_method, end_method = choose_boundaries(core_start, core_end, boundary_transcript)

        source_rows: list[dict] = []
        transcript_source = "none"
        timeline_confidence = "unavailable"
        if alignment["alignment_confidence"] == "high":
            offset = float(alignment["offset_seconds_subsaga_minus_youtube"])
            for row in subs_by_episode.get(episode, []):
                source_rows.append(
                    {
                        "start": float(row["start_seconds"]) - offset,
                        "end": float(row["end_seconds"]) - offset,
                        "text": clean(row["plain_text"]),
                        "source": "subsaga_ass_aligned",
                        "source_style": row["style"],
                    }
                )
            transcript_source = "subsaga_ass_aligned"
            timeline_confidence = "high"
        elif asr:
            source_rows = asr
            transcript_source = "youtube_raw_asr"
            timeline_confidence = "medium"
        elif subs_by_episode.get(episode):
            # Retained as a low-confidence candidate only. No offset is asserted.
            source_rows = [
                {
                    "start": float(row["start_seconds"]), "end": float(row["end_seconds"]),
                    "text": clean(row["plain_text"]), "source": "subsaga_ass_same_clock_unverified",
                    "source_style": row["style"],
                }
                for row in subs_by_episode[episode]
            ]
            transcript_source = "subsaga_ass_same_clock_unverified"
            timeline_confidence = "low"
            session_start = max(0.0, core_start - FALLBACK_PRE_CONTEXT_SECONDS)
            session_end = core_end + FALLBACK_POST_CONTEXT_SECONDS
            start_method = "fixed_pre_context_unaligned"
            end_method = "fixed_post_context_unaligned"

        selected = [r for r in source_rows if r["end"] >= session_start and r["start"] <= session_end]
        selected.sort(key=lambda r: (r["start"], r["end"]))
        question_count = 0
        target_overlap_count = 0
        for turn_index, row in enumerate(selected, start=1):
            overlaps = []
            for anchor in cluster:
                seconds = overlap_seconds(row["start"], row["end"], float(anchor["clip_start_sec"]), float(anchor["clip_end_sec"]))
                if seconds > 0:
                    overlaps.append((anchor, seconds))
            question = is_question(row["text"])
            if overlaps:
                role = "target_clip_overlap"
                speaker = participant
                row_duration = max(0.001, row["end"] - row["start"])
                overlap_fraction = sum(item[1] for item in overlaps) / row_duration
                # DOLOS identifies the visible target, but a subtitle line that
                # overlaps the clip can still belong to an off-camera questioner.
                # Keep this assignment explicitly provisional.
                speaker_confidence = "medium" if len(overlaps) == 1 and overlap_fraction >= 0.8 else "low"
                target_overlap_count += 1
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
            if question:
                question_count += 1
            turn_rows.append(
                {
                    "session_id": session_id,
                    "turn_index": turn_index,
                    "start_sec_youtube": f"{row['start']:.3f}",
                    "end_sec_youtube": f"{row['end']:.3f}",
                    "speaker": speaker,
                    "speaker_confidence": speaker_confidence,
                    "role": role,
                    "is_question_candidate": "yes" if question else "no",
                    "text": row["text"],
                    "source": row["source"],
                    "source_style": row.get("source_style", ""),
                    "overlapping_clip_ids": "; ".join(item[0]["clip_id"] for item in overlaps),
                    "generation_basis": "independent_raw_sources_only",
                }
            )

        if timeline_confidence == "high" and start_method == "lexical_start_cue" and end_method == "lexical_end_cue":
            session_confidence = "high"
        elif timeline_confidence in {"high", "medium"} and selected:
            session_confidence = "medium"
        elif selected:
            session_confidence = "low"
        else:
            session_confidence = "unresolved"

        session_rows.append(
            {
                "session_id": session_id,
                "youtube_id": video_id,
                "dolos_episode_code": first["dolos_episode_code"],
                "actual_episode_code": episode,
                "target_participant": participant,
                "session_start_sec_youtube": f"{session_start:.3f}",
                "session_end_sec_youtube": f"{session_end:.3f}",
                "anchor_core_start_sec": f"{core_start:.3f}",
                "anchor_core_end_sec": f"{core_end:.3f}",
                "clip_count": len(cluster),
                "clip_ids": "; ".join(r["clip_id"] for r in cluster),
                "transcript_source": transcript_source,
                "timeline_confidence": timeline_confidence,
                "boundary_start_method": start_method,
                "boundary_end_method": end_method,
                "session_confidence": session_confidence,
                "turn_count": len(selected),
                "question_candidate_count": question_count,
                "target_overlap_turn_count": target_overlap_count,
                "wiki_page_url": first["wiki_page_url"],
                "generation_basis": "DOLOS anchors + raw ASR + Subsaga; no prior Session/S-R/IIU",
            }
        )
        for anchor in cluster:
            clip_map_rows.append(
                {
                    "anchor_id": anchor["anchor_id"],
                    "clip_id": anchor["clip_id"],
                    "session_id": session_id,
                    "participant": participant,
                    "clip_start_sec": anchor["clip_start_sec"],
                    "clip_end_sec": anchor["clip_end_sec"],
                    "session_confidence": session_confidence,
                    "transcript_source": transcript_source,
                }
            )
        if not selected:
            issue_rows.append({"session_id": session_id, "issue_type": "no_timed_transcript", "severity": "high", "details": "No raw ASR or safely aligned timed subtitle was available for this DOLOS anchor cluster."})
        elif target_overlap_count == 0:
            issue_rows.append({"session_id": session_id, "issue_type": "no_transcript_overlap_with_clip", "severity": "high", "details": "Timed source exists, but no source row overlaps a DOLOS clip interval; likely clock/version mismatch."})
        if start_method.startswith("fixed_") or end_method.startswith("fixed_"):
            issue_rows.append({"session_id": session_id, "issue_type": "heuristic_boundary", "severity": "medium", "details": f"start={start_method}; end={end_method}"})
        if transcript_source.endswith("unverified"):
            issue_rows.append({"session_id": session_id, "issue_type": "unverified_same_clock_assumption", "severity": "high", "details": "Subsaga rows are retained only as candidates; the YouTube-to-broadcast offset could not be measured."})

    write_csv(OUTPUTS / "DOLOS_independent_sessions_v1.csv", session_rows, list(session_rows[0]))
    write_csv(OUTPUTS / "DOLOS_independent_session_turns_v1.csv", turn_rows, list(turn_rows[0]))
    write_csv(OUTPUTS / "DOLOS_independent_clip_to_session_v1.csv", clip_map_rows, list(clip_map_rows[0]))
    write_csv(OUTPUTS / "DOLOS_independent_session_issues_v1.csv", issue_rows, ["session_id", "issue_type", "severity", "details"])

    summary = {
        "stage": "independent_session_candidates_v1",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generation_used_old_annotations": False,
        "anchor_count": len(anchors),
        "session_count": len(session_rows),
        "turn_count": len(turn_rows),
        "session_confidence": dict(Counter(r["session_confidence"] for r in session_rows)),
        "transcript_source": dict(Counter(r["transcript_source"] for r in session_rows)),
        "issues": dict(Counter(r["issue_type"] for r in issue_rows)),
        "cluster_rule": f"same YouTube video + same participant + next clip starts no more than {CLUSTER_GAP_SECONDS:g}s after previous clip ends",
        "warning": "v1 is an independent candidate build. Speaker names for non-target turns and heuristic boundaries still require source-based validation before being marked reliable-final.",
    }
    (WORK / "independent_sessions_checkpoint_v1.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
