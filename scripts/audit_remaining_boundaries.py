import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def rows(path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


bounds = rows(OUT / "DOLOS_independent_session_boundary_refinements_v4.csv")
sessions = {row["semantic_session_id"]: row for row in rows(OUT / "DOLOS_independent_sessions_v4_semantic_boundaries.csv")}
paths = {}
for row in rows(OUT / "DOLOS_independent_session_anchor_index_v1.csv"):
    if row["raw_asr_path"]:
        paths[row["youtube_id"]] = Path(row["raw_asr_path"])

for kind in ("start", "end"):
    print(f"\n### {kind}")
    chosen = [row for row in bounds if row[f"new_{kind}_method"].startswith("fixed_") and row["youtube_id"] in paths][:12]
    for row in chosen:
        session = sessions[row["semantic_session_id"]]
        core = float(row["core_start_sec"] if kind == "start" else row["core_end_sec"])
        transcript = rows(paths[row["youtube_id"]])
        nearby = [item for item in transcript if float(item["end_sec"]) >= core - 40 and float(item["start_sec"]) <= core + 100]
        excerpt = " | ".join(f"[{item['start_sec']}-{item['end_sec']}] {item['utterance']}" for item in nearby)
        print(f"\n{row['semantic_session_id']} {row['target_participant']} core={core:.1f} claim={row['wiki_claim_text'][:100]}")
        print(excerpt[:1800])
