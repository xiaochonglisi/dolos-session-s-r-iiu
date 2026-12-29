from __future__ import annotations

import csv
import json
import shutil
import zipfile
from copy import copy
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableStyleInfo


ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
OUTPUTS = PROJECT / "outputs"
OUTPUTS.mkdir(parents=True, exist_ok=True)

MAPPING_CSV = ROOT / "dolos_episode_mapping_draft.csv"
FETCH_JSON = ROOT / "resource_fetch_manifest.json"
REGISTRY_JSON = ROOT / "wilty_official_episode_registry.json"
PARSED = ROOT / "resources" / "subsaga" / "parsed"

FOREVER_DREAMING_TOPIC_IDS = {
    "01x01": 250567, "01x02": 250568, "01x03": 250569, "01x04": 250570, "01x05": 250571, "01x06": 250572,
    "02x01": 250573, "02x02": 250574, "02x03": 250575, "02x04": 250576, "02x05": 250577, "02x06": 250578, "02x07": 250579, "02x08": 250580,
    "03x01": 246843, "03x02": 246955, "03x03": 246956, "03x04": 246957, "03x05": 246958, "03x06": 246959, "03x07": 246960, "03x08": 246961,
    "04x03": 251462, "04x04": 251463, "04x05": 251464, "04x06": 251465, "04x07": 246844, "04x08": 251466, "04x09": 251467,
    "05x01": 251468, "05x02": 251469, "05x03": 251470, "05x04": 251471, "05x06": 251474, "05x07": 251475, "05x08": 251476,
    "06x01": 246962, "06x02": 246845, "06x03": 246846, "06x04": 246847, "06x05": 246848, "06x06": 246849, "06x07": 246963, "06x08": 246850,
    "07x01": 246852, "07x02": 246853, "07x03": 246854, "07x04": 246855, "07x05": 246856, "07x06": 246857, "07x07": 246858,
    "08x01": 246935, "08x02": 246964, "08x03": 246965, "08x04": 246966, "08x05": 246936, "08x06": 246967, "08x07": 246937, "08x08": 246938,
    "09x02": 246940, "09x03": 246941, "10x02": 246948, "10x07": 246970,
}


def read_csv(path: Path) -> list[dict]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def wiki_discovery_status(code: str) -> str:
    if code == "03x01":
        return "indexed_confirmed_full_transcript"
    if code == "03x02":
        return "linked_from_confirmed_transcript_navigation"
    return "candidate_url_not_independently_confirmed"


def normalize_fetch_status(value: str) -> str:
    if value == "http_403":
        return "access_blocked_403"
    return value or "not_tested"


def build_wiki_manual_rows(episode_rows: list[dict]) -> list[dict]:
    rows = []
    for row in episode_rows:
        series = int(row["Series"])
        episode = int(row["Episode"])
        discovery = row["WILTY Wiki discovery"]
        if discovery == "indexed_confirmed_full_transcript":
            action = "Open and copy; full named-speaker transcript confirmed"
        elif discovery == "linked_from_confirmed_transcript_navigation":
            action = "Open and verify; link is confirmed by S3E1 navigation"
        else:
            action = "Open candidate URL and verify page existence before copying"
        rows.append(
            {
                "Episode code": row["Episode code"],
                "DOLOS videos": row["DOLOS videos"],
                "DOLOS samples": row["DOLOS samples"],
                "YouTube IDs": row["YouTube IDs"],
                "Official guests": row["Official guests"],
                "Transcript discovery status": discovery,
                "Direct automated access": row["WILTY Wiki direct access"],
                "Manual action": action,
                "Transcript candidate URL": row["WILTY Wiki transcript URL"],
                "Episode overview URL": f"https://wilty.fandom.com/wiki/Series_{series}%2C_Episode_{episode}",
                "Subsaga ASS status": row["ASS status"],
            }
        )
    return rows


