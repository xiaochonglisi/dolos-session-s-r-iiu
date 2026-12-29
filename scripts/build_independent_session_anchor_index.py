from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import openpyxl


WORKSPACE = Path(__file__).resolve().parents[1]
OUTPUTS = WORKSPACE / "outputs"
WORK = WORKSPACE / "work"
DOLOS_XLSX = Path(r"C:\Users\HRH\Desktop\实验\研究项目\数据集\Dolos\DOLOS\Dolos.xlsx")
DOLOS_TIMESTAMPS = DOLOS_XLSX.with_name("dolos_timestamps.csv")
RAW_ASR_DIR = Path(r"C:\Users\HRH\Desktop\dolos_win\whisper_all\transcripts_whisper")


def youtube_id(url: str) -> str:
    parsed = urlparse(url)
    if parsed.hostname and "youtu.be" in parsed.hostname:
        return parsed.path.strip("/")
    return parse_qs(parsed.query).get("v", [""])[0]


def seconds(value) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, time):
        # The workbook uses an MM:SS display but openpyxl decodes it as HH:MM.
        return value.hour * 60 + value.minute + value.second / 100.0
    if isinstance(value, timedelta):
        # In this workbook values displayed as MM:SS:xx can overflow 24 minutes
        # and are decoded by Excel/openpyxl as "1 day, H:MM:SS". The stored
        # total is therefore centiseconds/minutes, not a real elapsed day.
        return value.total_seconds() / 60.0
    if isinstance(value, (int, float)):
        # A minority of cells are literal decimal MM.SS values (e.g. 12.03).
        text = str(value)
        minute_text, _, second_text = text.partition(".")
        second_text = (second_text + "00")[:2]
        return float(minute_text) * 60 + float(second_text)
    text = str(value).strip()
    parts = text.split(":")
    try:
        if len(parts) == 1:
            return float(parts[0]) * 60
        if len(parts) == 2:
            return float(parts[0]) * 60 + float(parts[1])
        if len(parts) == 3:
            return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
    except ValueError:
        pass
    return None


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    audit = read_csv(OUTPUTS / "DOLOS_YouTube_75_video_availability_audit.csv")
    video_episode = {row["youtube_id"]: row["episode_code"] for row in audit}
    corrections = read_csv(OUTPUTS / "DOLOS_WILTY_episode_mapping_corrections.csv")
    actual_episode = {row["dolos_episode_code"]: row["actual_episode_code"] for row in corrections}
    timestamp_rows = read_csv(DOLOS_TIMESTAMPS)
    timestamp_by_key = {(row["YT_Video_ID"], row["file_name"]): row for row in timestamp_rows}

    subsaga_rows = read_csv(OUTPUTS / "DOLOS_Subsaga_dialogue_full.csv")
    subsaga_by_episode: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in subsaga_rows:
        subsaga_by_episode[row["episode_code"]].append(row)

    fd_rows = read_csv(OUTPUTS / "DOLOS_ForeverDreaming_dialogue_63episodes.csv")
    fd_episodes = {row["episode_code"] for row in fd_rows}
    wiki_rows = read_csv(OUTPUTS / "DOLOS_WILTY_Wiki_overview_pages.csv")
    wiki_by_dolos = {row["dolos_episode_code"]: row for row in wiki_rows}

    wb = openpyxl.load_workbook(DOLOS_XLSX, read_only=True, data_only=True)
    ws = wb.active
    rows: list[dict] = []
    duplicate_counter: Counter[str] = Counter()
    for row_idx, values in enumerate(ws.iter_rows(min_row=4, values_only=True), start=4):
        values = list(values)
        if not values[1]:
            continue
        url = str(values[0] or "")
        clip_id = str(values[1]).strip()
        vid = youtube_id(url)
        dolos_ep = video_episode.get(vid, "")
        actual_ep = actual_episode.get(dolos_ep, dolos_ep)
        timestamp_row = timestamp_by_key.get((vid, clip_id))
        start = seconds(timestamp_row["start_time"]) if timestamp_row else seconds(values[3])
        end = seconds(timestamp_row["end_time"]) if timestamp_row else seconds(values[4])
        duplicate_counter[clip_id] += 1
        asr_path = RAW_ASR_DIR / f"{vid}.csv"
        wiki = wiki_by_dolos.get(dolos_ep, {})
        subs = subsaga_by_episode.get(actual_ep, [])
        subs_near = []
        if start is not None:
            # This is only a provisional same-clock window. It is never treated as aligned evidence.
            subs_near = [r for r in subs if float(r["end_seconds"]) >= start - 8 and float(r["start_seconds"]) <= (end or start) + 8]
        rows.append(
            {
                "anchor_id": f"DOLOS_{row_idx - 3:04d}",
                "dolos_row": row_idx,
                "clip_id": clip_id,
                "youtube_id": vid,
                "youtube_url": url,
                "participant": str(values[6] or "").strip(),
                "clip_start_sec": "" if start is None else f"{start:.3f}",
                "clip_end_sec": "" if end is None else f"{end:.3f}",
                "dolos_episode_code": dolos_ep,
                "actual_episode_code": actual_ep,
                "episode_mapping_status": "mapped_corrected" if actual_ep != dolos_ep else ("mapped" if dolos_ep else "unmapped"),
                "wiki_page_url": wiki.get("source_url", ""),
                "wiki_guests": "; ".join(filter(None, [wiki.get("davids_guests", ""), wiki.get("lees_guests", "")])),
                "raw_asr_available": "yes" if asr_path.exists() else "no",
                "raw_asr_path": str(asr_path) if asr_path.exists() else "",
                "subsaga_available": "yes" if subs else "no",
                "subsaga_provisional_same_clock_rows": len(subs_near),
                "foreverdreaming_available": "yes" if actual_ep in fd_episodes else "no",
                "independent_build_status": "anchor_ready" if dolos_ep else "episode_unmapped",
                "alignment_status": "pending_text_alignment" if subs and asr_path.exists() else "source_limited",
                "session_status": "pending_independent_segmentation",
            }
        )

    fields = list(rows[0])
    out_path = OUTPUTS / "DOLOS_independent_session_anchor_index_v1.csv"
    write_csv(out_path, rows, fields)

    summary = {
        "build": "independent_session_v1",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "principle": "No previous Session, S-R, or IIU annotations used for generation.",
        "dolos_source": str(DOLOS_XLSX),
        "anchor_rows": len(rows),
        "unique_clip_ids": len({r["clip_id"] for r in rows}),
        "duplicate_clip_id_rows": sum(v - 1 for v in duplicate_counter.values() if v > 1),
        "mapped_episode_rows": sum(bool(r["dolos_episode_code"]) for r in rows),
        "raw_asr_rows": sum(r["raw_asr_available"] == "yes" for r in rows),
        "subsaga_rows": sum(r["subsaga_available"] == "yes" for r in rows),
        "foreverdreaming_rows": sum(r["foreverdreaming_available"] == "yes" for r in rows),
        "wiki_rows": sum(bool(r["wiki_page_url"]) for r in rows),
        "next_stage": "Text-align each YouTube ASR timeline to the corresponding complete episode transcript, then segment claim/question sessions.",
    }
    checkpoint = WORK / "independent_session_checkpoint_v1.json"
    checkpoint.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(out_path)
    print(checkpoint)


if __name__ == "__main__":
    main()
