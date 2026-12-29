import csv
from collections import Counter
from pathlib import Path

out = Path(r"C:\Users\HRH\Documents\Codex\2026-12-17\dolos-session-session-s-r-iiu\outputs")
clips = list(csv.DictReader((out / "DOLOS_ISO_vs_IIU_clip_comparison_v12.csv").open(encoding="utf-8-sig")))
units = list(csv.DictReader((out / "DOLOS_IIU_to_ISO_functional_act_crosswalk_v12.csv").open(encoding="utf-8-sig")))
qs = list(csv.DictReader((out / "DOLOS_IIU_question_to_ISO_stimulus_crosswalk_v12.csv").open(encoding="utf-8-sig")))
iso = {r["clip_id"]: r for r in csv.DictReader((out / "DOLOS_ISO_clip_annotations_v1.csv").open(encoding="utf-8-sig"))}

print("=== iso response missing ===")
for r in clips:
    if r["response_text_status"] == "iso_response_missing":
        print(r["clip_id"], r["anchor_id"], r["iso_annotation_confidence"], r["legacy_iiu_text"][:160], "| iso:", r["iso_response_text"][:80], "| clip:", r["dolos_clip_text"][:80])

print("\n=== conflicting labels ===")
for r in units:
    if r["mapping_status"] == "conflicting":
        print(r["legacy_iiu_id"], r["clip_id"], r["legacy_L1"], r["legacy_operation"], r["legacy_relation_to_question"], "ISO", r["iso_task_functions"], r["iso_annotation_confidence"])
        print("  iiu:", r["legacy_text"][:120])
        print("  iso:", r["iso_text"][:120])
        print("  reason:", r["mapping_reason"][:180])

print("\n=== divergent response sample ===")
n = 0
for r in clips:
    if r["response_text_status"] == "divergent":
        n += 1
        if n <= 12:
            print(r["clip_id"], r["iso_annotation_confidence"], "sim", r["iiu_vs_iso_response_similarity"], "sess", r["session_judgment"])
            print("  iiu:", (r["legacy_iiu_text"] or "")[:110])
            print("  iso:", (r["iso_response_text"] or "")[:110])
            print("  clip:", (r["dolos_clip_text"] or "")[:110])
print("divergent total", n)

print("\n=== EP56/EP75 ISO vs clip ===")
for r in clips:
    if r["clip_id"].startswith("YW_WILTY_EP56_") or r["clip_id"].startswith("LS_WILTY_EP75_"):
        print(r["clip_id"], r["response_text_status"], "iiu-iso", r["iiu_vs_iso_response_similarity"], "iso-clip", r["iso_vs_clip_text_similarity"], "iiu-clip", r["iiu_vs_clip_text_similarity"])
        print("  iso:", (r["iso_response_text"] or "")[:90])
        print("  clip:", (r["dolos_clip_text"] or "")[:90])

print("\n=== stimulus divergent sample ===")
n = 0
for r in qs:
    if r["question_comparison_status"] == "divergent_from_iso_stimulus":
        n += 1
        if n <= 8:
            print(r["legacy_question_id"], r["clip_id"], "sim", r["iso_stimulus_similarity"], r["iso_annotation_confidence"])
            print("  oldQ:", r["legacy_question_text"][:110])
            print("  isoS:", r["iso_stimulus_text"][:110])
            print("  near:", r["v10_nearest_prior_question_text"][:110])
print("divergent questions", n)

print("\nclip class", Counter(r["clip_classification"] for r in clips))
print("iso missing clips in formal with empty iso response", sum(1 for r in clips if not r["iso_response_text"]))
