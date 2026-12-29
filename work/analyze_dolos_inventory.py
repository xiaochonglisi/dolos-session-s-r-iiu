from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from openpyxl import load_workbook

sys.stdout.reconfigure(encoding="utf-8")

BOOK = Path(r"C:\Users\HRH\Documents\Codex\2026-12-17\dolos-session-session-s-r-iiu\work\Dolos_source.xlsx")
OUTPUT = BOOK.parent / "dolos_video_inventory.json"


def video_id(url: str) -> str | None:
    if not url:
        return None
    parsed = urlparse(url)
    if parsed.hostname in {"youtu.be", "www.youtu.be"}:
        return parsed.path.strip("/") or None
    return parse_qs(parsed.query).get("v", [None])[0]


wb = load_workbook(BOOK, read_only=True, data_only=True)
ws = wb.active
records = []
for row in ws.iter_rows(min_row=4, values_only=True):
    if not row[1]:
        continue
    url, filename, label, start, end, show, participant, gender = row[:8]
    match = re.search(r"_WILTY_EP(\d+)_", str(filename), re.I)
    records.append(
        {
            "url": str(url or ""),
            "youtube_id": video_id(str(url or "")),
            "filename": str(filename),
            "label": str(label or ""),
            "start": str(start or ""),
            "end": str(end or ""),
            "show": str(show or ""),
            "participant": str(participant or ""),
            "gender": str(gender or ""),
            "ep_token": int(match.group(1)) if match else None,
            "prefix": str(filename).split("_", 1)[0],
        }
    )

groups = defaultdict(list)
for rec in records:
    groups[(rec["youtube_id"], rec["ep_token"], rec["url"])].append(rec)

episodes = []
for (ytid, ep, url), rows in groups.items():
    episodes.append(
        {
            "ep_token": ep,
            "youtube_id": ytid,
            "youtube_url": url,
            "sample_count": len(rows),
            "participants": sorted({r["participant"] for r in rows if r["participant"]}),
            "prefixes": sorted({r["prefix"] for r in rows}),
            "labels": dict(Counter(r["label"] for r in rows)),
            "first_filename": rows[0]["filename"],
            "last_filename": rows[-1]["filename"],
        }
    )
episodes.sort(key=lambda x: (x["ep_token"] is None, x["ep_token"] or 0, x["youtube_id"] or ""))

summary = {
    "row_count": len(records),
    "show_counts": dict(Counter(r["show"] for r in records)),
    "label_counts": dict(Counter(r["label"] for r in records)),
    "participant_count": len({r["participant"] for r in records if r["participant"]}),
    "unique_youtube_ids": len({r["youtube_id"] for r in records if r["youtube_id"]}),
    "unique_ep_tokens": len({r["ep_token"] for r in records if r["ep_token"] is not None}),
    "ep_token_range": [min(r["ep_token"] for r in records if r["ep_token"] is not None), max(r["ep_token"] for r in records if r["ep_token"] is not None)],
    "episode_groups": episodes,
}
OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
