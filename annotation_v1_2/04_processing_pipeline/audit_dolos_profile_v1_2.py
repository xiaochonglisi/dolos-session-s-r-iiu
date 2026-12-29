#!/usr/bin/env python3
"""Quality audit for DOLOS Profile V1.2 pilot or full outputs."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = ROOT / "annotation_v1_2"


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def dist(rows: list[dict], field: str) -> dict:
    return dict(Counter(row.get(field, "") for row in rows))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["pilot", "full"], required=True)
    args = parser.parse_args()
    src = OUT_ROOT / ("05_pilot_annotation" if args.mode == "pilot" else "06_annotations/auto_preannotation")
    dest = OUT_ROOT / "07_quality_audit"
    dest.mkdir(parents=True, exist_ok=True)

    drlinks = read_csv(src / "DOLOS_ISO_drlinks_v1_2.csv")
    questions = read_csv(src / "DOLOS_ISO_question_needs_v1_2.csv")
    points = read_csv(src / "DOLOS_ISO_information_points_v1_2.csv")

    report = {
        "mode": args.mode,
        "drlink_count": len(drlinks),
        "question_count": len(questions),
        "information_point_count": len(points),
        "relation_distribution": dist(drlinks, "relation_type"),
        "relation_confidence": dist(drlinks, "confidence"),
        "relation_realization": dist(drlinks, "realization"),
        "cross_turn_links": sum(1 for row in drlinks if row.get("cross_turn") == "yes"),
        "question_need_distribution": dist(questions, "information_need"),
        "question_confidence": dist(questions, "confidence"),
        "information_status_distribution": dist(points, "information_status"),
        "scene_type_distribution": dist(points, "scene_type"),
        "point_confidence": dist(points, "confidence"),
        "review_rates": {
            "drlinks": sum(1 for row in drlinks if row.get("review_required") == "yes") / max(1, len(drlinks)),
            "questions": sum(1 for row in questions if row.get("review_required") == "yes") / max(1, len(questions)),
            "points": sum(1 for row in points if row.get("review_required") == "yes") / max(1, len(points)),
        },
        "priority_relations_present": {
            rel: any(row.get("relation_type") == rel for row in drlinks)
            for rel in ["elaboration", "cause", "purpose", "exemplification", "restatement", "expansion", "contrast", "condition"]
        },
        "required_needs_present": {
            need: any(row.get("information_need") == need for row in questions)
            for need in ["person", "time", "place", "quantity", "cause", "purpose", "manner", "evidence"]
        },
        "required_status_present": {
            status: any(row.get("information_status") == status for row in points)
            for status in ["first_mention", "restatement", "added_detail", "correction"]
        },
    }
    out = dest / f"audit_stats_{args.mode}_v1_2.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
