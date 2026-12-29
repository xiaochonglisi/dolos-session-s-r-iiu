from __future__ import annotations

import csv
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[1]
OUTPUTS = WORKSPACE / "outputs"
WORK = WORKSPACE / "work"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower().replace("’", "'").replace("-", " "))


def timed_tokens(rows: list[dict], text_field: str, start_field: str, end_field: str):
    tokens: list[str] = []
    times: list[float] = []
    for row in rows:
        ws = words(row.get(text_field, ""))
        if not ws:
            continue
        start = float(row[start_field])
        end = float(row[end_field])
        duration = max(0.001, end - start)
        for i, token in enumerate(ws):
            tokens.append(token)
            times.append(start + duration * (i + 0.5) / len(ws))
    return tokens, times


def unique_ngram_times(tokens: list[str], times: list[float], n: int = 5):
    positions: dict[tuple[str, ...], list[int]] = defaultdict(list)
    for i in range(0, len(tokens) - n + 1):
        positions[tuple(tokens[i : i + n])].append(i)
    return {gram: times[index + n // 2] for gram, indexes in positions.items() if len(indexes) == 1 for index in indexes}


def robust_offset(asr_rows: list[dict], subtitle_rows: list[dict]) -> dict:
    at, ax = timed_tokens(asr_rows, "utterance", "start_sec", "end_sec")
    st, sx = timed_tokens(subtitle_rows, "plain_text", "start_seconds", "end_seconds")
    agrams = unique_ngram_times(at, ax)
    sgrams = unique_ngram_times(st, sx)
    shared = set(agrams) & set(sgrams)
    raw = [(agrams[g], sgrams[g], sgrams[g] - agrams[g]) for g in shared]
    if not raw:
        return {"anchor_count": 0, "offset": None, "mad": None, "confidence": "none"}

    # Select the dominant constant-offset band. This rejects repeated show-formula text
    # and isolated ASR coincidences without consulting any old session annotation.
    bins = Counter(round(delta / 2.0) * 2.0 for _, _, delta in raw)
    center, _ = bins.most_common(1)[0]
    band = [item for item in raw if abs(item[2] - center) <= 4.0]
    offsets = [item[2] for item in band]
    offset = statistics.median(offsets)
    abs_dev = [abs(value - offset) for value in offsets]
    mad = statistics.median(abs_dev) if abs_dev else None
    if len(band) >= 30 and mad is not None and mad <= 1.5:
        confidence = "high"
    elif len(band) >= 8 and mad is not None and mad <= 3.0:
        confidence = "medium"
    elif len(band) >= 3:
        confidence = "low"
    else:
        confidence = "none"
    return {
        "anchor_count": len(band),
        "raw_shared_ngram_count": len(raw),
        "offset": offset,
        "mad": mad,
        "confidence": confidence,
        "asr_duration": max(ax) if ax else None,
        "subtitle_duration": max(sx) if sx else None,
    }


def main() -> None:
    anchors = read_csv(OUTPUTS / "DOLOS_independent_session_anchor_index_v1.csv")
    subsaga = read_csv(OUTPUTS / "DOLOS_Subsaga_dialogue_full.csv")
    subs_by_episode: dict[str, list[dict]] = defaultdict(list)
    for row in subsaga:
        subs_by_episode[row["episode_code"]].append(row)

    video_episode = {}
    asr_path = {}
    for row in anchors:
        video_episode[row["youtube_id"]] = row["actual_episode_code"]
        if row["raw_asr_path"]:
            asr_path[row["youtube_id"]] = Path(row["raw_asr_path"])

    results = []
    for video_id, episode in sorted(video_episode.items()):
        path = asr_path.get(video_id)
        subtitle_rows = subs_by_episode.get(episode, [])
        base = {
            "youtube_id": video_id,
            "actual_episode_code": episode,
            "asr_available": "yes" if path and path.exists() else "no",
            "subsaga_available": "yes" if subtitle_rows else "no",
        }
        if not path or not path.exists() or not subtitle_rows:
            base.update({"anchor_count": 0, "raw_shared_ngram_count": 0, "offset_seconds_subsaga_minus_youtube": "", "offset_mad_seconds": "", "alignment_confidence": "unavailable"})
        else:
            match = robust_offset(read_csv(path), subtitle_rows)
            base.update(
                {
                    "anchor_count": match.get("anchor_count", 0),
                    "raw_shared_ngram_count": match.get("raw_shared_ngram_count", 0),
                    "offset_seconds_subsaga_minus_youtube": "" if match.get("offset") is None else f"{match['offset']:.3f}",
                    "offset_mad_seconds": "" if match.get("mad") is None else f"{match['mad']:.3f}",
                    "alignment_confidence": match.get("confidence", "none"),
                    "asr_duration_seconds": "" if match.get("asr_duration") is None else f"{match['asr_duration']:.3f}",
                    "subsaga_duration_seconds": "" if match.get("subtitle_duration") is None else f"{match['subtitle_duration']:.3f}",
                }
            )
        results.append(base)

    fields = [
        "youtube_id", "actual_episode_code", "asr_available", "subsaga_available",
        "anchor_count", "raw_shared_ngram_count", "offset_seconds_subsaga_minus_youtube",
        "offset_mad_seconds", "alignment_confidence", "asr_duration_seconds", "subsaga_duration_seconds",
    ]
    write_csv(OUTPUTS / "DOLOS_independent_timeline_alignment_v1.csv", results, fields)
    counts = Counter(row["alignment_confidence"] for row in results)
    clip_counts = Counter()
    by_video = {row["youtube_id"]: row for row in results}
    for anchor in anchors:
        clip_counts[by_video[anchor["youtube_id"]]["alignment_confidence"]] += 1
    checkpoint = {
        "stage": "independent_timeline_alignment",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generation_used_old_annotations": False,
        "video_alignment_counts": dict(counts),
        "clip_alignment_counts": dict(clip_counts),
        "method": "Unique normalized 5-gram anchors between raw YouTube ASR and Subsaga; dominant offset band and median/MAD.",
    }
    (WORK / "independent_timeline_alignment_checkpoint_v1.json").write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(checkpoint, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
