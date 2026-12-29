from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INPUTS = [
    ROOT / "work" / "wilty_wiki_missing35_api.json",
    ROOT / "work" / "wilty_wiki_success30_api.json",
    ROOT / "work" / "wilty_wiki_mapping_correction_api.json",
]
LINKS = ROOT / "outputs" / "DOLOS_WILTY_Wiki_manual_links.csv"
RAW_DIR = ROOT / "work" / "resources" / "wilty_wiki" / "overview_api_raw"
PAGES_OUT = ROOT / "outputs" / "DOLOS_WILTY_Wiki_overview_pages.csv"
ITEMS_OUT = ROOT / "outputs" / "DOLOS_WILTY_Wiki_overview_named_items.csv"
GUESTS_OUT = ROOT / "outputs" / "DOLOS_WILTY_Wiki_overview_guests.csv"
MANIFEST_OUT = ROOT / "outputs" / "DOLOS_WILTY_Wiki_overview_raw_manifest.csv"
CHECKPOINT = ROOT / "work" / "wilty_wiki_overview_checkpoint.json"
CORRECTIONS_OUT = ROOT / "outputs" / "DOLOS_WILTY_episode_mapping_corrections.csv"
ACTUAL_CODE_OVERRIDES = {"08x08": "08x09"}

TITLE_RE = re.compile(r"^Series (\d+), Episode (\d+)$")
HEADING_RE = re.compile(r"^(=+)(.*?)\1\s*$")
INFOBOX_RE = re.compile(r"\{\{Infobox episode\s*(.*?)\}\}", re.I | re.S)
OUTCOME_RE = re.compile(r"\s*(?:�|—|–|-)+\s*\{\{\s*(True|Lie)\s*\}\}\s*$", re.I)
ROUND_HEADINGS = {
    "home truths", "quick-fire lies", "quick fire lies", "this is my...",
    "ring of truth", "the ring of truth", "telly tales",
}


def episode_code(title: str) -> str:
    match = TITLE_RE.match(title)
    if not match:
        return ""
    return f"{int(match.group(1)):02d}x{int(match.group(2)):02d}"


def source_url(code: str) -> str:
    series, episode = (int(x) for x in code.split("x"))
    return f"https://wilty.fandom.com/wiki/Series_{series},_Episode_{episode}"


def strip_templates(text: str) -> str:
    previous = None
    while previous != text:
        previous = text
        def repl(match: re.Match) -> str:
            body = match.group(1).strip()
            parts = [p.strip() for p in body.split("|")]
            name = parts[0].casefold() if parts else ""
            if name in {"true", "lie"}:
                return name.title()
            if name in {"w", "wp", "wikipedia"}:
                return parts[-1] if len(parts) > 1 else ""
            values = [p for p in parts[1:] if p and "=" not in p]
            return values[-1] if values else ""
        text = re.sub(r"\{\{([^{}]+)\}\}", repl, text)
    return text


