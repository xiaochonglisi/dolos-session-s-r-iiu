from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from parse_wilty_wiki_saved import EXCLUDED_LABELS, OUTCOME, SPEAKER_LINE, WikiParser


def html_value(value):
    if isinstance(value, dict):
        return value.get("*") or value.get("html") or ""
    return value or ""


def extract_rows(item: dict) -> list[dict]:
    parsed = item.get("parse") or {}
    raw_html = html_value(parsed.get("text"))
    parser = WikiParser(target_content="mw-parser-output" in raw_html)
    parser.feed(raw_html)
    source_type = item["source_type"]
    rows = []
    seen = set()
    for line in parser.lines():
        match = SPEAKER_LINE.match(line)
        if not match:
            continue
        speaker_raw = match.group("speaker").strip()
        if speaker_raw.casefold() in EXCLUDED_LABELS:
            continue
        speaker = re.sub(r"^\?+|\?+$", "", speaker_raw).strip()
        if "," in speaker:
            speaker = speaker.split(",", 1)[0].strip()
        speaker = speaker or "UNKNOWN"
        text = match.group("text").strip()
        outcome_match = OUTCOME.search(text) if source_type == "overview" else None
        outcome = outcome_match.group("outcome").title() if outcome_match else ""
        if outcome_match:
            text = text[: outcome_match.start()].strip()
        key = (speaker_raw.casefold(), text.casefold())
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "episode_code": item["episode_code"],
            "source_type": source_type,
            "sequence": len(rows) + 1,
            "row_type": "transcript_speaker_turn" if source_type == "transcript" else ("named_statement" if outcome else "named_item"),
            "speaker_raw": speaker_raw,
            "speaker_explicit": speaker,
            "speaker_confidence": "low" if "?" in speaker_raw or speaker == "UNKNOWN" else "high",
            "text": text,
            "wiki_outcome_raw": outcome,
            "page_title": item.get("page_title", ""),
            "api_url": item.get("api_url", ""),
        })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("bundle", type=Path)
    ap.add_argument("--output-dir", type=Path, default=Path("."))
    args = ap.parse_args()
    data = json.loads(args.bundle.read_text(encoding="utf-8-sig"))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    status_rows, records = [], []
    for item in data.get("pages", []):
        page_rows = extract_rows(item) if item.get("status") == "ok" else []
        records.extend(page_rows)
        status_rows.append({
            "episode_code": item.get("episode_code", ""),
            "source_type": item.get("source_type", ""),
            "status": item.get("status", ""),
            "records": len(page_rows),
            "page_title": item.get("page_title", ""),
            "api_url": item.get("api_url", ""),
        })
    status_path = args.output_dir / "WILTY_Wiki_API_page_status.csv"
    with status_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(status_rows[0])); writer.writeheader(); writer.writerows(status_rows)
    if records:
        records_path = args.output_dir / "WILTY_Wiki_API_named_records.csv"
        with records_path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(records[0])); writer.writeheader(); writer.writerows(records)
    print({
        "pages": len(status_rows),
        "overview_ok": sum(r["source_type"] == "overview" and r["status"] == "ok" for r in status_rows),
        "transcript_ok": sum(r["source_type"] == "transcript" and r["status"] == "ok" for r in status_rows),
        "named_records": len(records),
    })


if __name__ == "__main__":
    main()
