from __future__ import annotations

import argparse
import csv
import re
from html.parser import HTMLParser
from pathlib import Path


SPEAKER_LINE = re.compile(r"^(?P<speaker>[A-Za-z?][A-Za-z0-9 .,&'’()?-]{0,59}):\s*(?P<text>.+)$")
OUTCOME = re.compile(r"\s+[—–-]\s+(?P<outcome>True|Lie)\s*$", re.I)
EXCLUDED_LABELS = {
    "title", "air date", "team captains", "david's guests", "lee's guests", "result",
    "liar of the week", "episode guide", "previous", "next", "team", "guest",
    "appearance", "appearance #", "this week's guest", "connections", "episode",
}


class WikiParser(HTMLParser):
    BREAKS = {"br", "p", "div", "li", "h1", "h2", "h3", "h4", "blockquote"}
    SKIP = {"script", "style", "noscript", "svg"}

    def __init__(self, target_content: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.target_content = target_content
        self.content_depth = 0
        self.skip_depth = 0
        self.parts: list[str] = []
        self.in_tr = False
        self.in_cell = False
        self.cell_parts: list[str] = []
        self.row_cells: list[str] = []
        self.table_rows: list[list[str]] = []

    def active(self) -> bool:
        return not self.target_content or self.content_depth > 0

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        classes = dict(attrs).get("class", "").split()
        if self.target_content and "mw-parser-output" in classes:
            self.content_depth = 1
        elif self.content_depth:
            self.content_depth += 1
        if tag in self.SKIP:
            self.skip_depth += 1
            return
        if not self.active() or self.skip_depth:
            return
        if tag == "tr":
            self.in_tr, self.row_cells = True, []
        elif tag in {"td", "th"} and self.in_tr:
            self.in_cell, self.cell_parts = True, []
        elif tag in self.BREAKS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP and self.skip_depth:
            self.skip_depth -= 1
            return
        if self.active() and not self.skip_depth:
            if tag in {"td", "th"} and self.in_cell:
                value = re.sub(r"\s+", " ", "".join(self.cell_parts)).strip()
                self.row_cells.append(value)
                self.in_cell = False
            elif tag == "tr" and self.in_tr:
                if any(self.row_cells):
                    self.table_rows.append(self.row_cells)
                self.in_tr = False
            elif tag in self.BREAKS:
                self.parts.append("\n")
        if self.target_content and self.content_depth:
            self.content_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.active() and not self.skip_depth:
            self.parts.append(data)
            if self.in_cell:
                self.cell_parts.append(data)

    def lines(self) -> list[str]:
        text = "".join(self.parts).replace("\r", "\n")
        return [re.sub(r"\s+", " ", x).strip() for x in text.split("\n") if x.strip()]


def parse_path(source: Path, output: Path, episode_code: str, source_url: str = "", source_type: str = "auto") -> dict[str, int | str]:
    raw = source.read_text(encoding="utf-8", errors="replace")
    if source_type == "auto":
        source_type = "transcript" if (
            "transcript" in source.stem.casefold()
            or bool(re.search(r"<title>[^<]*transcript", raw, re.I))
            or "episode transcripts" in raw.casefold()
        ) else "overview"
    if source.suffix.lower() == ".txt":
        lines = [x.strip() for x in raw.replace("\r", "\n").split("\n") if x.strip()]
        table_rows: list[list[str]] = []
    else:
        lowered = raw.lower()
        if "access denied" in lowered or "error 403" in lowered or "cf-chl-" in lowered:
            raise RuntimeError("access-block page saved instead of transcript")
        if "there is currently no text in this page" in lowered:
            raise RuntimeError("wiki page has no text")
        parser = WikiParser(target_content="mw-parser-output" in raw)
        parser.feed(raw)
        lines, table_rows = parser.lines(), parser.table_rows

    rows: list[dict[str, str | int]] = []
    sequence = 0
    for line in lines:
        match = SPEAKER_LINE.match(line)
        speaker_raw = match.group("speaker").strip() if match else ""
        speaker_norm = re.sub(r"^\?+|\?+$", "", speaker_raw).strip()
        if "," in speaker_norm:
            speaker_norm = speaker_norm.split(",", 1)[0].strip()
        if not speaker_norm:
            speaker_norm = "UNKNOWN"
        if match and speaker_raw.casefold() not in EXCLUDED_LABELS:
            text = match.group("text").strip()
            outcome_match = OUTCOME.search(text) if source_type == "overview" else None
            outcome = outcome_match.group("outcome").title() if outcome_match else ""
            if outcome_match:
                text = text[:outcome_match.start()].strip()
            sequence += 1
            rows.append({"episode_code": episode_code, "sequence": sequence, "source_type": source_type, "row_type": "transcript_speaker_turn" if source_type == "transcript" else ("named_statement" if outcome else "named_item"), "speaker_raw": speaker_raw, "speaker_explicit": speaker_norm, "speaker_confidence": "low" if "?" in speaker_raw or speaker_norm == "UNKNOWN" else "high", "text": text, "wiki_outcome_raw": outcome, "evidence": "explicit_name_colon", "source_url": source_url, "source_file": source.name})

    deduped = []
    seen = set()
    for row in rows:
        key = (str(row["source_type"]), str(row["speaker_raw"]).casefold(), str(row["text"]).casefold())
        if key not in seen:
            seen.add(key)
            deduped.append(row)
    rows = deduped
    for index, row in enumerate(rows, start=1):
        row["sequence"] = index
    if not rows:
        raise RuntimeError("no explicit speaker turns detected")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    speakers = len({str(r["speaker_explicit"]) for r in rows})
    return {"source_type": source_type, "records": len(rows), "unique_speaker_labels": speakers}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path); ap.add_argument("output", type=Path)
    ap.add_argument("--episode-code", default=""); ap.add_argument("--source-url", default=""); ap.add_argument("--source-type", choices=["auto", "overview", "transcript"], default="auto")
    args = ap.parse_args()
    print(parse_path(args.input, args.output, args.episode_code, args.source_url, args.source_type))


if __name__ == "__main__":
    main()