def clean(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)
    text = strip_templates(text)
    text = re.sub(r"<ref\b[^>]*>.*?</ref>|<ref\b[^>]*/>", "", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("'''", "").replace("''", "")
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", text).strip()


def parse_infobox(wikitext: str) -> dict[str, str]:
    match = INFOBOX_RE.search(wikitext)
    if not match:
        return {}
    fields = {}
    for line in match.group(1).splitlines():
        line = line.strip()
        if line.startswith("|") and "=" in line:
            key, value = line[1:].split("=", 1)
            fields[key.strip()] = clean(value)
    return fields


def parse_guest_section(wikitext: str) -> tuple[list[str], list[str]]:
    match = re.search(r"==\s*Guests\s*==(.*?)(?=^==[^=])", wikitext, re.I | re.S | re.M)
    if not match:
        return [], []
    section = match.group(1)
    parts = re.split(r"\|?\s*'''Lee's guests'''\s*(?:<br\s*/?>)?", section, maxsplit=1, flags=re.I)
    if len(parts) != 2:
        return [], []
    david_part = re.sub(r".*?\|?\s*'''David's guests'''\s*(?:<br\s*/?>)?", "", parts[0], flags=re.I | re.S)
    def bullets(value: str) -> list[str]:
        names = []
        for line in value.splitlines():
            line = line.strip()
            if line.startswith("*"):
                name = clean(line.lstrip("*"))
                if name:
                    names.append(name)
        return names
    return bullets(david_part), bullets(parts[1])


def parse_items(code: str, wikitext: str, base: dict) -> tuple[list[dict], str, str]:
    items: list[dict] = []
    in_rounds = False
    round_name = ""
    subsection = ""
    final_score_lines: list[str] = []
    liar_lines: list[str] = []
    current_major = ""
    for raw_line in wikitext.splitlines():
        raw_line = raw_line.strip()
        heading = HEADING_RE.match(raw_line)
        if heading:
            level = len(heading.group(1))
            title = clean(heading.group(2))
            if level == 2:
                current_major = title.casefold()
                in_rounds = current_major == "rounds"
                round_name = ""
                subsection = ""
            elif level >= 3 and title.casefold() in ROUND_HEADINGS:
                in_rounds = True
                round_name = title
                subsection = ""
            continue

        if (current_major.startswith("final score") and raw_line
                and not raw_line.startswith(("{", "|", "}", "[[Category:"))):
            score_raw = raw_line
            for marker in ("{{Navbox", "{{S1 ", "{{S2 ", "{{S3 ", "{{S4 ", "{{S5 ",
                           "{{S6 ", "{{S7 ", "{{S8 ", "{{S9 ", "{{S10 ", "[[Category:"):
                score_raw = score_raw.split(marker, 1)[0]
            score_text = clean(score_raw.lstrip("*#:;"))
            if score_text:
                final_score_lines.append(score_text)
        if current_major in {"liar of the week", "liar of week"} and raw_line:
            liar_lines.append(clean(raw_line.lstrip("*#:;")))
        if not in_rounds or not raw_line.startswith("*"):
            continue

        depth = len(raw_line) - len(raw_line.lstrip("*"))
        bullet_raw = raw_line[depth:].strip()
        plain_probe = clean(bullet_raw)
        if plain_probe.casefold() in {"connections", "statements", "possessions"}:
            subsection = plain_probe
            continue

        outcome_match = OUTCOME_RE.search(bullet_raw)
        outcome = outcome_match.group(1).title() if outcome_match else ""
        body_raw = bullet_raw[:outcome_match.start()].strip() if outcome_match else bullet_raw
        body_plain = clean(body_raw)
        named = re.match(r"^([^:]{1,100}):\s*(.+)$", body_plain)
        if named:
            speaker = named.group(1).strip()
            text = named.group(2).strip()
            row_type = "round_named_item"
            if speaker.casefold() in {"this week's guest", "this weeks guest", "guest"}:
                row_type = "round_guest_identity"
        else:
            speaker = ""
            text = body_plain
            row_type = "round_unnamed_item"
        if not text:
            continue
        items.append({
            **base,
            "episode_code": code,
            "sequence": len(items) + 1,
            "round": round_name,
            "subsection": subsection,
            "bullet_depth": depth,
            "row_type": row_type,
            "speaker_raw": speaker,
            "text": text,
            "wiki_outcome_raw": outcome,
            "outcome_usage": "source_metadata_only",
        })
    final_score = " ".join(x for x in final_score_lines if x)
    liar = " ".join(x for x in liar_lines if x)
    return items, final_score, liar


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    expected = []
    with LINKS.open(encoding="utf-8-sig", newline="") as handle:
        expected = [row["Episode code"] for row in csv.DictReader(handle)]

    by_code: dict[str, dict] = {}
    for bundle_path in INPUTS:
        bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
        for page in bundle.get("query", {}).get("pages", []):
            code = episode_code(page.get("title", ""))
            if code:
                by_code[code] = page

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    pages, items, guests, manifest = [], [], [], []
    for dolos_code in expected:
        code = ACTUAL_CODE_OVERRIDES.get(dolos_code, dolos_code)
        page = by_code.get(code)
        url = source_url(code)
        if not page or page.get("missing"):
            pages.append({"dolos_episode_code": dolos_code, "episode_code": code, "status": "missing", "source_url": url})
            manifest.append({"dolos_episode_code": dolos_code, "episode_code": code, "status": "missing", "source_url": url})
            continue

        revision = page.get("revisions", [{}])[0]
        slot = revision.get("slots", {}).get("main", {})
        wikitext = slot.get("content", "")
        raw_path = RAW_DIR / f"{code}.json"
        raw_record = {
            "dolos_episode_code": dolos_code,
            "episode_code": code,
            "source_url": url,
            "api_page": page,
        }
        raw_path.write_text(json.dumps(raw_record, ensure_ascii=False, indent=2), encoding="utf-8")

        info = parse_infobox(wikitext)
        base = {
            "dolos_episode_code": dolos_code,
            "source_name": "WILTY Wiki episode overview",
            "source_url": url,
            "retrieval_method": "MediaWiki Action API",
            "source_revision_id": revision.get("revid", ""),
            "source_revision_timestamp": revision.get("timestamp", ""),
        }
        page_items, final_score, liar = parse_items(code, wikitext, base)
        items.extend(page_items)

        david = [info.get("David1", ""), info.get("David2", "")]
        lee = [info.get("Lee1", ""), info.get("Lee2", "")]
        david = [x for x in david if x]
        lee = [x for x in lee if x]
        if not david and not lee:
            david, lee = parse_guest_section(wikitext)
        guest_captain_match = re.search(r"guest captain,\s*\[\[([^\]]+)\]\]", wikitext, re.I)
        guest_captain = clean(guest_captain_match.group(1)) if guest_captain_match else ""
        if guest_captain and guest_captain not in lee:
            lee.insert(0, guest_captain)
        opposing_team = f"{guest_captain.split()[0]}'s Team" if guest_captain else "Lee's Team"
        for team, names in (("David's Team", david), ("Lee's Team", lee)):
            if team == "Lee's Team":
                team = opposing_team
            for order, name in enumerate(names, 1):
                guests.append({
                    "episode_code": code, "team": team, "guest_order": order,
                    "guest_name": name, **base,
                })

        pages.append({
            "episode_code": code,
            "status": "ok",
            "page_title": page.get("title", ""),
            "overall_episode": info.get("overall", ""),
            "series": info.get("series", ""),
            "episode": info.get("episode", ""),
            "air_date": info.get("airdate", ""),
            "episode_type": "compilation" if "compilation" in info.get("overall", "").casefold() else "regular",
            "team_captains": f"David Mitchell; {guest_captain or 'Lee Mack'}",
            "davids_guests": "; ".join(david),
            "lees_guests": "; ".join(lee),
            "result_raw": info.get("result", ""),
            "previous_episode": info.get("previous", ""),
            "next_episode": info.get("next", ""),
            "final_score_text": final_score,
            "liar_of_week_raw": info.get("rilotw", "") or liar,
            "round_item_count": len(page_items),
            "named_item_count": sum(bool(x["speaker_raw"]) for x in page_items),
            "raw_file": str(raw_path.relative_to(ROOT)),
            **base,
        })
        manifest.append({
            "dolos_episode_code": dolos_code,
            "episode_code": code,
            "status": "ok",
            "source_url": url,
            "raw_file": str(raw_path.relative_to(ROOT)),
            "raw_bytes": raw_path.stat().st_size,
            "source_revision_id": revision.get("revid", ""),
            "source_revision_timestamp": revision.get("timestamp", ""),
            "retrieval_method": "MediaWiki Action API",
        })

    page_fields = ["dolos_episode_code", "episode_code", "status", "page_title", "overall_episode", "series", "episode",
                   "air_date", "episode_type", "team_captains", "davids_guests", "lees_guests", "result_raw",
                   "previous_episode", "next_episode", "final_score_text", "liar_of_week_raw",
                   "round_item_count", "named_item_count", "source_name", "source_url",
                   "retrieval_method", "source_revision_id", "source_revision_timestamp", "raw_file"]
    item_fields = ["dolos_episode_code", "episode_code", "sequence", "round", "subsection", "bullet_depth", "row_type",
                   "speaker_raw", "text", "wiki_outcome_raw", "outcome_usage", "source_name",
                   "source_url", "retrieval_method", "source_revision_id", "source_revision_timestamp"]
    guest_fields = ["dolos_episode_code", "episode_code", "team", "guest_order", "guest_name", "source_name", "source_url",
                    "retrieval_method", "source_revision_id", "source_revision_timestamp"]
    manifest_fields = ["dolos_episode_code", "episode_code", "status", "source_url", "raw_file", "raw_bytes",
                       "source_revision_id", "source_revision_timestamp", "retrieval_method"]
    write_csv(PAGES_OUT, pages, page_fields)
    write_csv(ITEMS_OUT, items, item_fields)
    write_csv(GUESTS_OUT, guests, guest_fields)
    write_csv(MANIFEST_OUT, manifest, manifest_fields)
    correction_rows = [{
        "dolos_episode_code": "08x08",
        "actual_episode_code": "08x09",
        "youtube_id": "r_EYquoGsK0",
        "youtube_oembed_title": "Would I Lie To You Season 8 Episode 9 (S08E09)",
        "dolos_guest_combination": "Adrian Chiles; Seann Walsh; Aisling Bea; June Brown",
        "wiki_actual_guest_combination": "Adrian Chiles; Seann Walsh; Aisling Bea; June Brown",
        "mapping_confidence": "high",
        "decision": "Use Series 8, Episode 9 for WILTY Wiki resources; retain original DOLOS code for traceability",
    }]
    write_csv(CORRECTIONS_OUT, correction_rows, list(correction_rows[0]))

    success = sum(x.get("status") == "ok" for x in pages)
    checkpoint = {
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "expected_pages": len(expected),
        "successful_pages": success,
        "coverage_percent": round(100 * success / len(expected), 2),
        "failed_or_missing_pages": [x["episode_code"] for x in pages if x.get("status") != "ok"],
        "round_items": len(items),
        "named_items": sum(bool(x["speaker_raw"]) for x in items),
        "guest_rows": len(guests),
        "selected_raw_api_files": success,
        "raw_api_files_on_disk": len(list(RAW_DIR.glob("*.json"))),
        "mapping_corrections": ACTUAL_CODE_OVERRIDES,
        "true_lie_policy": "retained only as raw source metadata; not used for dialogue recovery",
    }
    CHECKPOINT.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(checkpoint, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
