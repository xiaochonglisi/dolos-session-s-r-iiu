import csv
from pathlib import Path

root = Path(r"C:\Users\HRH\Documents\Codex\2026-12-17\dolos-session-session-s-r-iiu\outputs")
clips = {
    r["clip_id"]: r
    for r in csv.DictReader(
        (root / "DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv").open(encoding="utf-8-sig")
    )
}
sess = {
    r["claim_session_id"]: r
    for r in csv.DictReader(
        (root / "DOLOS_claim_sessions_v10_team_qa_enriched.csv").open(encoding="utf-8-sig")
    )
}
turns = list(
    csv.DictReader(
        (root / "DOLOS_claim_session_turns_v10_team_qa_enriched.csv").open(encoding="utf-8-sig")
    )
)


def show_clip(cid):
    r = clips[cid]
    print("CLIP", cid, r["participant"], r["clip_start_sec"], r["clip_end_sec"], r["v9_claim_session_id"])
    print("  text:", (r["clip_text"] or "")[:220])
    print("  wiki:", (r.get("wiki_claim_text_v9") or "")[:180])
    print("  owner:", r.get("claim_owner"), "role", r.get("clip_text_role"))


for cid in [
    "BRI_WILTY_EP58_lie_30",
    "BRI_WILTY_EP58_lie_31",
    "AN_WILTY_EP20_lie5",
    "AN_WILTY_EP20_lie6",
    "BRI_WILTY_EP61_lie_36",
    "BRI_WILTY_EP61_lie_37",
]:
    show_clip(cid)
    print()

print("==== session summaries ====")
for sid in [
    "CLAIM_SESS_0347",
    "CLAIM_SESS_0348",
    "CLAIM_SESS_0349",
    "CLAIM_SESS_0350",
    "CLAIM_SESS_0351",
    "CLAIM_SESS_0371",
    "CLAIM_SESS_0372",
    "CLAIM_SESS_0029",
    "CLAIM_SESS_0030",
    "CLAIM_SESS_0182",
    "CLAIM_SESS_0183",
    "CLAIM_SESS_0345",
    "CLAIM_SESS_0346",
]:
    s = sess[sid]
    print(
        sid,
        s["youtube_id"],
        s["actual_episode_code"],
        s["claim_owner"],
        s["wiki_round"],
        "anchor",
        s["claim_anchor_start_sec_youtube"],
        s["session_end_sec_youtube"],
        "clips",
        s["clip_ids"][:100],
    )
    print("  claim:", (s["wiki_claim_text"] or "")[:160])
    print(
        "  protagonists:",
        s["clip_protagonists"],
        "turns",
        s["turn_count"],
        "transcript",
        s["transcript_source"],
        "anchor_conf",
        s["anchor_confidence"],
        "match",
        s["anchor_match_score"],
    )

print("\n==== turns ====")
windows = [
    ("CLAIM_SESS_0348", 330, 430),
    ("CLAIM_SESS_0350", 800, 950),
    ("CLAIM_SESS_0029", 1410, 1445),
    ("CLAIM_SESS_0030", 1435, 1460),
    ("CLAIM_SESS_0182", 520, 560),
    ("CLAIM_SESS_0183", 545, 570),
    ("CLAIM_SESS_0345", 1450, 1510),
    ("CLAIM_SESS_0346", 1490, 1530),
]
for sid, t0, t1 in windows:
    print("----", sid, t0, t1)
    for t in turns:
        if t["claim_session_id"] != sid:
            continue
        st = float(t["start_sec_youtube"])
        en = float(t["end_sec_youtube"])
        if en < t0 or st > t1:
            continue
        text = (t["text"] or "")[:100]
        speaker = (t["speaker_v10"] or "")[:22]
        print(
            f"  {t['turn_index']:>3} {st:8.2f}-{en:8.2f} {speaker:22} q={t['is_question_candidate']} clips={t['overlapping_clip_ids'][:50]} | {text}"
        )
