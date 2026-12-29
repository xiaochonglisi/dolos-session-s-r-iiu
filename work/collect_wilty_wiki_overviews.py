from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "work" / "resources" / "wilty_wiki" / "overview_web_raw"
LINKS_CSV = ROOT / "outputs" / "DOLOS_WILTY_Wiki_manual_links.csv"
PAGES_CSV = ROOT / "outputs" / "DOLOS_WILTY_Wiki_overview_pages.csv"
ITEMS_CSV = ROOT / "outputs" / "DOLOS_WILTY_Wiki_overview_named_items.csv"
GUESTS_CSV = ROOT / "outputs" / "DOLOS_WILTY_Wiki_overview_guests.csv"
MANIFEST_CSV = ROOT / "outputs" / "DOLOS_WILTY_Wiki_overview_raw_manifest.csv"
CHECKPOINT_JSON = ROOT / "work" / "wilty_wiki_overview_checkpoint.json"

LINK = re.compile(r"【\d+†\s*(.*?)(?:†[^】]+)?】")
LINE = re.compile(r"^L(\d+):\s?(.*)$")
OUTCOME = re.compile(r"\s*[—–-]\s*(True|Lie)\s*$", re.I)
NAMED = re.compile(r"^\s*[*-]\s*([^:]{1,80}):\s*(.+)$")


def clean(text: str) -> str:
    text = LINK.sub(lambda m: m.group(1).strip(), text)
    text = text.replace("[]", "")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def source_url(code: str) -> str:
    series, episode = (int(x) for x in code.split("x"))
    return f"https://wilty.fandom.com/wiki/Series_{series},_Episode_{episode}"


def parse_lines(raw: str) -> list[str]:
    numbered: dict[int, str] = {}
    for original in raw.splitlines():
        match = LINE.match(original)
        if match:
            numbered[int(match.group(1))] = clean(match.group(2))
    return [numbered[i] for i in sorted(numbered)]


def values_between(lines: list[str], prefix: str, stops: tuple[str, ...]) -> list[str]:
    for i, line in enumerate(lines):
        if line.startswith(prefix):
            values = [line[len(prefix):].strip()]
            for nxt in lines[i + 1:]:
                if any(nxt.startswith(stop) for stop in stops) or nxt.startswith("##"):
                    break
                if nxt and not nxt.startswith("#"):
                    values.append(nxt)
            return [v for v in values if v]
    return []


def parse_page(code: str, raw_path: Path) -> tuple[dict, list[dict], list[dict], dict]:
    raw = raw_path.read_text(encoding="utf-8", errors="replace")
    lines = parse_lines(raw)
    url = source_url(code)
    ok = bool(lines) and any(re.match(r"#\s+Series\s+\d+,\s*Episode\s+\d+", x) for x in lines)
    status = "ok" if ok else "fetch_or_page_error"
    manifest = {
        "episode_code": code,
        "status": status,
        "source_url": url,
        "raw_file": str(raw_path.relative_to(ROOT)),
        "raw_bytes": raw_path.stat().st_size,
        "numbered_lines": len(lines),
        "retrieval_method": "web_reader_automated",
    }
    base = {
        "episode_code": code,
        "source_url": url,
        "source_name": "WILTY Wiki episode overview",
        "retrieval_method": "web_reader_automated",
    }
    if not ok:
        return ({**base, "status": status}, [], [], manifest)

    title = next((x[2:].strip() for x in lines if x.startswith("# Series")), "")
    air_date = next((x[len("Air date "):].strip() for x in lines if x.startswith("Air date ")), "")
    result = next((x[len("Result "):].strip() for x in lines if x.startswith("Result ")), "")
    captains = values_between(lines, "Team captains ", ("David's guests ", "Lee's guests ", "Result "))
    david_guests = values_between(lines, "David's guests ", ("Lee's guests ", "Result ", "Episode guide"))
    lee_guests = values_between(lines, "Lee's guests ", ("Result ", "Episode guide"))

    final_score = ""
    for i, line in enumerate(lines):
        if line.startswith("## Final score"):
            final_score = next((x for x in lines[i + 1:] if x and not x.startswith("#")), "")
            break

    page = {
        **base,
        "status": status,
        "page_title": title,
        "air_date": air_date,
        "team_captains": "; ".join(captains),
        "davids_guests": "; ".join(david_guests),
        "lees_guests": "; ".join(lee_guests),
        "result_raw": result,
        "final_score_text": final_score,
        "raw_file": str(raw_path.relative_to(ROOT)),
    }

    guests = []
    for team, names in (("David's Team", david_guests), ("Lee's Team", lee_guests)):
        for order, name in enumerate(names, 1):
            guests.append({**base, "team": team, "guest_order": order, "guest_name": name})

    items = []
    in_rounds = False
    round_name = ""
    subsection = ""
    for line in lines:
        if line.startswith("## Rounds"):
            in_rounds = True
            continue
        if in_rounds and line.startswith("## Final score"):
            break
        if not in_rounds:
            continue
        if line.startswith("### "):
            round_name = line[4:].strip()
            subsection = ""
            continue
        if line in {"Connections", "Statements", "Possessions"} or line.endswith(" Connections"):
            subsection = line
            continue
        if not line.startswith("*") and not line.startswith("-"):
            continue
        bullet = re.sub(r"^\s*[*-]\s*", "", line).strip()
        outcome_match = OUTCOME.search(bullet)
        outcome = outcome_match.group(1).title() if outcome_match else ""
        text_without_outcome = bullet[:outcome_match.start()].strip() if outcome_match else bullet
        named = re.match(r"^([^:]{1,80}):\s*(.+)$", text_without_outcome)
        if named:
            speaker = named.group(1).strip()
            text = named.group(2).strip()
            row_type = "round_named_item"
            if speaker.casefold() in {"this week's guest", "this weeks guest", "guest"}:
                row_type = "round_guest_identity"
        else:
            speaker = ""
            text = text_without_outcome
            row_type = "round_unnamed_item"
        items.append({
            **base,
            "sequence": len(items) + 1,
            "round": round_name,
            "subsection": subsection,
            "row_type": row_type,
            "speaker_raw": speaker,
            "text": text,
            "wiki_outcome_raw": outcome,
            "outcome_usage": "source_metadata_only",
        })
    page["round_item_count"] = len(items)
    page["named_item_count"] = sum(bool(x["speaker_raw"]) for x in items)
    return page, items, guests, manifest


