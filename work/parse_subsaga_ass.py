from __future__ import annotations

import csv
import html
import json
import re
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RAW_ROOT = ROOT / "resources" / "subsaga" / "raw"
OUT_ROOT = ROOT / "resources" / "subsaga" / "parsed"
MANIFEST_PATH = ROOT / "resource_fetch_manifest.json"

ASS_TAG_RE = re.compile(r"\{[^}]*\}")
COLOR_RE = re.compile(r"\\(?:1?c)&H([0-9A-Fa-f]{6,8})&")


def read_text(path: Path) -> str:
    data = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def ass_time_to_seconds(value: str) -> float:
    hour, minute, second = value.strip().split(":")
    return int(hour) * 3600 + int(minute) * 60 + float(second)


def clean_ass_text(value: str) -> str:
    value = ASS_TAG_RE.sub("", value)
    value = value.replace(r"\N", "\n").replace(r"\n", "\n").replace(r"\h", " ")
    return html.unescape(value).strip()


def parse_ass(path: Path, episode_meta: dict) -> tuple[list[dict], list[dict]]:
    section = ""
    style_format: list[str] = []
    event_format: list[str] = []
    styles: dict[str, dict] = {}
    dialogues: list[dict] = []
    event_index = 0

    for raw_line in read_text(path).splitlines():
        line = raw_line.rstrip("\r\n")
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            continue

        if section in {"v4+ styles", "v4 styles"}:
            if line.lower().startswith("format:"):
                style_format = [x.strip() for x in line.split(":", 1)[1].split(",")]
            elif line.lower().startswith("style:") and style_format:
                values = [x.strip() for x in line.split(":", 1)[1].split(",")]
                values += [""] * (len(style_format) - len(values))
                record = dict(zip(style_format, values))
                styles[record.get("Name", "")] = record
            continue

        if section == "events":
            if line.lower().startswith("format:"):
                event_format = [x.strip() for x in line.split(":", 1)[1].split(",")]
            elif line.lower().startswith("dialogue:") and event_format:
                payload = line.split(":", 1)[1].lstrip()
                values = payload.split(",", len(event_format) - 1)
                values += [""] * (len(event_format) - len(values))
                event = dict(zip(event_format, values))
                event_index += 1
                style_name = event.get("Style", "")
                style = styles.get(style_name, {})
                raw_text = event.get("Text", "")
                inline_colors = COLOR_RE.findall(raw_text)
                start = event.get("Start", "")
                end = event.get("End", "")
                dialogues.append(
                    {
                        "episode_code": episode_meta["episode_code"],
                        "series": episode_meta["series"],
                        "episode": episode_meta["episode"],
                        "event_index": event_index,
                        "start": start,
                        "end": end,
                        "start_seconds": ass_time_to_seconds(start),
                        "end_seconds": ass_time_to_seconds(end),
                        "duration_seconds": round(ass_time_to_seconds(end) - ass_time_to_seconds(start), 3),
                        "layer": event.get("Layer", ""),
                        "style": style_name,
                        "actor": event.get("Actor", ""),
                        "style_primary_colour": style.get("PrimaryColour", ""),
                        "style_font": style.get("Fontname", ""),
                        "style_font_size": style.get("Fontsize", ""),
                        "inline_colour_overrides": "|".join(inline_colors),
                        "effect": event.get("Effect", ""),
                        "raw_ass_text": raw_text,
                        "plain_text": clean_ass_text(raw_text),
                        "ass_source_url": episode_meta.get("ass_url", ""),
                        "subsaga_page_url": episode_meta.get("subsaga_page_url", ""),
                        "ass_relative_path": path.relative_to(ROOT).as_posix(),
                    }
                )

    style_rows = []
    counts = Counter(row["style"] for row in dialogues)
    for style_name, style in styles.items():
        style_rows.append(
            {
                "episode_code": episode_meta["episode_code"],
                "series": episode_meta["series"],
                "episode": episode_meta["episode"],
                "style": style_name,
                "font": style.get("Fontname", ""),
                "font_size": style.get("Fontsize", ""),
                "primary_colour_ass": style.get("PrimaryColour", ""),
                "bold": style.get("Bold", ""),
                "italic": style.get("Italic", ""),
                "underline": style.get("Underline", ""),
                "alignment": style.get("Alignment", ""),
                "dialogue_event_count": counts.get(style_name, 0),
                "ass_source_url": episode_meta.get("ass_url", ""),
                "ass_relative_path": path.relative_to(ROOT).as_posix(),
            }
        )
    return dialogues, style_rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise RuntimeError(f"No rows generated for {path}")
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_episode = {row["episode_code"]: row for row in manifest}
    all_dialogues: list[dict] = []
    all_styles: list[dict] = []

    for ass_path in sorted(RAW_ROOT.rglob("*.ass")):
        episode_code = ass_path.stem
        episode_meta = by_episode.get(episode_code)
        if not episode_meta:
            raise KeyError(f"Missing manifest entry for {episode_code}")
        dialogues, styles = parse_ass(ass_path, episode_meta)
        all_dialogues.extend(dialogues)
        all_styles.extend(styles)

    write_csv(OUT_ROOT / "subsaga_dialogue_full.csv", all_dialogues)
    write_csv(OUT_ROOT / "subsaga_ass_styles.csv", all_styles)
    summary = {
        "ass_files_parsed": len({row["episode_code"] for row in all_dialogues}),
        "dialogue_events": len(all_dialogues),
        "style_rows": len(all_styles),
        "episodes_with_nonempty_actor": len(
            {row["episode_code"] for row in all_dialogues if row["actor"].strip()}
        ),
        "events_with_inline_colour_overrides": sum(
            bool(row["inline_colour_overrides"]) for row in all_dialogues
        ),
        "output_dialogue": str(OUT_ROOT / "subsaga_dialogue_full.csv"),
        "output_styles": str(OUT_ROOT / "subsaga_ass_styles.csv"),
    }
    (OUT_ROOT / "parse_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
