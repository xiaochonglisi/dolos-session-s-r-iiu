from __future__ import annotations

import csv
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableStyleInfo


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
TARGET = OUT / "DOLOS_ISO24617_clip_annotations_v1.xlsx"
PRIMARY = "233B50"
SECONDARY = "336B87"
WHITE = "FFFFFF"
LIGHT = "A9BCC9"


def rows_from_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        yield from csv.reader(handle)


def title(ws, last_col: int, text: str):
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 2.83203125
    ws["B2"] = text
    ws["B2"].font = Font(name="Helvetica Neue", size=14, bold=True, color=PRIMARY)
    ws["B3"] = ws.title
    ws["B3"].font = Font(name="Helvetica Neue", size=10, italic=True, color="666666")
    edge = Side(style="thin", color=LIGHT)
    for column in range(2, last_col + 1):
        cell = ws.cell(2, column)
        if column > 2:
            cell.value = " "
        cell.border = Border(bottom=edge)


def header_style(row):
    for cell in row:
        cell.fill = PatternFill("solid", fgColor=PRIMARY)
        cell.font = Font(name="Helvetica Neue", size=10, bold=True, color=WHITE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def add_csv_sheet(wb: Workbook, name: str, path: Path, table_name: str):
    ws = wb.create_sheet(name)
    rows = list(rows_from_csv(path))
    column_count = len(rows[0])
    title(ws, column_count + 1, f"DOLOS ISO 24617-2 {name.lower()}")
    for r_idx, row in enumerate(rows, start=5):
        for c_idx, value in enumerate(row, start=2):
            cell = ws.cell(r_idx, c_idx, value)
            cell.font = Font(name="Helvetica Neue", size=10)
            cell.alignment = Alignment(vertical="center")
    header_style(ws[5][1 : column_count + 1])
    headers = rows[0]
    for c_idx, field in enumerate(headers, start=2):
        letter = ws.cell(5, c_idx).column_letter
        ws.column_dimensions[letter].width = 42 if any(
            token in field.lower() for token in ("text", "reason", "notes")
        ) else min(max(len(field) + 2, 11), 23)
        if any(token in field.lower() for token in ("text", "reason", "notes", "ids")):
            for row_idx in range(6, len(rows) + 5):
                ws.cell(row_idx, c_idx).alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "C6"
    ws.auto_filter.ref = f"B5:{ws.cell(len(rows)+4, column_count+1).coordinate}"
    table = Table(displayName=table_name, ref=ws.auto_filter.ref)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2", showFirstColumn=False, showLastColumn=False,
        showRowStripes=True, showColumnStripes=False,
    )
    ws.add_table(table)
    return ws


