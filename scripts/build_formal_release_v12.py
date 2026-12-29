"""Build the formal usable comparison release and contradiction audit trail.

This layer does not modify v10, ISO, IIU, S-R, or historical Session sources.
Recommended values live only in the formal release tables.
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
FORMAL = OUTPUTS / "formal_release_v12"
WORK = ROOT / "work"
CST = timezone(timedelta(hours=8))
DECIDED_AT = datetime.now(CST).isoformat(timespec="seconds")
REVIEWER = "comparison_adjudicator_v12"


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [{k: (v if v is not None else "") for k, v in row.items()} for row in csv.DictReader(handle)]


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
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
    return " ".join(re.findall(r"[a-z0-9]+", str(value or "").lower().replace("'", "'")))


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


def looks_like_question(text: str) -> bool:
    t = str(text or "").strip()
    if not t:
        return False
    if "?" in t:
        return True
    return bool(
        re.match(
            r"^(who|what|when|where|why|how|did|do|does|is|are|was|were|can|could|would|will)\b",
            t.lower(),
        )
    )


class Audit:
    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.n = 0

    def add(self, **kwargs) -> str:
        self.n += 1
        decision_id = f"DEC_V12_{self.n:04d}"
        row = {
            "decision_id": decision_id,
            "decided_at": DECIDED_AT,
            "reviewer_role": REVIEWER,
            "task": kwargs.get("task", ""),
            "asset": kwargs.get("asset", ""),
            "record_id": kwargs.get("record_id", ""),
            "clip_id": kwargs.get("clip_id", ""),
            "anchor_id": kwargs.get("anchor_id", ""),
            "contradiction_type": kwargs.get("contradiction_type", ""),
            "automatic_classification": kwargs.get("automatic_classification", ""),
            "adjudicated_classification": kwargs.get("adjudicated_classification", ""),
            "recommended_action": kwargs.get("recommended_action", ""),
            "recommended_value": kwargs.get("recommended_value", ""),
            "usability_status": kwargs.get("usability_status", ""),
            "confidence": kwargs.get("confidence", ""),
            "evidence_source": kwargs.get("evidence_source", ""),
            "evidence_timestamp": kwargs.get("evidence_timestamp", ""),
            "evidence_quote": (kwargs.get("evidence_quote") or "")[:500],
            "counterevidence": (kwargs.get("counterevidence") or "")[:400],
            "unresolved_reason": kwargs.get("unresolved_reason", ""),
            "source_files_modified": "no",
            "truth_lie_used": "no",
            "notes": kwargs.get("notes", ""),
        }
        self.rows.append(row)
        return decision_id


def main() -> None:
    FORMAL.mkdir(parents=True, exist_ok=True)
    audit = Audit()

    session_clips = read_csv(OUTPUTS / "DOLOS_clip_session_assignment_comparison_v12.csv")
    session_private = read_csv(OUTPUTS / "DOLOS_legacy_private_session_to_v10_crosswalk_v12.csv")
    session_topics = read_csv(OUTPUTS / "DOLOS_legacy_topic_session_to_v10_comparison_v12.csv")
    v10_sessions = {r["claim_session_id"]: r for r in read_csv(OUTPUTS / "DOLOS_claim_sessions_v10_team_qa_enriched.csv")}
    v10_turns = read_csv(OUTPUTS / "DOLOS_claim_session_turns_v10_team_qa_enriched.csv")
    anno_clips = {r["clip_id"]: r for r in read_csv(OUTPUTS / "DOLOS_ISO_vs_IIU_clip_comparison_v12.csv")}
    anno_units = read_csv(OUTPUTS / "DOLOS_IIU_to_ISO_functional_act_crosswalk_v12.csv")
    anno_questions = read_csv(OUTPUTS / "DOLOS_IIU_question_to_ISO_stimulus_crosswalk_v12.csv")
    iso_clips = read_csv(OUTPUTS / "DOLOS_ISO_clip_annotations_v1.csv")
    iso_by_anchor = {r["anchor_id"]: r for r in iso_clips}

    turns_by_session = defaultdict(list)
    for turn in v10_turns:
        turns_by_session[turn["claim_session_id"]].append(turn)

    # Explicit contradiction adjudications with turn evidence.
    explicit = {}

    explicit["DOLOS_1245"] = {
        "task": "A",
        "contradiction_type": "clip_opening_assigned_to_previous_claim_session",
        "adjudicated_classification": "confirmed_v10_boundary_error",
        "recommended_action": "reassign_clip_to_neighbouring_claim_session_in_formal_layer_only",
        "recommended_value": "CLAIM_SESS_0030",
        "usability_status": "usable_after_formal_reassignment",
        "confidence": "high",
        "evidence_timestamp": "1432.294-1436.214",
        "evidence_quote": "When I was seven, I had to be a bridesmaid at my auntie's wedding...",
        "counterevidence": "Assigned CLAIM_SESS_0029 wiki claim is the previous This is My round; session 0029 ends at 1441.093 after the Quick-Fire introduction.",
        "notes": "v10 turns already contain the bridesmaid opening, but the clip is attached to the previous claim session. CLAIM_SESS_0030 starts at 1441.094 and repeats the same opening.",
        "evidence_source": "v10_turns CLAIM_SESS_0029#142; CLAIM_SESS_0030#1; clip text; wiki claim text",
    }
    explicit["DOLOS_1000"] = {
        "task": "A",
        "contradiction_type": "clip_opening_assigned_to_previous_claim_session",
        "adjudicated_classification": "confirmed_v10_boundary_error",
        "recommended_action": "reassign_clip_to_neighbouring_claim_session_in_formal_layer_only",
        "recommended_value": "CLAIM_SESS_0076",
        "usability_status": "usable_after_formal_reassignment",
        "confidence": "high",
        "evidence_timestamp": "948.77-960.27",
        "evidence_quote": "So, Robert, what's Viva to you? This is Viva. She is my ex-girlfriend. She dumped me when I got her for Christmas a torch.",
        "counterevidence": "Assigned CLAIM_SESS_0075 wiki claim is Ann Widdecombe lion/tiger LP; CLAIM_SESS_0076 wiki claim includes the ex-girlfriend torch story.",
        "notes": "Host prompt and Robert Webb opening occur at 948-960, before CLAIM_SESS_0076 start 965.270. The following This is My round is the Viva claim.",
        "evidence_source": "v10_turns CLAIM_SESS_0075#54-56; CLAIM_SESS_0076 wiki claim; clip text",
    }
    explicit["DOLOS_0118"] = {
        "task": "A",
        "contradiction_type": "claim_round_start_later_than_target_turn",
        "adjudicated_classification": "confirmed_v10_boundary_error",
        "recommended_action": "reassign_clip_to_neighbouring_claim_session_in_formal_layer_only",
        "recommended_value": "CLAIM_SESS_0183",
        "usability_status": "usable_after_formal_reassignment",
        "confidence": "high",
        "evidence_timestamp": "525.72-557.48",
        "evidence_quote": "Omid, your turn to confess all. ... Do I have a bomb strapped under my shirt? ... I am launching my own range of condiments including Omid Djalili Piccalilli.",
        "counterevidence": "Clip time 534-537 falls inside CLAIM_SESS_0182 because that session ends at 552.839; wiki claim of 0182 is Davina chilli tattoo.",
        "notes": "The bomb line is Omid's own turn after the host gives him the floor, and before the wiki claim sentence. Legacy grouping by Omid clips is understandable; v10 claim anchor starts too late.",
        "evidence_source": "v10_turns CLAIM_SESS_0182#50-57; CLAIM_SESS_0183#1; clip text",
    }
    explicit["DOLOS_1335"] = {
        "task": "A",
        "contradiction_type": "clip_spans_two_claim_sessions",
        "adjudicated_classification": "organization_difference_clip_span",
        "recommended_action": "keep_start_session_but_block_single_session_annotation",
        "recommended_value": "CLAIM_SESS_0345",
        "usability_status": "blocked_for_single_session_annotation",
        "confidence": "high",
        "evidence_timestamp": "1460.000-1501.000",
        "evidence_quote": "It's true, David did once send out 30 professional photographs ... Next. It's David O'Doherty. Possession. ... This is one of the pairs of leg warmers for birds that I have made.",
        "counterevidence": "Clip start is inside CLAIM_SESS_0345; clip end crosses into CLAIM_SESS_0346.",
        "notes": "The 41-second clip contains the previous claim verdict and the next possession opening. Session comparison must not treat this as a pure membership error.",
        "evidence_source": "v10_turns CLAIM_SESS_0345#38-51; CLAIM_SESS_0346#1-2; clip text",
    }

    # Timeline mismatch episodes: IIU/clip text describe one story, v10/ISO describe another.
    timeline_prefixes = ("YW_WILTY_EP56_", "LS_WILTY_EP75_")

    formal_session_rows = []
    session_decision_by_anchor = {}

    for row in session_clips:
        anchor_id = row["anchor_id"]
        clip_id = row["clip_id"]
        v10_sid = row["v10_claim_session_id"]
        recommended = v10_sid
        usability = "usable"
        reason = "mapped clip with no confirmed session contradiction"
        decision_ids = []
        adjudicated = row["judgment"]

        if anchor_id in explicit:
            spec = explicit[anchor_id]
            spec_fields = {k: v for k, v in spec.items() if k != "task"}
            decision_ids.append(
                audit.add(
                    task="A",
                    asset="clip",
                    record_id=anchor_id,
                    clip_id=clip_id,
                    anchor_id=anchor_id,
                    automatic_classification=row["judgment"],
                    **spec_fields,
                )
            )
            recommended = spec["recommended_value"] or v10_sid
            usability = spec["usability_status"]
            reason = spec["notes"]
            adjudicated = spec["adjudicated_classification"]
        elif not v10_sid:
            usability = "blocked"
            reason = row.get("v10_unresolved_reason") or "clip_not_mapped_to_v10_claim_session"
            adjudicated = "unresolved_unmapped"
            decision_ids.append(
                audit.add(
                    task="A",
                    asset="clip",
                    record_id=anchor_id,
                    clip_id=clip_id,
                    anchor_id=anchor_id,
                    contradiction_type="unmapped_session",
                    automatic_classification=row["judgment"],
                    adjudicated_classification=adjudicated,
                    recommended_action="keep_unmapped_do_not_invent_session",
                    recommended_value="",
                    usability_status=usability,
                    confidence="high",
                    evidence_source="v10_clip_mapping",
                    evidence_timestamp=f"{row.get('clip_start_sec','')}-{row.get('clip_end_sec','')}",
                    evidence_quote=row.get("clip_text", ""),
                    unresolved_reason=reason,
                    notes="Unmapped clips stay blocked in the formal layer.",
                )
            )
        elif row.get("clip_time_inverted") == "yes":
            usability = "usable_with_caveat"
            reason = "clip_start_sec greater than clip_end_sec; session kept from v10 mapping, time interval not used as boundary evidence"
            adjudicated = "unresolved_inverted_clip_time"
            decision_ids.append(
                audit.add(
                    task="A",
                    asset="clip",
                    record_id=anchor_id,
                    clip_id=clip_id,
                    anchor_id=anchor_id,
                    contradiction_type="inverted_clip_time_metadata",
                    automatic_classification=row["judgment"],
                    adjudicated_classification=adjudicated,
                    recommended_action="retain_v10_session_ignore_inverted_interval",
                    recommended_value=v10_sid,
                    usability_status=usability,
                    confidence="medium",
                    evidence_source="v10_clip_mapping",
                    evidence_timestamp=f"{row.get('clip_start_sec','')}-{row.get('clip_end_sec','')}",
                    evidence_quote=row.get("clip_text", ""),
                    unresolved_reason="inverted clip timestamps",
                    notes="Nearby turns can still support session identity when clip text matches, but interval tests are invalid.",
                )
            )
        elif clip_id.startswith(timeline_prefixes):
            anno = anno_clips.get(clip_id, {})
            iiu_clip = num(anno.get("iiu_vs_clip_text_similarity"), 0.0) or 0.0
            iso_clip = num(anno.get("iso_vs_clip_text_similarity"), 0.0) or 0.0
            turn_sim = num(row.get("clip_text_vs_v10_overlap_turns_similarity"), 0.0) or 0.0
            if (iiu_clip >= 0.55 and iso_clip < 0.45) or (turn_sim < 0.40 and iso_clip < 0.45):
                usability = "blocked"
                reason = "DOLOS/IIU clip text and v10/ISO timed text describe different stories at the recorded timestamps"
                adjudicated = "confirmed_alignment_or_timeline_mismatch"
                decision_ids.append(
                    audit.add(
                        task="A",
                        asset="clip",
                        record_id=anchor_id,
                        clip_id=clip_id,
                        anchor_id=anchor_id,
                        contradiction_type="timeline_or_video_edit_mismatch",
                        automatic_classification=row["judgment"],
                        adjudicated_classification=adjudicated,
                        recommended_action="block_formal_session_and_annotation_use",
                        recommended_value="",
                        usability_status=usability,
                        confidence="high",
                        evidence_source="clip_text;iiu_text;v10_overlapping_turns;iso_response_text",
                        evidence_timestamp=f"{row.get('clip_start_sec','')}-{row.get('clip_end_sec','')}",
                        evidence_quote=f"CLIP: {(row.get('clip_text') or '')[:180]} || V10: {(row.get('overlapping_v10_turn_text') or '')[:180]}",
                        counterevidence=f"wiki_claim={(row.get('v10_wiki_claim_text') or '')[:160]}",
                        notes="Legacy topic text is also largely absent from the mapped v10 session. Didgeridoo/curry/Ascot/German-phrase stories are not present in the v10 episode turns.",
                    )
                )
            else:
                usability = "usable_with_caveat"
                reason = "episode has known timeline risk; this clip did not meet the mismatch threshold"
                adjudicated = "episode_timeline_risk_not_confirmed_on_this_clip"
        elif row["judgment"] == "partial_canonical_coexistence" or row.get("v10_session_kind") == "partial":
            usability = "usable_with_caveat"
            recommended = v10_sessions.get(v10_sid, {}).get("canonical_claim_session_reference") or v10_sid
            reason = "PARTIAL session coexists with canonical session for the same claim on another video edit"
            adjudicated = "organization_difference_partial_canonical"
            decision_ids.append(
                audit.add(
                    task="A",
                    asset="clip",
                    record_id=anchor_id,
                    clip_id=clip_id,
                    anchor_id=anchor_id,
                    contradiction_type="partial_canonical_coexistence",
                    automatic_classification=row["judgment"],
                    adjudicated_classification=adjudicated,
                    recommended_action="record_canonical_reference_keep_partial_id_as_edit_specific",
                    recommended_value=recommended,
                    usability_status=usability,
                    confidence="high",
                    evidence_source="v10_sessions.canonical_claim_session_reference;wiki_claim_text",
                    evidence_timestamp=f"{row.get('clip_start_sec','')}-{row.get('clip_end_sec','')}",
                    evidence_quote=row.get("v10_wiki_claim_text", ""),
                    notes="Not counted as a boundary error.",
                )
            )
        elif row["judgment"] == "legacy_session_split_needs_review":
            usability = "usable_with_caveat"
            reason = "legacy session spans more than one v10 claim session; clip-level assignment follows turn evidence unless separately adjudicated"
            adjudicated = "unresolved_split_clip_level_assignment_retained"
        elif row.get("unresolved_reason") == "asr_or_window_difference_within_same_session":
            usability = "usable_with_caveat"
            reason = "clip Whisper/DOLOS wording differs from overlapping turns, but clip text is recovered in the same session"
            adjudicated = "asr_or_window_difference_within_same_session"
        elif row.get("unresolved_reason") == "clip_text_missing":
            usability = "usable_with_caveat" if row["in_legacy_formal_1479"] == "no" else "blocked"
            reason = "clip text missing; session mapping retained only as a locator"
            adjudicated = "unresolved_missing_clip_text"
        elif row["in_legacy_formal_1479"] == "no":
            usability = "usable_with_caveat"
            reason = "anchor is outside the historical formal 1479 set"
            adjudicated = "extra_v10_anchor"
        elif row["judgment"] == "speaker_or_round_scope_difference":
            usability = "usable_with_caveat"
            reason = "clip participant does not overlap claim owner; common in This is My or reaction clips"
            adjudicated = "organization_or_round_scope_difference"

        session_decision_by_anchor[anchor_id] = decision_ids
        formal_session_rows.append(
            {
                "anchor_id": anchor_id,
                "clip_id": clip_id,
                "in_legacy_formal_1479": row["in_legacy_formal_1479"],
                "legacy_private_session_id": row["legacy_private_session_id"],
                "legacy_topic_ids": row["legacy_topic_ids"],
                "legacy_iiu_session_id": row["legacy_iiu_session_id"],
                "v10_claim_session_id": v10_sid,
                "recommended_claim_session_id": recommended,
                "session_changed_in_formal_layer": "yes" if recommended != v10_sid else "no",
                "automatic_judgment": row["judgment"],
                "adjudicated_classification": adjudicated,
                "usability_status": usability,
                "usability_reason": reason,
                "audit_decision_ids": ";".join(decision_ids),
                "clip_start_sec": row["clip_start_sec"],
                "clip_end_sec": row["clip_end_sec"],
                "clip_text": row["clip_text"],
                "v10_wiki_claim_text": row["v10_wiki_claim_text"],
                "source_v10_unmodified": "yes",
                "truth_lie_used": "no",
            }
        )

    formal_session_by_anchor = {r["anchor_id"]: r for r in formal_session_rows}
    formal_session_by_clip = {}
    for r in formal_session_rows:
        formal_session_by_clip.setdefault(r["clip_id"], r)

    # Session-level audit for remaining confirmed topic/private items not already covered.
    for row in session_private:
        if row["classification"].startswith("confirmed_") or row["classification"] in {"unresolved", "unresolved_split"}:
            audit.add(
                task="A",
                asset="legacy_private_session",
                record_id=row["legacy_private_session_id"],
                clip_id=row["legacy_clip_ids"],
                contradiction_type=row["structure_change"],
                automatic_classification=row["classification"],
                adjudicated_classification=row["classification"],
                recommended_action="see_clip_level_formal_session_table",
                recommended_value=row["v10_claim_session_ids"],
                usability_status="see_clip_rows",
                confidence=row["classification_confidence"],
                evidence_source=row["evidence_source"],
                evidence_quote=row["legacy_clip_ids"],
                notes=row["classification_reason"],
                unresolved_reason=row["classification_reason"] if "unresolved" in row["classification"] else "",
            )
    for row in session_topics:
        if row["classification"].startswith("confirmed_") or "unresolved" in row["classification"]:
            audit.add(
                task="A",
                asset="legacy_topic_session",
                record_id=row["legacy_topic_id"],
                clip_id=row["legacy_clip_ids"],
                contradiction_type=row["structure_change"] + ";" + row["text_change"],
                automatic_classification=row["classification"],
                adjudicated_classification=row["classification"],
                recommended_action="see_clip_level_formal_session_table",
                recommended_value=row["v10_claim_session_ids"],
                usability_status="see_clip_rows",
                confidence=row["classification_confidence"],
                evidence_source=row["evidence_source"],
                evidence_timestamp=f"{row['legacy_start_sec']}-{row['legacy_end_sec']}",
                evidence_quote=row["legacy_opening_text"],
                notes=row["classification_reason"],
                unresolved_reason=row["classification_reason"] if "unresolved" in row["classification"] else "",
            )

    # ---------- Task B formal annotation usability ----------
    units_by_clip = defaultdict(list)
    for unit in anno_units:
        units_by_clip[unit["clip_id"]].append(unit)
    questions_by_clip = defaultdict(list)
    for q in anno_questions:
        questions_by_clip[q["clip_id"]].append(q)

    formal_anno_rows = []
    for iso in iso_clips:
        anchor_id = iso["anchor_id"]
        clip_id = iso["clip_id"]
        sess = formal_session_by_anchor.get(anchor_id, {})
        anno = anno_clips.get(clip_id, {})
        conf = iso.get("annotation_confidence", "")
        usability = "usable_as_automatic_baseline"
        reason = "no confirmed annotation contradiction; ISO remains automatic baseline, not gold"
        adjudicated = "automatic_baseline"
        recommended_response = iso.get("response_text", "")
        recommended_stimulus = iso.get("stimulus_text", "")
        decision_ids = []

        session_status = sess.get("usability_status", "")
        if session_status == "blocked":
            usability = "blocked"
            reason = "session or timeline contradiction blocks annotation use: " + sess.get("usability_reason", "")
            adjudicated = "blocked_by_session_or_timeline"
            recommended_response = ""
            recommended_stimulus = ""
            decision_ids.append(
                audit.add(
                    task="B",
                    asset="clip_annotation",
                    record_id=anchor_id,
                    clip_id=clip_id,
                    anchor_id=anchor_id,
                    contradiction_type="session_or_timeline_blocks_annotation",
                    automatic_classification=anno.get("clip_classification", ""),
                    adjudicated_classification=adjudicated,
                    recommended_action="do_not_use_iso_or_legacy_as_gold_until_timeline_resolved",
                    recommended_value="",
                    usability_status=usability,
                    confidence="high",
                    evidence_source="formal_session_table;iso_clip_annotations;iiu",
                    evidence_timestamp=f"{iso.get('clip_start_sec','')}-{iso.get('clip_end_sec','')}",
                    evidence_quote=f"ISO: {(iso.get('response_text') or '')[:160]} || CLIP: {(anno.get('dolos_clip_text') or sess.get('clip_text') or '')[:160]}",
                    notes="Session comparison is not counted as a dialogue-act error; the block is about unusable context.",
                )
            )
        elif session_status == "blocked_for_single_session_annotation":
            usability = "blocked"
            reason = "clip spans two claim sessions; a single stimulus-response annotation is not formally usable"
            adjudicated = "blocked_clip_span"
            decision_ids.append(
                audit.add(
                    task="B",
                    asset="clip_annotation",
                    record_id=anchor_id,
                    clip_id=clip_id,
                    anchor_id=anchor_id,
                    contradiction_type="clip_spans_two_sessions",
                    automatic_classification=anno.get("clip_classification", ""),
                    adjudicated_classification=adjudicated,
                    recommended_action="split_or_exclude_from_single_sr_evaluation",
                    recommended_value="",
                    usability_status=usability,
                    confidence="high",
                    evidence_source="formal_session_table;clip_text",
                    evidence_quote=sess.get("clip_text", ""),
                    notes="Do not score ISO vs IIU dialogue acts on this spanning clip.",
                )
            )
        elif not iso.get("response_text") and anno.get("legacy_iiu_text"):
            usability = "blocked"
            reason = "ISO response missing while historical IIU has target text"
            adjudicated = "confirmed_new_annotation_gap"
            recommended_response = ""
            decision_ids.append(
                audit.add(
                    task="B",
                    asset="clip_annotation",
                    record_id=anchor_id,
                    clip_id=clip_id,
                    anchor_id=anchor_id,
                    contradiction_type="iso_response_missing",
                    automatic_classification=anno.get("response_text_status", ""),
                    adjudicated_classification=adjudicated,
                    recommended_action="do_not_fill_from_legacy_iiu_automatically",
                    recommended_value="",
                    usability_status=usability,
                    confidence="medium",
                    evidence_source="iso_clip_annotations;iiu_units;v10_clip_text",
                    evidence_quote=anno.get("legacy_iiu_text", ""),
                    counterevidence="DOLOS clip_text is also empty; IIU text cannot be auto-copied into ISO.",
                    notes="Confirmed gap in the automatic baseline. Legacy text is evidence of missing recovery, not an automatic replacement.",
                )
            )
        else:
            # Mixed-speaker ISO response units that were labeled as questions.
            mixed_conflict = False
            for unit in units_by_clip.get(clip_id, []):
                if unit.get("mapping_status") != "conflicting":
                    continue
                iso_text = unit.get("iso_text", "")
                iso_funcs = unit.get("iso_task_functions", "")
                if "Question" in iso_funcs and looks_like_question(iso_text) and unit.get("legacy_text"):
                    mixed_conflict = True
                    decision_ids.append(
                        audit.add(
                            task="B",
                            asset="iiu_unit",
                            record_id=unit.get("legacy_iiu_id", ""),
                            clip_id=clip_id,
                            anchor_id=anchor_id,
                            contradiction_type="iso_response_unit_contains_question_and_answer",
                            automatic_classification="conflicting",
                            adjudicated_classification="confirmed_new_segmentation_error",
                            recommended_action="split_question_and_response_in_review_layer",
                            recommended_value=unit.get("legacy_text", ""),
                            usability_status="usable_with_caveat",
                            confidence="medium",
                            evidence_source="iso_functional_segments;iiu_units",
                            evidence_quote=f"IIU: {unit.get('legacy_text','')[:160]} || ISO: {iso_text[:160]}",
                            notes="ISO mixed a prior question into the response unit and assigned a question function to target content.",
                        )
                    )
                elif unit.get("legacy_operation") == "DENY" and "Inform" in iso_funcs:
                    decision_ids.append(
                        audit.add(
                            task="B",
                            asset="iiu_unit",
                            record_id=unit.get("legacy_iiu_id", ""),
                            clip_id=clip_id,
                            anchor_id=anchor_id,
                            contradiction_type="deny_vs_inform",
                            automatic_classification="conflicting",
                            adjudicated_classification="unresolved_label_conflict",
                            recommended_action="manual_review_polarity_and_antecedent",
                            recommended_value="",
                            usability_status="usable_with_caveat",
                            confidence="low",
                            evidence_source="iiu_units;iso_dialogue_acts",
                            evidence_quote=f"IIU: {unit.get('legacy_text','')[:160]} || ISO: {unit.get('iso_text','')[:160]}",
                            unresolved_reason="denial wording vs Inform; ISO may have dropped the leading No",
                            notes="Not auto-declared as old or new gold.",
                        )
                    )
                elif unit.get("legacy_relation_to_question") == "RESPONDS_TO" and "Inform" in iso_funcs:
                    decision_ids.append(
                        audit.add(
                            task="B",
                            asset="iiu_unit",
                            record_id=unit.get("legacy_iiu_id", ""),
                            clip_id=clip_id,
                            anchor_id=anchor_id,
                            contradiction_type="legacy_response_link_vs_iso_inform_no_stimulus",
                            automatic_classification="conflicting",
                            adjudicated_classification="unresolved_dependence_conflict",
                            recommended_action="review_whether_prior_question_constrains_response",
                            recommended_value="",
                            usability_status="usable_with_caveat",
                            confidence="low",
                            evidence_source="iiu_units;iso_clip_annotations",
                            evidence_quote=unit.get("legacy_text", ""),
                            unresolved_reason="nearest or absent stimulus is not gold",
                            notes="Do not treat ISO no_applicable_external_stimulus as automatically correct.",
                        )
                    )

            # Stimulus contradictions: keep unresolved unless ISO stimulus is clearly not a question.
            for q in questions_by_clip.get(clip_id, []):
                if q.get("question_comparison_status") != "divergent_from_iso_stimulus":
                    continue
                iso_stim = q.get("iso_stimulus_text", "")
                if iso_stim and not looks_like_question(iso_stim) and looks_like_question(q.get("legacy_question_text", "")):
                    decision_ids.append(
                        audit.add(
                            task="B",
                            asset="question",
                            record_id=q.get("legacy_question_id", ""),
                            clip_id=clip_id,
                            anchor_id=anchor_id,
                            contradiction_type="iso_stimulus_not_question_like",
                            automatic_classification=q.get("question_comparison_status", ""),
                            adjudicated_classification="confirmed_new_stimulus_error",
                            recommended_action="do_not_use_iso_stimulus_as_formal_antecedent",
                            recommended_value=q.get("legacy_question_text", ""),
                            usability_status="usable_with_caveat",
                            confidence="medium",
                            evidence_source="iiu_questions;iso_stimulus",
                            evidence_quote=f"OLDQ: {q.get('legacy_question_text','')[:140]} || ISO: {iso_stim[:140]}",
                            notes="Legacy question is not gold either; recommendation is only to withhold the non-question ISO stimulus.",
                        )
                    )
                    recommended_stimulus = ""
                    usability = "usable_with_caveat"
                    reason = "ISO stimulus is not question-like while a historical question exists; stimulus withheld in formal layer"
                    adjudicated = "confirmed_new_stimulus_error"
                else:
                    decision_ids.append(
                        audit.add(
                            task="B",
                            asset="question",
                            record_id=q.get("legacy_question_id", ""),
                            clip_id=clip_id,
                            anchor_id=anchor_id,
                            contradiction_type="legacy_question_vs_iso_stimulus_text",
                            automatic_classification=q.get("question_comparison_status", ""),
                            adjudicated_classification="unresolved_stimulus_disagreement",
                            recommended_action="manual_review_full_timed_turns",
                            recommended_value="",
                            usability_status="usable_with_caveat",
                            confidence="low",
                            evidence_source="iiu_questions;iso_stimulus;v10_nearest_question_not_gold",
                            evidence_quote=f"OLDQ: {q.get('legacy_question_text','')[:140]} || ISO: {iso_stim[:140]}",
                            unresolved_reason="two question candidates differ; nearest question is not gold",
                            notes="Neither side is accepted as the true stimulus.",
                        )
                    )
                    if usability == "usable_as_automatic_baseline":
                        usability = "usable_with_caveat"
                        reason = "stimulus disagreement remains unresolved"
                        adjudicated = "unresolved_stimulus_disagreement"

            if mixed_conflict and usability == "usable_as_automatic_baseline":
                usability = "usable_with_caveat"
                reason = "ISO mixed question and response in at least one unit"
                adjudicated = "confirmed_new_segmentation_error"

            if session_status == "usable_after_formal_reassignment" and usability != "blocked":
                usability = "usable_with_caveat"
                reason = "session reassigned in formal layer; annotation must be rechecked against recommended session"
                adjudicated = "session_reassigned_annotation_needs_recheck"
            elif session_status == "usable_with_caveat" and usability == "usable_as_automatic_baseline":
                usability = "usable_with_caveat"
                reason = "session usable only with caveat: " + sess.get("usability_reason", "")
            elif conf == "low" and usability == "usable_as_automatic_baseline":
                usability = "usable_with_caveat"
                reason = "ISO low confidence automatic baseline"
            elif conf == "medium" and usability == "usable_as_automatic_baseline":
                usability = "usable_with_caveat"
                reason = "ISO medium confidence automatic baseline; review queue applies"

            if clip_id not in anno_clips:
                usability = "usable_with_caveat"
                reason = "no historical IIU/S-R formal record; ISO can be inspected but not compared"
                adjudicated = "no_legacy_annotation_pair"

        formal_anno_rows.append(
            {
                "anchor_id": anchor_id,
                "clip_id": clip_id,
                "iso_annotation_confidence": conf,
                "iso_stimulus_status": iso.get("stimulus_status", ""),
                "iso_response_text": iso.get("response_text", ""),
                "iso_stimulus_text": iso.get("stimulus_text", ""),
                "formal_response_text": recommended_response,
                "formal_stimulus_text": recommended_stimulus,
                "legacy_iiu_text": anno.get("legacy_iiu_text", ""),
                "legacy_related_question_texts": anno.get("legacy_related_question_texts", ""),
                "response_text_status": anno.get("response_text_status", ""),
                "stimulus_comparison": anno.get("stimulus_comparison", ""),
                "dependence_comparison": anno.get("dependence_comparison", ""),
                "session_usability_status": session_status,
                "recommended_claim_session_id": sess.get("recommended_claim_session_id", iso.get("claim_session_id", "")),
                "adjudicated_classification": adjudicated,
                "usability_status": usability,
                "usability_reason": reason,
                "audit_decision_ids": ";".join(decision_ids),
                "iso_is_gold": "no",
                "legacy_is_gold": "no",
                "source_files_modified": "no",
                "truth_lie_used": "no",
            }
        )

    # Formal usable subsets
    usable_session = [
        r
        for r in formal_session_rows
        if r["usability_status"] in {"usable", "usable_with_caveat", "usable_after_formal_reassignment"}
    ]
    blocked_session = [r for r in formal_session_rows if r["usability_status"].startswith("blocked")]
    usable_anno = [
        r
        for r in formal_anno_rows
        if r["usability_status"] in {"usable_as_automatic_baseline", "usable_with_caveat"}
    ]
    blocked_anno = [r for r in formal_anno_rows if r["usability_status"] == "blocked"]

    stats = {
        "release": "DOLOS_formal_release_v12",
        "created_at": DECIDED_AT,
        "source_files_modified": False,
        "truth_lie_used": False,
        "iso_treated_as_gold": False,
        "legacy_treated_as_gold": False,
        "session_change_counted_as_dialogue_act_error": False,
        "audit_decisions": len(audit.rows),
        "session_rows": len(formal_session_rows),
        "session_usability": dict(Counter(r["usability_status"] for r in formal_session_rows)),
        "session_reassigned_in_formal_layer": sum(1 for r in formal_session_rows if r["session_changed_in_formal_layer"] == "yes"),
        "annotation_rows": len(formal_anno_rows),
        "annotation_usability": dict(Counter(r["usability_status"] for r in formal_anno_rows)),
        "annotation_by_iso_confidence": {
            level: dict(Counter(r["usability_status"] for r in formal_anno_rows if r["iso_annotation_confidence"] == level))
            for level in ["high", "medium", "low"]
        },
        "audit_classification": dict(Counter(r["adjudicated_classification"] for r in audit.rows)),
        "formal_usable_session_rows": len(usable_session),
        "formal_blocked_session_rows": len(blocked_session),
        "formal_usable_annotation_rows": len(usable_anno),
        "formal_blocked_annotation_rows": len(blocked_anno),
    }

    write_csv(FORMAL / "DOLOS_formal_clip_session_assignment_v12.csv", formal_session_rows)
    write_csv(FORMAL / "DOLOS_formal_usable_clip_sessions_v12.csv", usable_session)
    write_csv(FORMAL / "DOLOS_formal_blocked_clip_sessions_v12.csv", blocked_session)
    write_csv(FORMAL / "DOLOS_formal_clip_annotation_usability_v12.csv", formal_anno_rows)
    write_csv(FORMAL / "DOLOS_formal_usable_clip_annotations_v12.csv", usable_anno)
    write_csv(FORMAL / "DOLOS_formal_blocked_clip_annotations_v12.csv", blocked_anno)
    write_csv(FORMAL / "DOLOS_contradiction_audit_log_v12.csv", audit.rows)
    (FORMAL / "DOLOS_formal_release_stats_v12.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (WORK / "formal_release_checkpoint_v12.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
