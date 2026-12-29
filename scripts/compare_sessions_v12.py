"""Task A: compare historical Sessions with v10 claim Sessions.

Read-only on all source files. Writes new v12 comparison outputs only.
Does not use truth/lie labels for matching or judgment.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
WORK = ROOT / "work"

LEGACY_DATA = Path(r"C:\Users\HRH\Desktop\实验\数据")
LEGACY_QA = Path(r"C:\Users\HRH\Desktop\实验\研究项目\clip_context_and_session_qa")
IIU_ROOT = Path(r"C:\Users\HRH\Desktop\实验\研究项目\IIU\dolos_iiu_release_v1")

CST = timezone(timedelta(hours=8))


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [{k: (v if v is not None else "") for k, v in row.items()} for row in csv.DictReader(handle)]


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8-sig") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    if fields is None:
        fields = list(rows[0].keys()) if rows else ["empty"]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def num(value, default=None):
    try:
        if value is None or str(value).strip() == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def norm_text(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(value or "").lower().replace("'", "'").replace("'", "'")))


def tokens(value: str) -> list[str]:
    return norm_text(value).split()


def token_set(value: str) -> set[str]:
    return set(tokens(value))


def similarity(left: str, right: str) -> float:
    a, b = norm_text(left), norm_text(right)
    if not a or not b:
        return 0.0
    aset, bset = set(a.split()), set(b.split())
    f1 = 0.0
    if aset and bset:
        overlap = len(aset & bset)
        precision = overlap / len(bset)
        recall = overlap / len(aset)
        if precision + recall:
            f1 = 2 * precision * recall / (precision + recall)
    return max(f1, SequenceMatcher(None, a, b).ratio())


def coverage(query: str, corpus: str) -> float:
    q, c = token_set(query), token_set(corpus)
    if not q:
        return 0.0
    return len(q & c) / len(q)


def unique_join(values) -> str:
    result = []
    for value in values:
        for part in str(value or "").split(";"):
            part = part.strip()
            if part and part not in result and part.lower() != "nan":
                result.append(part)
    return ";".join(result)


def parse_session_ids(value: str) -> list[str]:
    return re.findall(r"SESS_\d+", str(value or ""))


def clean_cell(value) -> str:
    text = str(value or "").strip()
    return text[:-2] if text.endswith(".0") else text


def topic_key(row: dict) -> tuple[str, str, str, str]:
    # Historical topic files are keyed by episode/protagonist/topic index.
    # The 真假 column is used only as a historical grouping key, never as a
    # truth/lie judgment for session or dialogue recovery.
    return (
        clean_cell(row.get("集数")),
        clean_cell(row.get("主角")),
        clean_cell(row.get("真假")),
        clean_cell(row.get("话题")),
    )


def session_kind(session_id: str) -> str:
    if not session_id:
        return "unmapped"
    if session_id.startswith("PARTIAL_CLAIM_SESS_"):
        return "partial"
    if session_id.startswith("CLAIM_SESS_"):
        return "canonical"
    return "other"


def overlap_seconds(a0, a1, b0, b1) -> float:
    if None in {a0, a1, b0, b1}:
        return 0.0
    return max(0.0, min(a1, b1) - max(a0, b0))


def boundary_change(old_start, old_end, new_start, new_end) -> str:
    if None in {old_start, old_end, new_start, new_end}:
        return "boundary_not_comparable"
    start_delta, end_delta = new_start - old_start, new_end - old_end
    if abs(start_delta) <= 5 and abs(end_delta) <= 5:
        return "approximately_same_within_5s"
    changes = []
    if start_delta < -5:
        changes.append("new_starts_earlier")
    elif start_delta > 5:
        changes.append("new_starts_later")
    if end_delta > 5:
        changes.append("new_ends_later")
    elif end_delta < -5:
        changes.append("new_ends_earlier")
    return "+".join(changes) if changes else "minor_change_within_5s_one_boundary"


def names_overlap(left: str, right: str) -> bool:
    def parts(value: str) -> set[str]:
        items = []
        for chunk in re.split(r"[;/,]| and ", str(value or "")):
            token = norm_text(chunk)
            if token:
                items.append(token)
                items.extend(token.split())
        return {item for item in items if len(item) >= 3}

    a, b = parts(left), parts(right)
    return bool(a and b and (a & b))


def main() -> None:
    v10_sessions = read_csv(OUTPUTS / "DOLOS_claim_sessions_v10_team_qa_enriched.csv")
    v10_turns = read_csv(OUTPUTS / "DOLOS_claim_session_turns_v10_team_qa_enriched.csv")
    v10_clips = read_csv(OUTPUTS / "DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv")
    private_rows = read_csv(LEGACY_QA / "private_task_mapping.csv")
    topic_index = read_csv(LEGACY_DATA / "按话题拆开的session.csv")
    topic_turns = read_csv(LEGACY_DATA / "按话题拆开的session文本.csv")
    iiu_clips = read_jsonl(IIU_ROOT / "clips.jsonl")
    v11_legacy = read_csv(OUTPUTS / "DOLOS_legacy_session_to_v10_crosswalk_v11.csv")
    v11_topic = read_csv(OUTPUTS / "DOLOS_v10_vs_legacy_topic_session_differences_v11.csv")
    v11_speaker = read_csv(OUTPUTS / "DOLOS_v10_vs_legacy_speaker_differences_v11.csv")

    session_by_id = {row["claim_session_id"]: row for row in v10_sessions}
    turns_by_session = defaultdict(list)
    turns_by_clip = defaultdict(list)
    for turn in v10_turns:
        turns_by_session[turn["claim_session_id"]].append(turn)
        for clip_id in str(turn.get("overlapping_clip_ids") or "").split(";"):
            clip_id = clip_id.strip()
            if clip_id:
                turns_by_clip[clip_id].append(turn)

    anchors_by_clip = defaultdict(list)
    for row in v10_clips:
        anchors_by_clip[row["clip_id"]].append(row)

    private_by_clip = {row["clip_id"]: row for row in private_rows}
    private_by_session = defaultdict(list)
    for row in private_rows:
        private_by_session[row["session_id"]].append(row)

    iiu_by_clip = {row["clip_id"]: row for row in iiu_clips}

    topic_id_by_key = {}
    for idx, row in enumerate(topic_index, start=1):
        topic_id_by_key[topic_key(row)] = f"LEGACY_TOPIC_{idx:04d}"
    topic_turns_by_id = defaultdict(list)
    for row in topic_turns:
        tid = topic_id_by_key.get(topic_key(row), "")
        if tid:
            topic_turns_by_id[tid].append(row)
    topic_index_by_id = {topic_id_by_key[topic_key(row)]: row for row in topic_index}

    v11_legacy_by_id = {row["legacy_session_id"]: row for row in v11_legacy}
    v11_topic_by_id = {row["legacy_topic_id"]: row for row in v11_topic}

    # Session time bounds from turns.
    session_bounds = {}
    session_text = {}
    session_speakers = {}
    session_question_count = {}
    session_claim_owner_turns = {}
    session_other_turns = {}
    for sid, turns in turns_by_session.items():
        starts = [num(t["start_sec_youtube"]) for t in turns if num(t["start_sec_youtube"]) is not None]
        ends = [num(t["end_sec_youtube"]) for t in turns if num(t["end_sec_youtube"]) is not None]
        session_bounds[sid] = (min(starts) if starts else None, max(ends) if ends else None)
        session_text[sid] = " ".join(t.get("text") or "" for t in turns)
        speakers = unique_join(
            t.get("speaker_v10") or t.get("speaker") or "" for t in turns
        )
        session_speakers[sid] = speakers
        session_question_count[sid] = sum(1 for t in turns if str(t.get("is_question_candidate")).lower() == "yes")
        owner = session_by_id.get(sid, {}).get("claim_owner", "")
        session_claim_owner_turns[sid] = sum(
            1 for t in turns if names_overlap(t.get("speaker_v10") or t.get("speaker") or "", owner)
        )
        session_other_turns[sid] = sum(
            1
            for t in turns
            if (t.get("speaker_v10") or t.get("speaker") or "")
            and not names_overlap(t.get("speaker_v10") or t.get("speaker") or "", owner)
        )

    def overlapping_turn_text(clip_id: str, start, end) -> str:
        texts = []
        for turn in turns_by_clip.get(clip_id, []):
            texts.append(turn.get("text") or "")
        if texts:
            return " ".join(texts)
        # Fallback: time overlap inside mapped session is handled by caller.
        return ""

    def clip_session_interval_status(clip_row: dict) -> str:
        sid = clip_row.get("v9_claim_session_id", "")
        if not sid:
            return "unmapped"
        start, end = num(clip_row.get("clip_start_sec")), num(clip_row.get("clip_end_sec"))
        bounds = session_bounds.get(sid)
        sess = session_by_id.get(sid, {})
        sess_start = num(sess.get("claim_anchor_start_sec_youtube"))
        sess_end = num(sess.get("session_end_sec_youtube"))
        if bounds and bounds[0] is not None:
            sess_start = bounds[0] if sess_start is None else min(sess_start, bounds[0])
            sess_end = bounds[1] if sess_end is None else max(sess_end, bounds[1])
        if None in {start, end, sess_start, sess_end}:
            return "time_incomplete"
        if start > end:
            return "clip_time_metadata_inverted"
        if overlap_seconds(start, end, sess_start, sess_end) > 0:
            if start < sess_start - 2 or end > sess_end + 2:
                return "clip_extends_outside_session"
            return "clip_inside_session"
        return "clip_outside_session_interval"

    # ---------- clip-level assignment ----------
    clip_rows = []
    for clip in v10_clips:
        clip_id = clip["clip_id"]
        anchor_id = clip["anchor_id"]
        v10_sid = clip.get("v9_claim_session_id", "")
        private = private_by_clip.get(clip_id, {})
        iiu = iiu_by_clip.get(clip_id, {})
        topic_ids = []
        if private:
            # topic mapping via IIU clip registry episode/topic is incomplete;
            # use v11 clip difference file later if needed. Reconstruct from
            # private session -> topic via v11 crosswalk.
            pass
        legacy_sid = private.get("session_id", "")
        v11_legacy_row = v11_legacy_by_id.get(legacy_sid, {})
        topic_ids = [x for x in str(v11_legacy_row.get("legacy_topic_ids") or "").split(";") if x]
        sess = session_by_id.get(v10_sid, {})
        turn_text = overlapping_turn_text(clip_id, num(clip.get("clip_start_sec")), num(clip.get("clip_end_sec")))
        clip_text = clip.get("clip_text", "")
        session_corpus = session_text.get(v10_sid, "")
        text_sim = similarity(clip_text, turn_text) if clip_text and turn_text else 0.0
        session_cov = coverage(clip_text, session_corpus) if clip_text and session_corpus else 0.0
        claim_sim = similarity(clip_text, sess.get("wiki_claim_text", "") or clip.get("wiki_claim_text_v9", ""))
        clip_start_n, clip_end_n = num(clip.get("clip_start_sec")), num(clip.get("clip_end_sec"))
        inverted_time = clip_start_n is not None and clip_end_n is not None and clip_start_n > clip_end_n
        owner = sess.get("claim_owner", "") or clip.get("claim_owner", "")
        participant = clip.get("participant", "")
        owner_match = names_overlap(participant, owner) if owner else False
        interval_status = clip_session_interval_status(clip)
        in_formal = "yes" if clip_id in private_by_clip else "no"
        mapping_status = clip.get("v9_mapping_status", "")
        unresolved_reason = clip.get("v9_unresolved_reason", "")

        assignment_change = "unmapped_in_v10" if not v10_sid else "mapped"
        if in_formal == "no":
            assignment_change = "v10_anchor_not_in_legacy_formal_set" if v10_sid else "v10_anchor_not_in_legacy_formal_set_and_unmapped"

        # Adjacent session claim match: detect opening clip assigned to previous session.
        next_claim_better = ""
        prev_or_next_evidence = ""
        if v10_sid and clip_text:
            start = num(clip.get("clip_start_sec"))
            youtube = clip.get("youtube_id", "")
            candidates = []
            for other in v10_sessions:
                if other.get("youtube_id") != youtube:
                    continue
                other_start = num(other.get("claim_anchor_start_sec_youtube"))
                other_end = num(other.get("session_end_sec_youtube"))
                if other_start is None or start is None:
                    continue
                if abs((other_start or 0) - start) <= 20 or (
                    other_end is not None and other_start - 15 <= start <= other_end + 5
                ):
                    candidates.append(other)
            scored = []
            for other in candidates:
                scored.append(
                    (
                        similarity(clip_text, other.get("wiki_claim_text", "")),
                        other["claim_session_id"],
                        other.get("claim_owner", ""),
                    )
                )
            scored.sort(reverse=True)
            current_score = similarity(clip_text, sess.get("wiki_claim_text", ""))
            if scored and scored[0][1] != v10_sid and scored[0][0] >= 0.45 and scored[0][0] - current_score >= 0.20:
                next_claim_better = scored[0][1]
                prev_or_next_evidence = (
                    f"clip_text_matches_{scored[0][1]}_score={scored[0][0]:.3f}_vs_current={current_score:.3f}"
                )

        evidence_notes = []
        judgment = "organization_or_stable"
        judgment_confidence = "medium"
        unresolved_reason_out = ""

        if not v10_sid:
            judgment = "unresolved"
            judgment_confidence = "low"
            unresolved_reason_out = unresolved_reason or "clip_not_mapped_to_v10_claim_session"
            evidence_notes.append("v10_mapping_status=" + mapping_status)
        elif inverted_time or interval_status == "clip_time_metadata_inverted":
            judgment = "unresolved"
            judgment_confidence = "low"
            unresolved_reason_out = "clip_start_sec_greater_than_clip_end_sec"
            evidence_notes.append("clip time metadata is inverted; session membership cannot be judged from interval overlap")
        elif not clip_text:
            judgment = "unresolved"
            judgment_confidence = "low"
            unresolved_reason_out = "clip_text_missing"
            evidence_notes.append("empty clip text; neighbouring-claim and alignment tests are not applied")
        elif (
            text_sim < 0.22
            and session_cov < 0.40
            and clip_text
            and turn_text
            and len(tokens(clip_text)) >= 8
            and len(tokens(turn_text)) >= 6
        ):
            judgment = "confirmed_alignment_or_timeline_mismatch"
            judgment_confidence = "high" if text_sim < 0.12 and session_cov < 0.30 else "medium"
            evidence_notes.append(f"clip_text_vs_overlapping_v10_turns_similarity={text_sim:.3f}")
            evidence_notes.append(f"clip_text_coverage_in_assigned_session={session_cov:.3f}")
            evidence_notes.append("DOLOS clip text is not recovered in the assigned v10 session turns")
        elif next_claim_better and turn_text and text_sim >= 0.50:
            judgment = "confirmed_v10_boundary_error"
            judgment_confidence = "high"
            evidence_notes.append(prev_or_next_evidence)
            evidence_notes.append("clip text and overlapping turns agree with each other, but match a neighbouring claim better than the assigned session claim")
        elif interval_status == "clip_outside_session_interval" and session_cov < 0.40:
            judgment = "unresolved"
            judgment_confidence = "low"
            unresolved_reason_out = "clip_time_outside_session_and_text_not_recovered"
            evidence_notes.append("clip interval is outside the assigned session and clip text is not recovered in session turns")
        elif interval_status == "clip_outside_session_interval":
            judgment = "unresolved"
            judgment_confidence = "low"
            unresolved_reason_out = "clip_time_outside_session_but_text_may_still_belong"
            evidence_notes.append("time interval mismatch alone is not treated as a confirmed boundary error")
        elif text_sim < 0.35 and clip_text and turn_text and session_cov >= 0.40:
            judgment = "unresolved"
            judgment_confidence = "low"
            unresolved_reason_out = "asr_or_window_difference_within_same_session"
            evidence_notes.append(f"overlapping-turn similarity={text_sim:.3f} but clip text coverage in session={session_cov:.3f}")
        elif session_kind(v10_sid) == "partial":
            judgment = "partial_canonical_coexistence"
            judgment_confidence = "medium"
            evidence_notes.append("clip recovered into PARTIAL claim session because target video edit differs")
        elif in_formal == "yes" and v11_legacy_row.get("change_type") == "legacy_session_split_across_v10_claim_sessions":
            judgment = "legacy_session_split_needs_review"
            judgment_confidence = "medium"
            evidence_notes.append("legacy private session clips fall into more than one v10 session")
        elif in_formal == "yes" and not owner_match and owner and participant:
            # This is My rounds can include other speakers; not automatically an error.
            judgment = "speaker_or_round_scope_difference"
            judgment_confidence = "low"
            evidence_notes.append("clip participant does not overlap v10 claim_owner; may be This is My or reaction clip")
        elif in_formal == "no":
            judgment = "extra_v10_anchor_outside_legacy_formal_1479"
            judgment_confidence = "high"
            evidence_notes.append("anchor exists in v10/ISO 1678 set but not in historical formal 1479 clip set")
        else:
            if v10_sid and legacy_sid:
                judgment = "stable_or_merge_organization"
                judgment_confidence = "medium"
            evidence_notes.append("clip mapped; no automatic boundary error declared")

        if turn_text:
            evidence_notes.append("overlapping_v10_turn_text_available")
        elif v10_sid:
            evidence_notes.append("no_overlapping_clip_id_on_v10_turns")

        clip_rows.append(
            {
                "anchor_id": anchor_id,
                "clip_id": clip_id,
                "in_legacy_formal_1479": in_formal,
                "legacy_private_session_id": legacy_sid,
                "legacy_topic_ids": unique_join(topic_ids),
                "legacy_iiu_session_id": iiu.get("session_id", ""),
                "legacy_participant": private.get("participant", "") or iiu.get("participant_id", ""),
                "v10_participant": participant,
                "clip_start_sec": clip.get("clip_start_sec", ""),
                "clip_end_sec": clip.get("clip_end_sec", ""),
                "clip_text": clip_text,
                "v10_claim_session_id": v10_sid,
                "v10_session_kind": session_kind(v10_sid),
                "v10_mapping_status": mapping_status,
                "v10_unresolved_reason": unresolved_reason,
                "v10_claim_owner": owner,
                "v10_wiki_round": sess.get("wiki_round", ""),
                "v10_wiki_claim_text": sess.get("wiki_claim_text", "") or clip.get("wiki_claim_text_v9", ""),
                "participant_overlaps_claim_owner": "yes" if owner_match else "no",
                "clip_interval_status": interval_status,
                "clip_text_vs_v10_overlap_turns_similarity": f"{text_sim:.4f}",
                "clip_text_coverage_in_assigned_session": f"{session_cov:.4f}",
                "clip_text_vs_assigned_claim_similarity": f"{claim_sim:.4f}",
                "clip_time_inverted": "yes" if inverted_time else "no",
                "better_neighbouring_claim_session_id": next_claim_better,
                "overlapping_v10_turn_text": turn_text[:500],
                "legacy_session_change_type": v11_legacy_row.get("change_type", ""),
                "assignment_scope": assignment_change,
                "judgment": judgment,
                "judgment_confidence": judgment_confidence,
                "unresolved_reason": unresolved_reason_out,
                "evidence_source": "v10_clip_mapping;v10_session_turns;legacy_private_task_mapping;iiu_clips",
                "evidence_timestamp": f"{clip.get('clip_start_sec','')}-{clip.get('clip_end_sec','')}",
                "evidence_notes": " | ".join(evidence_notes),
                "truth_lie_used": "no",
            }
        )

    clip_by_anchor = {row["anchor_id"]: row for row in clip_rows}
    clip_by_id_first = {}
    for row in clip_rows:
        clip_by_id_first.setdefault(row["clip_id"], row)

    # ---------- private session crosswalk ----------
    private_crosswalk = []
    v10_to_private = defaultdict(set)
    for sid, members in sorted(private_by_session.items()):
        clip_ids = [m["clip_id"] for m in members]
        mapped = []
        unmapped = 0
        kinds = set()
        judgments = []
        for cid in clip_ids:
            row = clip_by_id_first.get(cid)
            vsid = row["v10_claim_session_id"] if row else ""
            if vsid:
                mapped.append(vsid)
                v10_to_private[vsid].add(sid)
                kinds.add(session_kind(vsid))
            else:
                unmapped += 1
            if row:
                judgments.append(row["judgment"])
        mapped_unique = unique_join(mapped)
        mapped_ids = [x for x in mapped_unique.split(";") if x]
        if unmapped == len(clip_ids):
            structure = "unmapped"
        elif len(mapped_ids) > 1:
            structure = "old_split_in_v10"
        elif len(mapped_ids) == 1 and unmapped:
            structure = "partially_unmapped"
        else:
            structure = "maps_to_one_v10_session"
        if "partial" in kinds and "canonical" in kinds:
            structure = "partial_canonical_coexistence"

        v10_legacy_counts = []
        for vsid in mapped_ids:
            v10_legacy_counts.append(len(v10_to_private.get(vsid, set())))
        # filled after reverse index is complete; placeholder now
        private_crosswalk.append(
            {
                "legacy_private_session_id": sid,
                "legacy_clip_count": str(len(clip_ids)),
                "legacy_clip_ids": ";".join(clip_ids),
                "legacy_protagonists": unique_join(m.get("participant", "") for m in members),
                "legacy_topic_ids": v11_legacy_by_id.get(sid, {}).get("legacy_topic_ids", ""),
                "v10_claim_session_ids": mapped_unique,
                "v10_session_count": str(len(mapped_ids)),
                "unmapped_clip_count": str(unmapped),
                "structure_change": structure,
                "v11_change_type": v11_legacy_by_id.get(sid, {}).get("change_type", ""),
                "clip_judgments": unique_join(judgments),
            }
        )

    # reverse merge flags
    for row in private_crosswalk:
        ids = [x for x in row["v10_claim_session_ids"].split(";") if x]
        merge_counts = [len(v10_to_private.get(vsid, set())) for vsid in ids]
        if row["structure_change"] == "maps_to_one_v10_session" and merge_counts and merge_counts[0] > 1:
            row["structure_change"] = "old_merged_in_v10"
        elif row["structure_change"] == "old_split_in_v10" and any(c > 1 for c in merge_counts):
            row["structure_change"] = "old_split_and_v10_merge"
        row["v10_legacy_session_counts"] = unique_join(str(c) for c in merge_counts)

        judgments = set(row["clip_judgments"].split(";")) if row["clip_judgments"] else set()
        if row["structure_change"] == "unmapped":
            row["classification"] = "unresolved"
            row["classification_reason"] = "all clips unmapped in v10; cannot confirm old or new boundary"
            row["classification_confidence"] = "low"
        elif "confirmed_v10_boundary_error" in judgments:
            row["classification"] = "confirmed_v10_boundary_error"
            row["classification_reason"] = "at least one clip text/time belongs to a neighbouring claim but was assigned to this or adjacent v10 session"
            row["classification_confidence"] = "high"
        elif "confirmed_alignment_or_timeline_mismatch" in judgments:
            row["classification"] = "confirmed_alignment_or_timeline_mismatch"
            row["classification_reason"] = "clip text and overlapping v10 turns disagree; session identity cannot be treated as settled"
            row["classification_confidence"] = "medium"
        elif row["structure_change"] == "partial_canonical_coexistence":
            row["classification"] = "organization_difference_partial_canonical"
            row["classification_reason"] = "same claim appears as PARTIAL session on a different video edit and canonical session on the target edit"
            row["classification_confidence"] = "high"
        elif row["structure_change"] in {"old_merged_in_v10", "maps_to_one_v10_session"}:
            row["classification"] = "organization_difference_only"
            row["classification_reason"] = "v10 keeps or merges clips of the same claim round; longer claim-centered grouping is not itself an error"
            row["classification_confidence"] = "medium"
        elif row["structure_change"] in {"old_split_in_v10", "old_split_and_v10_merge"}:
            row["classification"] = "unresolved_split"
            row["classification_reason"] = "legacy session spans multiple v10 sessions; requires claim-text and turn review"
            row["classification_confidence"] = "medium"
        else:
            row["classification"] = "unresolved"
            row["classification_reason"] = "structure not classifiable from current evidence"
            row["classification_confidence"] = "low"
        row["evidence_source"] = "legacy_private_task_mapping;v10_clip_mapping;v10_turns"
        row["truth_lie_used"] = "no"

    # refine split sessions with claim identity
    for row in private_crosswalk:
        if row["structure_change"] not in {"old_split_in_v10", "old_split_and_v10_merge", "partial_canonical_coexistence"}:
            continue
        ids = [x for x in row["v10_claim_session_ids"].split(";") if x]
        claims = [norm_text(session_by_id.get(i, {}).get("wiki_claim_text", "")) for i in ids]
        owners = [session_by_id.get(i, {}).get("claim_owner", "") for i in ids]
        kinds = {session_kind(i) for i in ids}
        if kinds == {"partial", "canonical"} and len(set(claims)) == 1:
            row["classification"] = "organization_difference_partial_canonical"
            row["classification_reason"] = "PARTIAL and canonical IDs share the same wiki claim text"
            row["classification_confidence"] = "high"
            row["structure_change"] = "partial_canonical_coexistence"
        elif row["classification"] == "confirmed_v10_boundary_error":
            continue
        elif len(set(c for c in claims if c)) > 1:
            # Old session mixed two claims OR v10 split one historical topic.
            # Check whether clip texts support two claims.
            clip_ids = row["legacy_clip_ids"].split(";")
            claim_hits = []
            for cid in clip_ids:
                crow = clip_by_id_first.get(cid, {})
                scores = [
                    (similarity(crow.get("clip_text", ""), session_by_id.get(i, {}).get("wiki_claim_text", "")), i)
                    for i in ids
                ]
                scores.sort(reverse=True)
                if scores:
                    claim_hits.append(scores[0][1] if scores[0][0] >= 0.28 else crow.get("v10_claim_session_id", ""))
            # Mixed-claim evidence is recorded, but a spanning clip or a
            # reaction inside the previous round is not automatically an old error.
            row["classification"] = "unresolved_split"
            row["classification_reason"] = (
                "legacy session maps to multiple v10 claims; clip-span, reaction-in-previous-round, "
                "or mixed-claim grouping remain distinguishable only after turn review"
            )
            row["classification_confidence"] = "medium"
            if len(set(h for h in claim_hits if h)) > 1:
                row["classification_reason"] += "; clip texts currently align with more than one v10 claim"

    # ---------- v10 to private ----------
    v10_crosswalk = []
    private_ids_by_v10 = defaultdict(set)
    for row in private_crosswalk:
        for vsid in [x for x in row["v10_claim_session_ids"].split(";") if x]:
            private_ids_by_v10[vsid].add(row["legacy_private_session_id"])
    for sess in v10_sessions:
        sid = sess["claim_session_id"]
        legacy_ids = sorted(private_ids_by_v10.get(sid, set()))
        if not legacy_ids:
            change = "no_legacy_formal_clip"
        elif len(legacy_ids) == 1:
            change = "one_legacy_session"
        else:
            change = "v10_merges_multiple_legacy_sessions"
        turns = turns_by_session.get(sid, [])
        bounds = session_bounds.get(sid, (None, None))
        v10_crosswalk.append(
            {
                "v10_claim_session_id": sid,
                "youtube_id": sess.get("youtube_id", ""),
                "episode": sess.get("actual_episode_code", ""),
                "claim_owner": sess.get("claim_owner", ""),
                "wiki_round": sess.get("wiki_round", ""),
                "wiki_claim_text": sess.get("wiki_claim_text", ""),
                "session_start_sec": sess.get("claim_anchor_start_sec_youtube", ""),
                "session_end_sec": sess.get("session_end_sec_youtube", ""),
                "turn_start_sec": "" if bounds[0] is None else f"{bounds[0]:.3f}",
                "turn_end_sec": "" if bounds[1] is None else f"{bounds[1]:.3f}",
                "turn_count": str(len(turns)),
                "question_candidate_count": str(session_question_count.get(sid, 0)),
                "claim_owner_turn_count": str(session_claim_owner_turns.get(sid, 0)),
                "other_or_unknown_turn_count": str(session_other_turns.get(sid, 0)),
                "v10_speakers": session_speakers.get(sid, ""),
                "clip_count": sess.get("clip_count", ""),
                "clip_ids": sess.get("clip_ids", ""),
                "legacy_private_session_ids": ";".join(legacy_ids),
                "legacy_private_session_count": str(len(legacy_ids)),
                "structure_change": change,
                "adds_question_context": "yes" if session_question_count.get(sid, 0) else "no",
                "adds_claim_owner_answers": "yes" if session_claim_owner_turns.get(sid, 0) else "no",
                "adds_other_speaker_turns": "yes" if session_other_turns.get(sid, 0) else "no",
                "classification": (
                    "organization_difference_merge"
                    if change == "v10_merges_multiple_legacy_sessions"
                    else "stable_or_no_legacy_overlap"
                    if change != "v10_merges_multiple_legacy_sessions"
                    else "organization_difference_only"
                ),
                "evidence_source": "v10_sessions;v10_turns;legacy_private_task_mapping",
                "truth_lie_used": "no",
            }
        )

    # ---------- topic session comparison ----------
    topic_rows = []
    for tid, index_row in topic_index_by_id.items():
        v11 = v11_topic_by_id.get(tid, {})
        legacy_sids = parse_session_ids(index_row.get("原session", "")) or parse_session_ids(v11.get("legacy_session_ids", ""))
        clip_ids = []
        for sid in legacy_sids:
            clip_ids.extend(m["clip_id"] for m in private_by_session.get(sid, []))
        clip_ids = list(dict.fromkeys(clip_ids))
        mapped_v10 = unique_join(
            clip_by_id_first.get(cid, {}).get("v10_claim_session_id", "") for cid in clip_ids
        )
        v10_ids = [x for x in mapped_v10.split(";") if x]
        turns = topic_turns_by_id.get(tid, [])
        legacy_text = " ".join(t.get("文本") or "" for t in turns)
        speakers_legacy = unique_join(t.get("谁") or "" for t in turns)
        starts = [num(t.get("句开始")) for t in turns if num(t.get("句开始")) is not None]
        ends = [num(t.get("句结束")) for t in turns if num(t.get("句结束")) is not None]
        legacy_start = min(starts) if starts else num(index_row.get("开头秒"))
        legacy_end = max(ends) if ends else num(index_row.get("结束秒"))
        v10_texts = []
        v10_starts = []
        v10_ends = []
        q_count = 0
        owner_turns = 0
        other_turns = 0
        v10_speaker_set = []
        for vsid in v10_ids:
            v10_texts.append(session_text.get(vsid, ""))
            b = session_bounds.get(vsid, (None, None))
            if b[0] is not None:
                v10_starts.append(b[0])
            if b[1] is not None:
                v10_ends.append(b[1])
            q_count += session_question_count.get(vsid, 0)
            owner_turns += session_claim_owner_turns.get(vsid, 0)
            other_turns += session_other_turns.get(vsid, 0)
            v10_speaker_set.append(session_speakers.get(vsid, ""))
        v10_text = " ".join(v10_texts)
        v10_start = min(v10_starts) if v10_starts else None
        v10_end = max(v10_ends) if v10_ends else None
        cov_legacy_in_v10 = coverage(legacy_text, v10_text) if legacy_text and v10_text else 0.0
        cov_v10_in_legacy = coverage(v10_text, legacy_text) if legacy_text and v10_text else 0.0
        if not v10_ids:
            structure = "unmapped"
        elif len(v10_ids) > 1:
            structure = "old_split_in_v10"
        else:
            structure = "maps_to_one_v10_session"
        bchange = boundary_change(legacy_start, legacy_end, v10_start, v10_end)
        if not legacy_text:
            text_change = "legacy_text_missing"
        elif not v10_text:
            text_change = "not_compared"
        elif cov_legacy_in_v10 >= 0.85 and cov_v10_in_legacy < 0.70:
            text_change = "v10_adds_substantial_context"
        elif cov_legacy_in_v10 >= 0.85:
            text_change = "text_substantially_overlaps"
        elif cov_legacy_in_v10 >= 0.60:
            text_change = "partial_legacy_text_coverage"
        else:
            text_change = "substantial_legacy_text_not_found_in_v10"

        clip_judgments = unique_join(clip_by_id_first.get(cid, {}).get("judgment", "") for cid in clip_ids)
        if structure == "unmapped":
            classification = "unresolved"
            reason = "topic clips unmapped in v10"
            conf = "low"
        elif "confirmed_alignment_or_timeline_mismatch" in clip_judgments or (
            text_change == "substantial_legacy_text_not_found_in_v10" and cov_legacy_in_v10 < 0.55
        ):
            classification = "confirmed_alignment_or_timeline_mismatch"
            reason = "legacy topic text is largely absent from mapped v10 session text, or clip text is not recovered in assigned session turns"
            conf = "medium"
        elif "confirmed_v10_boundary_error" in clip_judgments:
            classification = "confirmed_v10_boundary_error"
            reason = "at least one topic clip is assigned to a v10 session whose claim does not match the clip text"
            conf = "high"
        elif structure == "old_split_in_v10":
            classification = "unresolved_split"
            reason = "historical topic maps to multiple v10 sessions; may be mixed claims, clip spanning, or partial/canonical coexistence"
            conf = "medium"
        elif bchange in {"new_ends_later", "new_starts_earlier", "new_starts_earlier+new_ends_later"} and text_change in {
            "v10_adds_substantial_context",
            "text_substantially_overlaps",
        }:
            classification = "organization_difference_boundary_expansion"
            reason = "v10 extends the claim round with preamble, questions and answers; legacy text remains covered"
            conf = "medium"
        elif text_change == "partial_legacy_text_coverage":
            classification = "unresolved"
            reason = "legacy text only partly found in v10; may be ASR wording, edit difference, or boundary gap"
            conf = "low"
        else:
            classification = "organization_difference_only"
            reason = "topic maps to one v10 claim session without confirmed boundary contradiction"
            conf = "medium"

        # Enrichment flags
        adds_questions = "yes" if q_count else "no"
        adds_answers = "yes" if owner_turns else "no"
        adds_others = "yes" if other_turns else "no"
        starts_earlier = "yes" if legacy_start is not None and v10_start is not None and v10_start < legacy_start - 5 else "no"

        topic_rows.append(
            {
                "legacy_topic_id": tid,
                "legacy_episode": clean_cell(index_row.get("集数")),
                "legacy_protagonist": clean_cell(index_row.get("主角")),
                "legacy_topic_index": clean_cell(index_row.get("话题")),
                "legacy_session_ids": ";".join(legacy_sids),
                "legacy_clip_count": str(len(clip_ids)),
                "legacy_clip_ids": ";".join(clip_ids),
                "v10_claim_session_ids": mapped_v10,
                "v10_session_count": str(len(v10_ids)),
                "structure_change": structure,
                "legacy_start_sec": "" if legacy_start is None else f"{legacy_start:.3f}",
                "legacy_end_sec": "" if legacy_end is None else f"{legacy_end:.3f}",
                "v10_start_sec": "" if v10_start is None else f"{v10_start:.3f}",
                "v10_end_sec": "" if v10_end is None else f"{v10_end:.3f}",
                "boundary_change": bchange,
                "legacy_token_coverage_in_v10": f"{cov_legacy_in_v10:.4f}",
                "v10_token_coverage_in_legacy": f"{cov_v10_in_legacy:.4f}",
                "text_change": text_change,
                "legacy_speakers": speakers_legacy,
                "v10_speakers": unique_join(v10_speaker_set),
                "v10_question_candidate_count": str(q_count),
                "v10_adds_questions": adds_questions,
                "v10_adds_claim_owner_answers": adds_answers,
                "v10_adds_other_speaker_turns": adds_others,
                "v10_starts_earlier_than_legacy": starts_earlier,
                "legacy_opening_text": (index_row.get("开头一句") or "")[:240],
                "v10_claim_text": unique_join(session_by_id.get(i, {}).get("wiki_claim_text", "") for i in v10_ids)[:300],
                "clip_judgments": clip_judgments,
                "classification": classification,
                "classification_reason": reason,
                "classification_confidence": conf,
                "evidence_source": "legacy_topic_session_text;v10_turns;v10_clip_mapping",
                "truth_lie_used_for_judgment": "no",
            }
        )

    # refine split topics
    for row in topic_rows:
        if row["structure_change"] != "old_split_in_v10":
            continue
        ids = [x for x in row["v10_claim_session_ids"].split(";") if x]
        kinds = {session_kind(i) for i in ids}
        claims = {norm_text(session_by_id.get(i, {}).get("wiki_claim_text", "")) for i in ids}
        if kinds == {"partial", "canonical"} and len(claims) == 1:
            row["classification"] = "organization_difference_partial_canonical"
            row["classification_reason"] = "topic clips split only because PARTIAL and canonical sessions coexist for the same claim"
            row["classification_confidence"] = "high"
            row["structure_change"] = "partial_canonical_coexistence"
        elif row["classification"] in {
            "confirmed_v10_boundary_error",
            "confirmed_alignment_or_timeline_mismatch",
        }:
            continue
        elif len(claims) > 1:
            row["classification"] = "unresolved_split"
            row["classification_reason"] = "historical topic spans multiple distinct v10 claims; inspect whether old topic mixed claims or a clip spans the cut"
            row["classification_confidence"] = "medium"

    # ---------- review lists ----------
    confirmed_rows = []
    organization_rows = []
    unresolved_rows = []

    def add_review(bucket, asset, record_id, classification, reason, confidence, evidence, timestamp, extra):
        item = {
            "asset": asset,
            "record_id": record_id,
            "classification": classification,
            "classification_reason": reason,
            "classification_confidence": confidence,
            "evidence_source": evidence,
            "evidence_timestamp": timestamp,
            "unresolved_reason": extra.get("unresolved_reason", ""),
            "related_ids": extra.get("related_ids", ""),
            "evidence_quote": extra.get("evidence_quote", "")[:400],
            "notes": extra.get("notes", ""),
            "truth_lie_used": "no",
        }
        bucket.append(item)

    for row in clip_rows:
        extra = {
            "related_ids": unique_join(
                [row["legacy_private_session_id"], row["v10_claim_session_id"], row["better_neighbouring_claim_session_id"]]
            ),
            "evidence_quote": row["clip_text"],
            "notes": row["evidence_notes"],
            "unresolved_reason": row["unresolved_reason"],
        }
        if row["judgment"] in {
            "confirmed_v10_boundary_error",
            "confirmed_alignment_or_timeline_mismatch",
        }:
            add_review(
                confirmed_rows,
                "clip",
                row["anchor_id"],
                row["judgment"],
                row["evidence_notes"],
                row["judgment_confidence"],
                row["evidence_source"],
                row["evidence_timestamp"],
                extra,
            )
        elif row["judgment"] in {"unresolved", "legacy_session_split_needs_review"}:
            add_review(
                unresolved_rows,
                "clip",
                row["anchor_id"],
                row["judgment"],
                row["unresolved_reason"] or row["evidence_notes"],
                row["judgment_confidence"],
                row["evidence_source"],
                row["evidence_timestamp"],
                extra,
            )
        elif row["judgment"] in {
            "organization_or_stable",
            "stable_or_merge_organization",
            "partial_canonical_coexistence",
            "extra_v10_anchor_outside_legacy_formal_1479",
            "speaker_or_round_scope_difference",
        }:
            add_review(
                organization_rows,
                "clip",
                row["anchor_id"],
                row["judgment"],
                row["evidence_notes"],
                row["judgment_confidence"],
                row["evidence_source"],
                row["evidence_timestamp"],
                extra,
            )

    for row in private_crosswalk:
        extra = {
            "related_ids": row["v10_claim_session_ids"],
            "evidence_quote": row["legacy_clip_ids"],
            "notes": row["clip_judgments"],
            "unresolved_reason": row["classification_reason"] if "unresolved" in row["classification"] else "",
        }
        target = (
            confirmed_rows
            if row["classification"].startswith("confirmed_")
            else unresolved_rows
            if "unresolved" in row["classification"]
            else organization_rows
        )
        add_review(
            target,
            "legacy_private_session",
            row["legacy_private_session_id"],
            row["classification"],
            row["classification_reason"],
            row["classification_confidence"],
            row["evidence_source"],
            "",
            extra,
        )

    for row in topic_rows:
        extra = {
            "related_ids": unique_join([row["legacy_session_ids"], row["v10_claim_session_ids"]]),
            "evidence_quote": row["legacy_opening_text"],
            "notes": row["text_change"] + ";" + row["boundary_change"],
            "unresolved_reason": row["classification_reason"] if "unresolved" in row["classification"] else "",
        }
        target = (
            confirmed_rows
            if row["classification"].startswith("confirmed_")
            else unresolved_rows
            if "unresolved" in row["classification"]
            else organization_rows
        )
        add_review(
            target,
            "legacy_topic_session",
            row["legacy_topic_id"],
            row["classification"],
            row["classification_reason"],
            row["classification_confidence"],
            row["evidence_source"],
            f"{row['legacy_start_sec']}-{row['legacy_end_sec']}",
            extra,
        )

    # speaker summary from v11, reclassified conservatively
    speaker_summary_rows = []
    speaker_counts = Counter(r.get("difference_type", "") for r in v11_speaker)
    for row in v11_speaker:
        dtype = row.get("difference_type", "")
        if dtype == "legacy_protagonist_v10_assigns_different_speaker":
            classification = "unresolved_speaker_conflict"
            reason = "legacy protagonist vs v10 named other speaker; requires turn-level review, not auto-corrected"
            conf = "medium"
        elif dtype == "legacy_other_v10_assigns_protagonist":
            classification = "unresolved_speaker_reassignment"
            reason = "legacy other vs v10 protagonist; mixed subtitles and clip overlap can cause either side to be wrong"
            conf = "low"
        else:
            classification = "unresolved_insufficient_speaker_evidence"
            reason = "v10 lacks individual speaker evidence; this is not a confirmed conflict"
            conf = "low"
        speaker_summary_rows.append(
            {
                **{k: row.get(k, "") for k in row},
                "classification": classification,
                "classification_reason": reason,
                "classification_confidence": conf,
                "truth_lie_used": "no",
            }
        )

    # stats
    formal_clips = [r for r in clip_rows if r["in_legacy_formal_1479"] == "yes"]
    stats = {
        "task": "A_session_comparison_v12",
        "created_at": datetime.now(CST).isoformat(timespec="seconds"),
        "truth_lie_used_for_matching_or_judgment": False,
        "source_files_modified": False,
        "v10_anchor_rows": len(clip_rows),
        "v10_unique_clip_ids": len({r["clip_id"] for r in clip_rows}),
        "legacy_formal_clips": len(private_rows),
        "legacy_private_sessions": len(private_by_session),
        "legacy_topic_sessions": len(topic_index_by_id),
        "v10_sessions": len(v10_sessions),
        "v10_mapped_anchors": sum(1 for r in clip_rows if r["v10_claim_session_id"]),
        "v10_unmapped_anchors": sum(1 for r in clip_rows if not r["v10_claim_session_id"]),
        "formal_clips_mapped": sum(1 for r in formal_clips if r["v10_claim_session_id"]),
        "formal_clips_unmapped": sum(1 for r in formal_clips if not r["v10_claim_session_id"]),
        "extra_v10_anchors_outside_formal_1479": sum(1 for r in clip_rows if r["in_legacy_formal_1479"] == "no"),
        "private_structure": dict(Counter(r["structure_change"] for r in private_crosswalk)),
        "private_classification": dict(Counter(r["classification"] for r in private_crosswalk)),
        "v10_structure_vs_private": dict(Counter(r["structure_change"] for r in v10_crosswalk)),
        "topic_structure": dict(Counter(r["structure_change"] for r in topic_rows)),
        "topic_boundary": dict(Counter(r["boundary_change"] for r in topic_rows)),
        "topic_text": dict(Counter(r["text_change"] for r in topic_rows)),
        "topic_classification": dict(Counter(r["classification"] for r in topic_rows)),
        "clip_judgment": dict(Counter(r["judgment"] for r in clip_rows)),
        "clip_judgment_formal": dict(Counter(r["judgment"] for r in formal_clips)),
        "topic_enrichment": {
            "topics_with_v10_questions": sum(1 for r in topic_rows if r["v10_adds_questions"] == "yes"),
            "topics_with_v10_claim_owner_answers": sum(1 for r in topic_rows if r["v10_adds_claim_owner_answers"] == "yes"),
            "topics_with_v10_other_speakers": sum(1 for r in topic_rows if r["v10_adds_other_speaker_turns"] == "yes"),
            "topics_v10_starts_earlier": sum(1 for r in topic_rows if r["v10_starts_earlier_than_legacy"] == "yes"),
        },
        "speaker_difference_types_from_v11": dict(speaker_counts),
        "review_list_counts": {
            "confirmed": len(confirmed_rows),
            "organization": len(organization_rows),
            "unresolved": len(unresolved_rows),
        },
        "notes": [
            "Session merge or longer v10 boundaries are not counted as errors by themselves.",
            "nearest_prior_question is not used as session gold.",
            "Confirmed labels require clip text, time, or turn evidence.",
        ],
    }

    write_csv(OUTPUTS / "DOLOS_clip_session_assignment_comparison_v12.csv", clip_rows)
    write_csv(OUTPUTS / "DOLOS_legacy_private_session_to_v10_crosswalk_v12.csv", private_crosswalk)
    write_csv(OUTPUTS / "DOLOS_v10_to_legacy_private_session_crosswalk_v12.csv", v10_crosswalk)
    write_csv(OUTPUTS / "DOLOS_legacy_topic_session_to_v10_comparison_v12.csv", topic_rows)
    write_csv(OUTPUTS / "DOLOS_session_confirmed_boundary_issues_v12.csv", confirmed_rows)
    write_csv(OUTPUTS / "DOLOS_session_organization_differences_v12.csv", organization_rows)
    write_csv(OUTPUTS / "DOLOS_session_unresolved_v12.csv", unresolved_rows)
    write_csv(OUTPUTS / "DOLOS_session_speaker_review_v12.csv", speaker_summary_rows)
    (OUTPUTS / "DOLOS_session_comparison_stats_v12.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (WORK / "session_comparison_checkpoint_v12.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
