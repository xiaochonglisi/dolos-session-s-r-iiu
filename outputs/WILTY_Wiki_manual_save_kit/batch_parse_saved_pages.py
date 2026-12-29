from __future__ import annotations

import csv
import re
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
HTML_DIR, TEXT_DIR, PARSED = HERE / "saved_html", HERE / "saved_text", HERE / "parsed"
sys.path.insert(0, str(HERE))
from parse_wilty_wiki_saved import parse_path  # noqa: E402


def find_code(name: str) -> str | None:
    match = re.search(r"(?<!\d)(\d{2}x\d{2})(?!\d)", name, re.I)
    if match:
        return match.group(1).lower()
    match = re.search(r"Series[_ ](\d+).*Episode[_ ](\d+)", name, re.I)
    if match:
        return f"{int(match.group(1)):02d}x{int(match.group(2)):02d}"
    return None


def find_source_type(name: str) -> str:
    return "transcript" if "transcript" in name.casefold() else "overview"


def main() -> None:
    with (HERE / "DOLOS_WILTY_Wiki_manual_links.csv").open(encoding="utf-8-sig", newline="") as handle:
        links = {r["Episode code"]: {"overview": r["Episode overview URL"], "transcript": r["Transcript candidate URL"]} for r in csv.DictReader(handle)}
    candidates = []
    for folder, pattern in ((HTML_DIR, "*.htm*"), (TEXT_DIR, "*.txt")):
        for path in sorted(folder.glob(pattern)):
            code = find_code(path.name)
            if code:
                candidates.append((path, code, find_source_type(path.name)))
    PARSED.mkdir(exist_ok=True)
    summary, combined, seen = [], [], set()
    for path, code, source_type in candidates:
        key = (code, source_type)
        if key in seen:
            summary.append({"episode_code": code, "source_type": source_type, "source_file": path.name, "status": "duplicate_skipped"})
            continue
        seen.add(key)
        out = PARSED / f"{code}_{source_type}.csv"
        try:
            counts = parse_path(path, out, code, links.get(code, {}).get(source_type, ""), source_type); status = "parsed"
            with out.open(encoding="utf-8-sig", newline="") as handle:
                combined.extend(csv.DictReader(handle))
        except Exception as exc:
            counts, status = {}, f"error: {exc}"
        summary.append({"episode_code": code, "source_type": source_type, "source_file": path.name, "status": status, **counts})
    fields = ["episode_code", "source_type", "source_file", "status", "records", "unique_speaker_labels"]
    with (HERE / "parse_summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore"); writer.writeheader(); writer.writerows(summary)
    if combined:
        with (HERE / "WILTY_Wiki_all_named_items.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(combined[0])); writer.writeheader(); writer.writerows(combined)
    missing_overview = sorted(c for c in links if (c, "overview") not in seen)
    missing_transcript = sorted(c for c in links if (c, "transcript") not in seen)
    for source_type, missing in (("overview", missing_overview), ("transcript", missing_transcript)):
        with (HERE / f"not_saved_{source_type}.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["episode_code", "source_url"]); writer.writeheader(); writer.writerows({"episode_code": c, "source_url": links[c][source_type]} for c in missing)
    print({"recognized_files": len(candidates), "parsed": sum(r["status"] == "parsed" for r in summary), "errors": sum(str(r["status"]).startswith("error:") for r in summary), "overview_not_saved": len(missing_overview), "transcript_not_saved_or_unavailable": len(missing_transcript), "records": len(combined)})


if __name__ == "__main__":
    main()
