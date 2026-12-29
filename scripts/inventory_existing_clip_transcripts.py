from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path


ROOT = Path(r"C:\Users\HRH\Desktop\实验\研究项目\dolos_win\dolos_crossmodal_pedfe_disagreement_v1")
WORKSPACE = Path(__file__).resolve().parents[1]
OUTPUTS = WORKSPACE / "outputs"
WORK = WORKSPACE / "work"


def read_csv(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    transcript_rows = read_csv(ROOT / "clip_transcript_manifest_private.csv")
    mapping_rows = read_csv(ROOT / "results" / "corrected_r0" / "r0_oof_pedfe_disagreement_private.csv")
    anchors = read_csv(OUTPUTS / "DOLOS_independent_session_anchor_index_v1.csv")

    sample_to_clip = {}
    for row in mapping_rows:
        sample_to_clip.setdefault(row["sample_id"], row["canonical_clip_stem"])
    transcript_by_clip = {}
    for row in transcript_rows:
        clip_id = sample_to_clip.get(row["sample_id"], "")
        if clip_id:
            transcript_by_clip[clip_id] = row

    output = []
    for anchor in anchors:
        transcript = transcript_by_clip.get(anchor["clip_id"])
        output.append(
            {
                "anchor_id": anchor["anchor_id"],
                "clip_id": anchor["clip_id"],
                "youtube_id": anchor["youtube_id"],
                "participant": anchor["participant"],
                "clip_start_sec": anchor["clip_start_sec"],
                "clip_end_sec": anchor["clip_end_sec"],
                "sample_id": transcript["sample_id"] if transcript else "",
                "clip_transcript_text": transcript["text"] if transcript else "",
                "selected_utterance_count": transcript["selected_utterance_count"] if transcript else "0",
                "transcript_available": "yes" if transcript and transcript["nonempty"] == "True" else "no",
                "source": str(ROOT / "clip_transcript_manifest_private.csv") if transcript else "",
                "source_nature": "raw clip-local ASR derived from episode transcript; not a prior Session/S-R/IIU annotation" if transcript else "",
            }
        )

    out = OUTPUTS / "DOLOS_existing_clip_transcripts_inventory_v1.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output[0]))
        writer.writeheader()
        writer.writerows(output)

    missing_videos = Counter(row["youtube_id"] for row in output if row["transcript_available"] == "no")
    summary = {
        "stage": "existing_clip_transcript_inventory",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "anchor_rows": len(output),
        "available_nonempty_clip_transcripts": sum(row["transcript_available"] == "yes" for row in output),
        "missing_or_empty_anchor_rows": sum(row["transcript_available"] == "no" for row in output),
        "missing_by_video": dict(missing_videos),
        "generation_used_old_session_annotations": False,
        "note": "The located clip transcripts are raw clip-local ASR. They cover the same 67 source videos as the episode ASR and do not add text for the eight copyright-unavailable videos.",
    }
    (WORK / "existing_clip_transcripts_checkpoint_v1.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(out)


if __name__ == "__main__":
    main()
