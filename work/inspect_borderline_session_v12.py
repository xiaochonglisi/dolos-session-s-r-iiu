import csv
from pathlib import Path

root = Path(r"C:\Users\HRH\Documents\Codex\2026-12-17\dolos-session-session-s-r-iiu")
out = root / "outputs"
clips = {
    r["anchor_id"]: r
    for r in csv.DictReader((out / "DOLOS_clip_session_assignment_comparison_v12.csv").open(encoding="utf-8-sig"))
}
v10 = {
    r["anchor_id"]: r
    for r in csv.DictReader((out / "DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv").open(encoding="utf-8-sig"))
}
sess = {
    r["claim_session_id"]: r
    for r in csv.DictReader((out / "DOLOS_claim_sessions_v10_team_qa_enriched.csv").open(encoding="utf-8-sig"))
}
turns = list(csv.DictReader((out / "DOLOS_claim_session_turns_v10_team_qa_enriched.csv").open(encoding="utf-8-sig")))

ids = [
    "DOLOS_0156",
    "DOLOS_1395",
    "DOLOS_1000",
    "DOLOS_1617",
    "DOLOS_1321",
    "DOLOS_1659",
    "DOLOS_1674",
    "DOLOS_1677",
    "DOLOS_1645",
]
for aid in ids:
    c = clips[aid]
    v = v10[aid]
    sid = c["v10_claim_session_id"]
    s = sess.get(sid, {})
    print("=" * 70)
    print(aid, c["clip_id"], c["v10_participant"], "clip", c["clip_start_sec"], c["clip_end_sec"], sid)
    print(" judgment", c["judgment"], "interval", c["clip_interval_status"])
    print(" session", s.get("claim_anchor_start_sec_youtube"), s.get("session_end_sec_youtube"), s.get("claim_owner"), s.get("wiki_round"))
    print(" mapping", v.get("v9_mapping_status"), v.get("youtube_id"), "clip_text_role", v.get("clip_text_role"))
    print(" clip:", (c["clip_text"] or "")[:200])
    print(" turns overlap:", (c["overlapping_v10_turn_text"] or "")[:200])
    print(" claim:", (c["v10_wiki_claim_text"] or "")[:180])
    # nearby turns by time
    start = float(c["clip_start_sec"] or 0)
    end = float(c["clip_end_sec"] or 0)
    print(" nearby turns:")
    for t in turns:
        if t["claim_session_id"] != sid and not (
            sess.get(t["claim_session_id"], {}).get("youtube_id") == v.get("youtube_id")
        ):
            continue
        if sess.get(t["claim_session_id"], {}).get("youtube_id") != v.get("youtube_id"):
            continue
        st = float(t["start_sec_youtube"])
        en = float(t["end_sec_youtube"])
        if en < start - 8 or st > end + 8:
            continue
        print(
            f"  {t['claim_session_id']} #{t['turn_index']} {st:.2f}-{en:.2f} {(t.get('speaker_v10') or '')[:18]} clips={t.get('overlapping_clip_ids','')[:40]} | {(t.get('text') or '')[:90]}"
        )

print("\n==== neighbouring sessions for lie7 / lie_30 / EP76 ====")
for sid in ["CLAIM_SESS_0075", "CLAIM_SESS_0076", "CLAIM_SESS_0085", "CLAIM_SESS_0365", "CLAIM_SESS_0368", "CLAIM_SESS_0369", "CLAIM_SESS_0014", "CLAIM_SESS_0344"]:
    s = sess[sid]
    print(sid, s["youtube_id"], s["claim_owner"], s["claim_anchor_start_sec_youtube"], s["session_end_sec_youtube"], s["clip_ids"][:90])
    print(" ", (s["wiki_claim_text"] or "")[:140])
