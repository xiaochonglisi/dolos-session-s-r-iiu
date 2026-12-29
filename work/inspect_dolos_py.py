from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

sys.stdout.reconfigure(encoding="utf-8")


ROOT = Path(r"C:\Users\HRH\Documents\Codex\2026-12-17\dolos-session-session-s-r-iiu")
BOOK = ROOT / "work" / "Dolos_source.xlsx"
TIMESTAMPS = Path(r"C:\Users\HRH\Desktop\实验\研究项目\数据集\Dolos\DOLOS\dolos_timestamps.csv")


def cell_payload(cell):
    return {
        "coordinate": cell.coordinate,
        "value": cell.value,
        "data_type": cell.data_type,
        "hyperlink": cell.hyperlink.target if cell.hyperlink else None,
        "number_format": cell.number_format,
    }


wb = load_workbook(BOOK, read_only=False, data_only=False)
result = {"sheets": []}
for ws in wb.worksheets:
    populated = []
    for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 15), min_col=1, max_col=min(ws.max_column, 30)):
        vals = [cell_payload(c) for c in row if c.value is not None or c.hyperlink]
        if vals:
            populated.append(vals)
    result["sheets"].append(
        {
            "title": ws.title,
            "max_row": ws.max_row,
            "max_column": ws.max_column,
            "merged_ranges": [str(r) for r in ws.merged_cells.ranges],
            "freeze_panes": str(ws.freeze_panes) if ws.freeze_panes else None,
            "sample_rows": populated,
        }
    )

with TIMESTAMPS.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.reader(f)
    timestamp_rows = []
    for i, row in enumerate(reader):
        timestamp_rows.append(row)
        if i >= 8:
            break
result["timestamps_sample"] = timestamp_rows

print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
