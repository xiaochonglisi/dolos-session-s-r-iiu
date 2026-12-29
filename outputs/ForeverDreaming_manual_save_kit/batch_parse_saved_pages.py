from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
SAVED = HERE / "saved_html"
PARSED = HERE / "parsed"
SINGLE_PARSER = HERE / "parse_foreverdreaming_saved_html.py"

sys.path.insert(0, str(HERE))
from parse_foreverdreaming_saved_html import parse_file  # noqa: E402


def load_links() -> dict[str, str]:
    path = HERE / "DOLOS_ForeverDreaming_transcript_links.csv"
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["Episode code"]: row["Print URL"] for row in csv.DictReader(handle)}


def main() -> None:
    links = load_links()
    PARSED.mkdir(exist_ok=True)
    summary = []
    combined = []
    files = []
    for path in sorted(SAVED.glob("*.htm*")):
        match = re.search(r"(?<!\d)(\d{2}x\d{2})(?!\d)", path.name, re.I)
        if match:
            files.append((path, match.group(1).lower()))
    for path, code in files:
        out = PARSED / f"{code}.csv"
        try:
            counts = parse_file(path, out, links.get(code, ""), code)
            status = "parsed"
            with out.open(encoding="utf-8-sig", newline="") as handle:
                combined.extend(csv.DictReader(handle))
        except Exception as exc:
            counts = {}
            status = f"error: {exc}"
        summary.append({"episode_code": code, "source_file": path.name, "status": status, **counts})

    fields = ["episode_code", "source_file", "status", "speaker_cue", "speaker_action", "stage_direction", "unattributed_text"]
    with (HERE / "parse_summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(summary)

    if combined:
        with (HERE / "ForeverDreaming_all_saved_dialogue.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(combined[0]))
            writer.writeheader()
            writer.writerows(combined)

    totals = Counter()
    for row in summary:
        for key in ("speaker_cue", "speaker_action", "stage_direction", "unattributed_text"):
            totals[key] += int(row.get(key, 0))
    expected = {code for code, url in links.items() if url}
    present = {code for _, code in files}
    missing = sorted(expected - present)
    with (HERE / "missing_pages.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["episode_code", "print_url", "save_as"])
        writer.writeheader()
        writer.writerows(
            {"episode_code": code, "print_url": links[code], "save_as": f"{code}.html"}
            for code in missing
        )
    missing_cards = "\n".join(
        f'<li><b>{code}</b> — <a target="_blank" href="{links[code]}">打开打印版</a> '
        f'— 保存为 <code>{code}.html</code></li>'
        for code in missing
    )
    (HERE / "02_继续保存缺失页面.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>继续保存缺失页面</title>"
        "<style>body{font-family:Segoe UI,Microsoft YaHei,sans-serif;max-width:900px;margin:30px auto;line-height:1.8}"
        "li{margin:8px 0;padding:6px;background:#f4f6f8}code{color:#8b1a1a}</style>"
        f"<h1>仍需保存：{len(missing)} 集</h1>"
        "<p>打开页面，等完整字幕显示后按 Ctrl+S，保存到 saved_html 文件夹。</p>"
        f"<ol>{missing_cards}</ol>",
        encoding="utf-8",
    )
    print({
        "saved_pages_found": len(files),
        "parsed_pages": sum(r["status"] == "parsed" for r in summary),
        "missing_pages": missing,
        **totals,
    })


if __name__ == "__main__":
    main()
