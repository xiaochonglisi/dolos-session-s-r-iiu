from __future__ import annotations

import argparse
import csv
import re
from html.parser import HTMLParser
from pathlib import Path


SPEAKER_CUE = re.compile(r"^(?P<speaker>[A-Z][A-Z .'-]{1,39}):\s*(?P<text>.*)$")
SPEAKER_ACTION = re.compile(
    r"^(?P<speaker>[A-Z][A-Z .'-]{1,39})\s+"
    r"(?P<action>CLICKS|CLUCKS|COUGHS|GASPS|LAUGHS|MUTTERS|SIGHS|WHISPERS|SHOUTS)$"
)
STAGE_DIRECTION = re.compile(
    r"^(?:APPLAUSE|BUZZER|CHEERING|GROANING|LAUGHTER|MUSIC|MUSICAL INTRO|MUTTERING|"
    r"SCATTERED APPLAUSE|SILENCE)(?: AND APPLAUSE)?$"
)


class TranscriptHTMLParser(HTMLParser):
    """Extract visible line-oriented text from a user-saved Forever Dreaming page."""

    BREAK_TAGS = {"br", "p", "div", "li", "h1", "h2", "h3", "blockquote"}
    SKIP_TAGS = {"script", "style", "noscript"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS:
            self.skip_depth += 1
        elif not self.skip_depth and tag in self.BREAK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS and self.skip_depth:
            self.skip_depth -= 1
        elif not self.skip_depth and tag in self.BREAK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip_depth:
            self.parts.append(data)

    def lines(self) -> list[str]:
        text = "".join(self.parts).replace("\r", "\n")
        return [re.sub(r"\s+", " ", line).strip() for line in text.split("\n") if line.strip()]


def classify_line(line: str) -> tuple[str, str, str, str]:
    cue = SPEAKER_CUE.match(line)
    if cue:
        return "speaker_cue", cue.group("speaker").strip(), cue.group("text").strip(), "explicit_colon"

    action = SPEAKER_ACTION.match(line)
    if action:
        return "speaker_action", action.group("speaker").strip(), action.group("action"), "explicit_action"

    if STAGE_DIRECTION.match(line):
        return "stage_direction", "", line, "explicit_stage_direction"

    return "unattributed_text", "", line, "no_speaker_asserted"


def parse_file(input_path: Path, output_path: Path, source_url: str, episode_code: str) -> dict[str, int]:
    raw_html = input_path.read_text(encoding="utf-8", errors="replace")
    if "make_challenge" in raw_html or "/anubis/" in raw_html:
        raise RuntimeError(
            "The saved file is the Anubis loading/challenge page, not the transcript. "
            "Open the completed transcript in a browser and use Save page as > HTML only."
        )
    parser = TranscriptHTMLParser()
    parser.feed(raw_html)
    lines = parser.lines()

    rows = []
    counts: dict[str, int] = {}
    for index, line in enumerate(lines, start=1):
        row_type, speaker, text, evidence = classify_line(line)
        counts[row_type] = counts.get(row_type, 0) + 1
        rows.append(
            {
                "episode_code": episode_code,
                "sequence": index,
                "row_type": row_type,
                "speaker_explicit": speaker,
                "text": text,
                "speaker_evidence": evidence,
                "source_url": source_url,
                "source_file": str(input_path),
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return counts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path, help="Browser-saved Forever Dreaming HTML file")
    ap.add_argument("output", type=Path, help="Output CSV")
    ap.add_argument("--source-url", default="")
    ap.add_argument("--episode-code", default="")
    args = ap.parse_args()
    counts = parse_file(args.input, args.output, args.source_url, args.episode_code)
    print(counts)


if __name__ == "__main__":
    main()