def decepbench_rows() -> list[dict]:
    return [
        {"Item": "Paper", "Finding": "DecepBench: Benchmarking Multimodal Deception Detection (SICon/ACL 2025)", "Source URL": "https://aclanthology.org/2025.sicon-1.3/"},
        {"Item": "DOLOS text addition", "Finding": "The paper says transcripts were added as a third modality for 1,675 DOLOS clips", "Source URL": "https://aclanthology.org/2025.sicon-1.3.pdf"},
        {"Item": "Transcription method", "Finding": "Whisper; 10% manually validated; reported validation WER < 5%", "Source URL": "https://aclanthology.org/2025.sicon-1.3.pdf"},
        {"Item": "Text preservation", "Finding": "Disfluencies/pauses retained; punctuation and capitalization preserved", "Source URL": "https://aclanthology.org/2025.sicon-1.3.pdf"},
        {"Item": "Official repository", "Finding": "Only README.md and paper.tex found on main; no transcript data or processing code", "Source URL": "https://github.com/EthanBraverman30/DecepBench--Benchmarking-Multimodal-Deception-Detection"},
        {"Item": "Releases/tags", "Finding": "No GitHub releases or tags", "Source URL": "https://github.com/EthanBraverman30/DecepBench--Benchmarking-Multimodal-Deception-Detection/releases"},
        {"Item": "Public text availability", "Finding": "No author-published clip-level transcript corpus located in the checked paper, GitHub, Hugging Face, or web searches", "Source URL": "https://github.com/EthanBraverman30/DecepBench--Benchmarking-Multimodal-Deception-Detection"},
        {"Item": "Use in this project", "Finding": "Methodological reference only at present; not a downloadable replacement for Subsaga/WILTY Wiki", "Source URL": "https://aclanthology.org/2025.sicon-1.3/"},
    ]


def build_foreverdreaming_rows(episode_rows: list[dict]) -> list[dict]:
    rows = []
    for row in episode_rows:
        code = row["Episode code"]
        topic_id = FOREVER_DREAMING_TOPIC_IDS.get(code)
        rows.append({
            "Episode code": code,
            "DOLOS videos": row["DOLOS videos"],
            "DOLOS samples": row["DOLOS samples"],
            "Official guests": row["Official guests"],
            "Transcript status": "indexed_full_episode_transcript" if topic_id else "not_found_in_forum_index",
            "Transcript URL": f"https://transcripts.foreverdreaming.org/viewtopic.php?t={topic_id}" if topic_id else "",
            "Print URL": f"https://transcripts.foreverdreaming.org/viewtopic.php?t={topic_id}&view=print" if topic_id else "",
            "Speaker attribution": "sporadic explicit cues only; most dialogue is unlabelled" if topic_id else "not assessed",
            "Limitations": "Full episode text; no timestamps; explicit NAME: and NAME ACTION cues are high-confidence anchors but do not cover every turn",
        })
    return rows


def build_rows():
    mapping = read_csv(MAPPING_CSV)
    fetch = json.loads(FETCH_JSON.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))
    fetch_by_code = {row["episode_code"]: row for row in fetch}
    reg_by_code = {row["episode_code"]: row for row in registry}

    video_rows = []
    aggregates = defaultdict(lambda: {"videos": 0, "samples": 0, "ids": []})
    for row in mapping:
        code = row["matched_episode"]
        src = fetch_by_code[code]
        samples = int(row["sample_count"])
        aggregates[code]["videos"] += 1
        aggregates[code]["samples"] += samples
        aggregates[code]["ids"].append(row["youtube_id"])
        video_rows.append(
            {
                "EP token(s)": row["ep_tokens"],
                "YouTube ID": row["youtube_id"],
                "YouTube URL(s)": row["youtube_urls"],
                "DOLOS samples": samples,
                "DOLOS participants": row["dolos_participants"],
                "Mapped WILTY episode": code,
                "Mapping confidence": row["confidence"],
                "Mapping method": row["match_method"],
                "Match score": float(row["match_score"]),
                "Score margin": float(row["score_margin"]),
                "Matched people": row["matched_people"],
                "Unmatched people": row["unmatched_people"],
                "Second candidate": row["second_candidate"],
                "Subsaga ASS": src["ass_status"],
                "Subsaga SRT": src["srt_status"],
                "Subsaga episode page": src["subsaga_page_url"],
                "WILTY Wiki discovery": wiki_discovery_status(code),
                "WILTY Wiki direct access": normalize_fetch_status(src["wilty_wiki_status"]),
                "WILTY Wiki transcript URL": src["wilty_wiki_url"],
                "Official episode list": row["official_list_url"],
            }
        )

    episode_rows = []
    for code in sorted(aggregates):
        src = fetch_by_code[code]
        reg = reg_by_code.get(code, {})
        agg = aggregates[code]
        episode_rows.append(
            {
                "Episode code": code,
                "Series": int(src["series"]),
                "Episode": str(src["episode"]),
                "Official guests": "; ".join(reg.get("guests", [])),
                "DOLOS videos": agg["videos"],
                "DOLOS samples": agg["samples"],
                "YouTube IDs": "; ".join(agg["ids"]),
                "Subsaga page status": src["subsaga_page_status"],
                "ASS status": src["ass_status"],
                "SRT status": src["srt_status"],
                "Subsaga page URL": src["subsaga_page_url"],
                "ASS source URL": src["ass_url"],
                "SRT source URL": src["srt_url"],
                "ASS local path": src["ass_path"],
                "SRT local path": src["srt_path"],
                "WILTY Wiki discovery": wiki_discovery_status(code),
                "WILTY Wiki direct access": normalize_fetch_status(src["wilty_wiki_status"]),
                "WILTY Wiki HTTP": src["wilty_wiki_http"],
                "WILTY Wiki transcript URL": src["wilty_wiki_url"],
                "Notes": " | ".join(src.get("notes", [])),
            }
        )
    return video_rows, episode_rows