def main() -> None:
    expected = []
    with LINKS_CSV.open(encoding="utf-8-sig", newline="") as handle:
        expected = [row["Episode code"] for row in csv.DictReader(handle)]

    pages, items, guests, manifest = [], [], [], []
    for code in expected:
        candidates = list(RAW_DIR.glob(f"{code}*.txt"))
        raw_path = max(candidates, key=lambda p: p.stat().st_size) if candidates else None
        if raw_path is None:
            base = {"episode_code": code, "source_url": source_url(code)}
            pages.append({**base, "status": "not_fetched"})
            manifest.append({**base, "status": "not_fetched", "raw_file": "", "raw_bytes": 0,
                             "numbered_lines": 0, "retrieval_method": "web_reader_automated"})
            continue
        page, page_items, page_guests, item = parse_page(code, raw_path)
        pages.append(page)
        items.extend(page_items)
        guests.extend(page_guests)
        manifest.append(item)

    page_fields = ["episode_code", "status", "page_title", "air_date", "team_captains",
                   "davids_guests", "lees_guests", "result_raw", "final_score_text",
                   "round_item_count", "named_item_count", "source_name", "source_url",
                   "retrieval_method", "raw_file"]
    item_fields = ["episode_code", "sequence", "round", "subsection", "row_type",
                   "speaker_raw", "text", "wiki_outcome_raw", "outcome_usage",
                   "source_name", "source_url", "retrieval_method"]
    guest_fields = ["episode_code", "team", "guest_order", "guest_name", "source_name",
                    "source_url", "retrieval_method"]
    manifest_fields = ["episode_code", "status", "source_url", "raw_file", "raw_bytes",
                       "numbered_lines", "retrieval_method"]
    write_csv(PAGES_CSV, pages, page_fields)
    write_csv(ITEMS_CSV, items, item_fields)
    write_csv(GUESTS_CSV, guests, guest_fields)
    write_csv(MANIFEST_CSV, manifest, manifest_fields)

    success = sum(row["status"] == "ok" for row in pages)
    checkpoint = {
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "expected_pages": len(expected),
        "successful_pages": success,
        "failed_or_missing_pages": [row["episode_code"] for row in pages if row["status"] != "ok"],
        "round_items": len(items),
        "named_items": sum(bool(row["speaker_raw"]) for row in items),
        "guest_rows": len(guests),
        "true_lie_policy": "retained only as raw source metadata; not used for dialogue recovery",
    }
    CHECKPOINT_JSON.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(checkpoint, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