def main():
    checkpoint = json.loads((ROOT / "work" / "iso24617_clip_annotation_checkpoint_v1.json").read_text(encoding="utf-8"))
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    title(ws, 8, "DOLOS ISO 24617-2 clip annotations")
    ws.append([])
    metrics = [
        ("Clip anchors", checkpoint["clip_rows"]),
        ("Functional segments", checkpoint["functional_segments"]),
        ("Dialogue acts", checkpoint["dialogue_acts"]),
        ("Dependence links", checkpoint["dependence_links"]),
        ("High confidence", checkpoint["confidence_counts"]["high"]),
        ("Medium confidence", checkpoint["confidence_counts"]["medium"]),
        ("Low confidence", checkpoint["confidence_counts"]["low"]),
        ("Review queue", checkpoint["review_queue"]),
    ]
    ws["B5"], ws["C5"] = "Metric", "Count"
    for idx, pair in enumerate(metrics, start=6):
        ws.cell(idx, 2, pair[0])
        ws.cell(idx, 3, pair[1])
    ws["E5"], ws["F5"], ws["G5"], ws["H5"] = "Scope", "Value", "Source", "Notes"
    scope = [
        ("Profile", "DOLOS V1.1", "ISO 24617-2:2020", "Automatic baseline; not gold"),
        ("Taxonomy", "DIT++ 5.2", "https://dit.uvt.nl/", "Task functions and selected multidimensional candidates"),
        ("Context", "v10 claim Sessions", "", "Old IIU/S-R not used as labels"),
        ("Truth/lie", "", "", "Not used"),
        ("Full detail", "CSV files", "", "Segments, dialogue acts and links remain separate"),
    ]
    for idx, values in enumerate(scope, start=6):
        for col, value in enumerate(values, start=5):
            ws.cell(idx, col, value)
    header_style(ws[5][1:3])
    header_style(ws[5][4:8])
    for row in ws.iter_rows(min_row=6, max_row=13, min_col=2, max_col=8):
        for cell in row:
            cell.font = Font(name="Helvetica Neue", size=10)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
    for col, width in {"B":28, "C":14, "E":16, "F":25, "G":34, "H":42}.items():
        ws.column_dimensions[col].width = width
    ws["G7"].hyperlink = "https://dit.uvt.nl/"
    ws["G7"].style = "Hyperlink"

    add_csv_sheet(wb, "Clip annotations", OUT / "DOLOS_ISO_clip_annotations_v1.csv", "ClipAnnotations")
    review_ws = add_csv_sheet(wb, "Review queue", OUT / "DOLOS_ISO_review_queue_v1.csv", "ReviewQueue")

    guide = wb.create_sheet("Label guide")
    title(guide, 6, "DOLOS ISO 24617-2 label guide")
    headers = ["Dimension", "Function", "Use", "Dependence", "Automatic status"]
    for col, value in enumerate(headers, start=2):
        guide.cell(5, col, value)
    guide_rows = [
        ("Task", "Inform", "Unsolicited information or claim", "", "supported"),
        ("Task", "SetQuestion", "Open-set or WH information request", "", "supported"),
        ("Task", "PropositionalQuestion", "Question about truth of proposition", "", "supported"),
        ("Task", "CheckQuestion", "Propositional question with expected truth", "", "candidate"),
        ("Task", "ChoiceQuestion", "Select from explicit alternatives", "", "supported"),
        ("Task", "Answer", "Information satisfying a question", "functionalDependence", "supported"),
        ("Task", "Confirm", "Positive answer to propositional/check question", "functionalDependence", "supported"),
        ("Task", "Disconfirm", "Negative answer to propositional/check question", "functionalDependence", "supported"),
        ("Task", "Agreement / Disagreement", "Accept or reject another position", "functionalDependence", "candidate"),
        ("Task", "Correction", "Replace believed-wrong information", "functionalDependence", "candidate"),
        ("AutoFeedback", "ExecNegativeAutoFeedback", "Unable to execute a question, e.g. cannot recall", "feedbackDependence", "review"),
        ("TimeManagement", "Stalling", "Needs time to formulate", "", "review"),
        ("OwnCommunicationManagement", "SelfCorrection", "Explicit self-repair", "", "review"),
    ]
    for row_idx, values in enumerate(guide_rows, start=6):
        for col_idx, value in enumerate(values, start=2):
            guide.cell(row_idx, col_idx, value)
    header_style(guide[5][1:6])
    for row in guide.iter_rows(min_row=6, max_row=18, min_col=2, max_col=6):
        for cell in row:
            cell.font = Font(name="Helvetica Neue", size=10)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
    for col, width in {"B":30, "C":31, "D":48, "E":25, "F":18}.items():
        guide.column_dimensions[col].width = width
    guide.freeze_panes = "B6"

    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.iterate = True
    wb.calculation.iterateCount = 100
    wb.calculation.iterateDelta = 0.001
    wb.save(TARGET)

    reopened = load_workbook(TARGET, read_only=False, data_only=False)
    assert reopened.sheetnames == ["Summary", "Clip annotations", "Review queue", "Label guide"]
    assert reopened["Summary"]["C6"].value == checkpoint["clip_rows"]
    assert reopened["Clip annotations"].max_row == checkpoint["clip_rows"] + 5
    assert reopened["Review queue"].max_row == checkpoint["review_queue"] + 5
    print(json.dumps({"path": str(TARGET), "sheets": reopened.sheetnames, "size": TARGET.stat().st_size}, ensure_ascii=False))


if __name__ == "__main__":
    main()