def autosize(ws, max_width=60):
    for column in ws.columns:
        letter = column[0].column_letter
        max_len = 0
        for cell in column[:250]:
            value = "" if cell.value is None else str(cell.value)
            max_len = max(max_len, max((len(line) for line in value.splitlines()), default=0))
        ws.column_dimensions[letter].width = min(max(max_len + 2, 10), max_width)


def add_table_sheet(wb, name: str, rows: list[dict], table_name: str):
    ws = wb.create_sheet(name)
    headers = list(rows[0])
    ws.append(headers)
    for row in rows:
        ws.append([row[h] for h in headers])
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if isinstance(cell.value, str) and cell.value.startswith("http"):
                cell.hyperlink = cell.value
                cell.style = "Hyperlink"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    tab = Table(displayName=table_name, ref=ws.dimensions)
    tab.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2", showFirstColumn=False, showLastColumn=False,
        showRowStripes=True, showColumnStripes=False
    )
    ws.add_table(tab)
    autosize(ws)
    return ws


def create_workbook(video_rows, episode_rows, wiki_rows, forever_rows, style_rows, unresolved):
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = "autoNoTable"
    wb.calculation.iterate = True
    wb.calculation.iterateCount = 100
    wb.calculation.iterateDelta = 0.001

    total_samples = sum(row["DOLOS samples"] for row in video_rows)
    ass_samples = sum(row["DOLOS samples"] for row in video_rows if row["Subsaga ASS"] == "downloaded")
    total_videos = len(video_rows)
    ass_videos = sum(row["Subsaga ASS"] == "downloaded" for row in video_rows)
    confidence = Counter(row["Mapping confidence"] for row in video_rows)
    summary = [
        ("DOLOS resource inventory", "Built from Dolos.xlsx; source workbook was not modified"),
        ("DOLOS samples", total_samples),
        ("Unique YouTube videos", total_videos),
        ("Mapped actual WILTY episodes", len(episode_rows)),
        ("Mapping confidence", f"high {confidence['high']}; medium {confidence['medium']}; low {confidence['low']}"),
        ("Subsaga ASS/SRT episodes downloaded", sum(row["ASS status"] == "downloaded" for row in episode_rows)),
        ("Subsaga sample coverage", f"{ass_samples}/{total_samples} = {ass_samples/total_samples:.4%}"),
        ("Subsaga video coverage", f"{ass_videos}/{total_videos} = {ass_videos/total_videos:.4%}"),
        ("Parsed ASS dialogue events", 24549),
        ("ASS style rows", len(style_rows)),
        ("Events with inline colour overrides", 3944),
        ("ASS Actor field", "No non-empty Actor values; style/colour is preserved but not treated as a person name"),
        ("WILTY Wiki", "S3E1 indexed full transcript confirmed; S3E2 linked by navigation; direct retrieval blocked (403/connectivity)"),
        ("Forever Dreaming backup", "63/65 mapped episodes have indexed full-episode text; only sporadic explicit speaker cues and no timestamps"),
        ("DecepBench text", "Whisper transcripts are described in the paper, but no public transcript corpus was found in the author repositories or releases"),
        ("Scope", "Resource organization only; no Session, S-R, or IIU comparison in this phase"),
    ]
    for key, value in summary:
        ws.append([key, value])
    ws["A1"].font = Font(bold=True, size=16, color="FFFFFF")
    ws["B1"].font = Font(bold=True, size=12, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    for row in range(2, ws.max_row + 1):
        ws.cell(row, 1).font = Font(bold=True, color="1F1F1F")
        if row % 2 == 0:
            for col in range(1, 3):
                ws.cell(row, col).fill = PatternFill("solid", fgColor="D9EAF7")
        for col in range(1, 3):
            ws.cell(row, col).alignment = Alignment(vertical="top", wrap_text=True)
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 95
    ws.freeze_panes = "A2"

    add_table_sheet(wb, "Video Mapping", video_rows, "VideoMappingTable")
    add_table_sheet(wb, "Episode Sources", episode_rows, "EpisodeSourcesTable")
    add_table_sheet(wb, "Wiki Manual Links", wiki_rows, "WikiManualLinksTable")
    add_table_sheet(wb, "ForeverDreaming", forever_rows, "ForeverDreamingTable")
    add_table_sheet(wb, "DecepBench", decepbench_rows(), "DecepBenchTable")
    add_table_sheet(wb, "ASS Styles", style_rows, "AssStylesTable")
    add_table_sheet(wb, "Unresolved", unresolved, "UnresolvedTable")

    thin = Side(style="thin", color="B7B7B7")
    for sheet in wb.worksheets:
        sheet.sheet_view.showGridLines = False
        for row in sheet.iter_rows():
            for cell in row:
                cell.border = Border(bottom=thin)
                new_font = copy(cell.font)
                new_font.name = "Helvetica Neue"
                if not (sheet.title == "Summary" and cell.row == 1):
                    new_font.sz = 10
                cell.font = new_font
    wb._named_styles[0].font = Font(name="Helvetica Neue", size=10)
    return wb


def patch_theme_fonts(path: Path):
    """Replace Office default Latin theme fonts without changing workbook content."""
    tmp = path.with_suffix(".theme-patched.xlsx")
    with zipfile.ZipFile(path, "r") as source, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as target:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename == "xl/theme/theme1.xml":
                data = data.replace(b"Cambria", b"Helvetica Neue").replace(b"Calibri", b"Helvetica Neue")
            target.writestr(item, data)
    tmp.replace(path)


def make_readme(path: Path, summary: dict):
    text = f"""# DOLOS WILTY source resource package

Generated: 2026-12-17 (Asia/Shanghai)

## Scope

This package only organizes source resources derived from `Dolos.xlsx`. It does not compare or modify Session, S-R, or IIU annotations, and it does not use truth/deception labels for dialogue recovery.

## Coverage

- DOLOS rows: {summary['samples_total']}
- YouTube videos: {summary['videos_total']}
- Actual WILTY episode codes: {summary['episodes_total']}
- Subsaga ASS/SRT episodes downloaded: {summary['ass_episodes']}
- Samples covered by Subsaga ASS: {summary['ass_samples']} ({summary['ass_sample_coverage']:.4%})
- Videos covered by Subsaga ASS: {summary['ass_videos']} ({summary['ass_video_coverage']:.4%})
- Parsed ASS dialogue events: 24,549
- Forever Dreaming indexed full-episode links: 63 / 65 mapped episodes

## Important limitations

- ASS style colours are retained exactly, including inline overrides, but the Actor field is empty in every downloaded episode. Colours must not be treated as fixed speaker identities without external evidence.
- WILTY Wiki is the second source. Series 3 Episode 1 is confirmed as an indexed, named-speaker transcript; its navigation points to Series 3 Episode 2. Direct automated retrieval is currently blocked by HTTP 403/connectivity, so candidate-page discovery and local-download status are separate fields.
- Forever Dreaming was discovered as an additional backup source. It has full-episode text for 63 mapped episodes and sporadic high-confidence `NAME:` / `NAME ACTION` cues, but most dialogue is unlabelled and it has no timestamps. Print URLs are retained separately.
- `parse_foreverdreaming_saved_html.py` parses a browser-saved completed page without inventing speakers: explicit cues are retained and every other line is marked `unattributed_text`.
- DecepBench documents clip-level Whisper transcripts with 10% manual validation, but no public transcript corpus was found in the checked author repositories, releases, or tags.
- Low/medium mapping cases are retained in the Unresolved sheet and are not silently forced.
- Different YouTube edits can have timing offsets from full BBC episode captions.

## Key files

- `manifests/video_mapping.csv`: one row per DOLOS YouTube video.
- `manifests/episode_sources.csv`: one row per mapped WILTY episode and source status.
- `manifests/wilty_wiki_manual_links.csv`: clickable candidate transcript/episode links for manual retrieval.
- `research/DecepBench_text_resource_findings.md`: paper/repository audit of DecepBench transcript availability.
- `manifests/foreverdreaming_links.csv`: additional full-episode transcript links discovered during source research.
- `parsed/subsaga_dialogue_full.csv`: complete parsed ASS events with timestamps, raw text, plain text, style and colour metadata.
- `parsed/subsaga_ass_styles.csv`: per-episode style definitions and event counts.
- `raw/subsaga/`: original downloaded ASS/SRT files.
- `checkpoint/CHECKPOINT.md`: resumable work checkpoint.
"""
    path.write_text(text, encoding="utf-8")


def main():
    video_rows, episode_rows = build_rows()
    wiki_rows = build_wiki_manual_rows(episode_rows)
    forever_rows = build_foreverdreaming_rows(episode_rows)
    style_rows = read_csv(PARSED / "subsaga_ass_styles.csv")
    for row in style_rows:
        row["series"] = int(row["series"])
        row["dialogue_event_count"] = int(row["dialogue_event_count"])

    unresolved = [
        {"YouTube ID": row["YouTube ID"], "EP token(s)": row["EP token(s)"],
         "Tentative mapping": row["Mapped WILTY episode"], "Confidence": row["Mapping confidence"],
         "Reason": row["Mapping method"], "Participants": row["DOLOS participants"],
         "Second candidate": row["Second candidate"]}
        for row in video_rows if row["Mapping confidence"] != "high"
    ]

    manifest_csv = OUTPUTS / "DOLOS_WILTY_resource_manifest.csv"
    dialogue_csv = OUTPUTS / "DOLOS_Subsaga_dialogue_full.csv"
    styles_csv = OUTPUTS / "DOLOS_Subsaga_ASS_styles.csv"
    wiki_csv = OUTPUTS / "DOLOS_WILTY_Wiki_manual_links.csv"
    forever_csv = OUTPUTS / "DOLOS_ForeverDreaming_transcript_links.csv"
    decepbench_note = OUTPUTS / "DecepBench_text_resource_findings.md"
    workbook_path = OUTPUTS / "DOLOS_WILTY_resource_inventory_v2.xlsx"
    archive_path = OUTPUTS / "DOLOS_WILTY_resource_package_v2.zip"
    write_csv(manifest_csv, episode_rows)
    write_csv(wiki_csv, wiki_rows)
    write_csv(forever_csv, forever_rows)
    shutil.copy2(PARSED / "subsaga_dialogue_full.csv", dialogue_csv)
    shutil.copy2(PARSED / "subsaga_ass_styles.csv", styles_csv)
    shutil.copy2(ROOT / "DECEPBENCH_TEXT_RESOURCE_FINDINGS.md", decepbench_note)
    wb = create_workbook(video_rows, episode_rows, wiki_rows, forever_rows, style_rows, unresolved)
    wb.save(workbook_path)
    patch_theme_fonts(workbook_path)

    total_samples = sum(r["DOLOS samples"] for r in video_rows)
    ass_samples = sum(r["DOLOS samples"] for r in video_rows if r["Subsaga ASS"] == "downloaded")
    total_videos = len(video_rows)
    ass_videos = sum(r["Subsaga ASS"] == "downloaded" for r in video_rows)
    summary = {
        "samples_total": total_samples, "videos_total": total_videos,
        "episodes_total": len(episode_rows),
        "ass_episodes": sum(r["ASS status"] == "downloaded" for r in episode_rows),
        "ass_samples": ass_samples, "ass_sample_coverage": ass_samples / total_samples,
        "ass_videos": ass_videos, "ass_video_coverage": ass_videos / total_videos,
    }
    readme = ROOT / "RESOURCE_README.md"
    make_readme(readme, summary)

    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(readme, "README.md")
        zf.write(ROOT / "CHECKPOINT.md", "checkpoint/CHECKPOINT.md")
        zf.write(MAPPING_CSV, "manifests/video_mapping.csv")
        zf.write(manifest_csv, "manifests/episode_sources.csv")
        zf.write(wiki_csv, "manifests/wilty_wiki_manual_links.csv")
        zf.write(forever_csv, "manifests/foreverdreaming_links.csv")
        zf.write(ROOT / "parse_foreverdreaming_saved_html.py", "tools/parse_foreverdreaming_saved_html.py")
        zf.write(decepbench_note, "research/DecepBench_text_resource_findings.md")
        zf.write(FETCH_JSON, "manifests/resource_fetch_manifest.json")
        zf.write(ROOT / "resource_coverage_summary.json", "manifests/resource_coverage_summary.json")
        zf.write(dialogue_csv, "parsed/subsaga_dialogue_full.csv")
        zf.write(styles_csv, "parsed/subsaga_ass_styles.csv")
        for path in sorted((ROOT / "resources" / "subsaga" / "raw").rglob("*")):
            if path.is_file():
                zf.write(path, "raw/subsaga/" + path.relative_to(ROOT / "resources" / "subsaga" / "raw").as_posix())

    print(json.dumps({
        "workbook": str(workbook_path), "archive": str(archive_path),
        "manifest": str(manifest_csv), "dialogue": str(dialogue_csv),
        "styles": str(styles_csv), "wiki_manual_links": str(wiki_csv),
        "foreverdreaming_links": str(forever_csv),
        "decepbench_findings": str(decepbench_note), **summary
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
