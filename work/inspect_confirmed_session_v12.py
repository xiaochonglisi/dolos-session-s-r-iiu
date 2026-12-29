import csv
from collections import Counter
from pathlib import Path

out = Path(r"C:\Users\HRH\Documents\Codex\2026-12-17\dolos-session-session-s-r-iiu\outputs")
clips = list(csv.DictReader((out / "DOLOS_clip_session_assignment_comparison_v12.csv").open(encoding="utf-8-sig")))
priv = list(csv.DictReader((out / "DOLOS_legacy_private_session_to_v10_crosswalk_v12.csv").open(encoding="utf-8-sig")))
topics = list(csv.DictReader((out / "DOLOS_legacy_topic_session_to_v10_comparison_v12.csv").open(encoding="utf-8-sig")))
confirmed = list(csv.DictReader((out / "DOLOS_session_confirmed_boundary_issues_v12.csv").open(encoding="utf-8-sig")))

print("=== confirmed clip judgments ===")
for r in clips:
    if r["judgment"] in {"confirmed_v10_boundary_error", "confirmed_alignment_or_timeline_mismatch"}:
        print(
            r["judgment"],
            r["anchor_id"],
            r["clip_id"],
            r["v10_participant"],
            r["clip_start_sec"],
            r["v10_claim_session_id"],
            "sim_turns",
            r["clip_text_vs_v10_overlap_turns_similarity"],
            "sim_claim",
            r["clip_text_vs_assigned_claim_similarity"],
            "better",
            r["better_neighbouring_claim_session_id"],
            "interval",
            r["clip_interval_status"],
        )
        print("  clip:", (r["clip_text"] or "")[:140])
        print("  turns:", (r["overlapping_v10_turn_text"] or "")[:140])
        print("  claim:", (r["v10_wiki_claim_text"] or "")[:140])
        print("  notes:", r["evidence_notes"][:220])

print("\n=== confirmed private sessions ===")
for r in priv:
    if r["classification"].startswith("confirmed_"):
        print(r["legacy_private_session_id"], r["structure_change"], r["classification"], r["v10_claim_session_ids"], r["legacy_clip_ids"])
        print(" ", r["classification_reason"])

print("\n=== confirmed topics ===")
for r in topics:
    if r["classification"].startswith("confirmed_"):
        print(
            r["legacy_topic_id"],
            r["legacy_protagonist"],
            r["classification"],
            r["v10_claim_session_ids"],
            "cov",
            r["legacy_token_coverage_in_v10"],
            r["text_change"],
        )
        print("  opening:", (r["legacy_opening_text"] or "")[:120])
        print("  claim:", (r["v10_claim_text"] or "")[:120])

print("\n=== split private ===")
for r in priv:
    if r["structure_change"] in {"old_split_in_v10", "old_split_and_v10_merge", "partial_canonical_coexistence", "unmapped"}:
        print(r["legacy_private_session_id"], r["structure_change"], r["classification"], r["v10_claim_session_ids"], r["legacy_clip_ids"])

print("\nconfirmed asset counts", Counter((r["asset"], r["classification"]) for r in confirmed))
print("clip interval", Counter(r["clip_interval_status"] for r in clips))
print("low turn sim formal", sum(1 for r in clips if r["in_legacy_formal_1479"]=="yes" and r["v10_claim_session_id"] and float(r["clip_text_vs_v10_overlap_turns_similarity"] or 0) < 0.22 and r["overlapping_v10_turn_text"]))
