"""Task B: compare historical IIU/S-R with ISO/DIT++ automatic annotations.

Runs after Session context is available. Session grouping changes are not
counted as dialogue-act errors. Truth/lie labels are not used.
Nearest-prior question is not treated as gold stimulus.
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

IIU_ROOT = Path(r"C:\Users\HRH\Desktop\实验\研究项目\IIU\dolos_iiu_release_v1")
SR_ROOT = Path(
    r"C:\Users\HRH\Desktop\实验\研究项目\dolos_win\cdom_iiu_pavf_v1\external_text_knowledge_transfer_v1\v5\results\event_teacher_sidecar_v1"
)
DOLOS_WIN = Path(r"C:\Users\HRH\Desktop\dolos_win")
LEGACY_QA = Path(r"C:\Users\HRH\Desktop\实验\研究项目\clip_context_and_session_qa")

CST = timezone(timedelta(hours=8))

QUESTION_FUNCS = {
    "Question",
    "SetQuestion",
    "PropositionalQuestion",
    "CheckQuestion",
    "ChoiceQuestion",
}
RESPONSE_FUNCS = {
    "Inform",
    "Answer",
    "Confirm",
    "Disconfirm",
    "Agreement",
    "Disagreement",
    "Correction",
}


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
    return " ".join(re.findall(r"[a-z0-9]+", str(value or "").lower().replace("'", "'")))


def tokens(value: str) -> list[str]:
    return norm_text(value).split()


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


def unique_join(values) -> str:
    result = []
    for value in values:
        for part in str(value or "").split(";"):
            part = part.strip()
            if part and part not in result and part.lower() != "nan":
                result.append(part)
    return ";".join(result)


def looks_like_question(text: str) -> bool:
    t = str(text or "").strip()
    if not t:
        return False
    if "?" in t:
        return True
    return bool(re.match(r"^(who|what|when|where|why|how|did|do|does|is|are|was|were|can|could|would|will)\b", t.lower()))


def names_overlap(left: str, right: str) -> bool:
    def parts(value: str) -> set[str]:
        items = []
        for chunk in re.split(r"[;/,]| and ", str(value or "")):
            token = norm_text(chunk)
            if token:
                items.append(token)
                items.extend(tok for tok in token.split() if len(tok) >= 3)
        return set(items)

    a, b = parts(left), parts(right)
    return bool(a and b and (a & b))


def greedy_align(old_units: list[dict], new_units: list[dict], old_key="text", new_key="text"):
    unused = set(range(len(new_units)))
    pairs = []
    for i, old in enumerate(old_units):
        best = None
        for j in unused:
            score = similarity(old.get(old_key, ""), new_units[j].get(new_key, ""))
            if best is None or score > best[0]:
                best = (score, j)
        if best and best[0] >= 0.35:
            unused.remove(best[1])
            pairs.append((i, best[1], best[0]))
        else:
            pairs.append((i, None, best[0] if best else 0.0))
    unmatched_new = sorted(unused)
    return pairs, unmatched_new


def map_iiu_to_iso(unit: dict, iso_funcs: list[str], iso_certainty: list[str], stimulus_status: str) -> dict:
    """Definition-level mapping. Not string equality."""
    l1 = unit.get("L1") or ""
    op = unit.get("operation") or ""
    task = unit.get("task") or ""
    l2 = unit.get("L2_center") or ""
    rel = unit.get("relation_to_question") or ""
    iso_primary = iso_funcs[0] if iso_funcs else ""
    iso_set = set(iso_funcs)
    certainty_marked = any(c in {"certain", "uncertain"} for c in iso_certainty)

    # Qualifier / non-function labels
    if l1 == "HEDGE" or op == "QUALIFY":
        if "uncertain" in iso_certainty:
            status = "compatible_but_different_granularity"
            reason = "IIU HEDGE/QUALIFY is a stance/qualifier label; ISO stores this as certainty=uncertain rather than a Task function"
        elif iso_primary:
            status = "not_comparable"
            reason = "IIU HEDGE/QUALIFY is not an ISO communicative function; ISO Task function remains a separate layer"
        else:
            status = "unresolved"
            reason = "no ISO function available for qualifier comparison"
        return {
            "mapping_status": status,
            "mapping_reason": reason,
            "iiu_label_family": "qualifier_or_stance",
            "expected_iso_family": "certainty_qualifier",
        }

    if op == "DENY" or l1 == "REJECT":
        if iso_set & {"Disconfirm", "Disagreement"}:
            status = "equivalent"
            reason = "IIU REJECT/DENY and ISO Disconfirm/Disagreement both mark negative response"
        elif iso_primary == "Answer":
            status = "compatible_but_different_granularity"
            reason = "ISO Answer is the response family; IIU DENY is a polarity subtype that ISO may encode as Disconfirm when the question is propositional"
        elif iso_primary == "Inform":
            status = "conflicting"
            reason = "IIU marks denial while ISO marks Inform"
        elif not iso_primary:
            status = "unresolved"
            reason = "ISO function missing"
        else:
            status = "compatible_but_different_granularity"
            reason = "negative IIU label vs other ISO response function"
        return {
            "mapping_status": status,
            "mapping_reason": reason,
            "iiu_label_family": "negative_response",
            "expected_iso_family": "Disconfirm_or_Disagreement_or_Answer",
        }

    if op == "CONFIRM":
        if iso_set & {"Confirm", "Agreement"}:
            status = "equivalent"
            reason = "IIU CONFIRM and ISO Confirm/Agreement both mark positive uptake"
        elif iso_primary == "Answer":
            status = "compatible_but_different_granularity"
            reason = "ISO Answer may cover yes-response without Confirm subtype"
        elif iso_primary == "Inform" and rel != "RESPONDS_TO":
            status = "compatible_but_different_granularity"
            reason = "IIU CONFIRM without question link vs ISO Inform; granularity differs"
        elif iso_primary == "Disconfirm":
            status = "conflicting"
            reason = "IIU CONFIRM vs ISO Disconfirm"
        elif not iso_primary:
            status = "unresolved"
            reason = "ISO function missing"
        else:
            status = "compatible_but_different_granularity"
            reason = "CONFIRM vs other ISO response"
        return {
            "mapping_status": status,
            "mapping_reason": reason,
            "iiu_label_family": "positive_response",
            "expected_iso_family": "Confirm_or_Agreement_or_Answer",
        }

    if op == "REVISE":
        if iso_set & {"Correction"}:
            status = "equivalent"
            reason = "IIU REVISE and ISO Correction both replace prior content"
        elif iso_primary:
            status = "compatible_but_different_granularity"
            reason = "IIU REVISE may appear as Answer/Inform or SelfCorrection in ISO"
        else:
            status = "unresolved"
            reason = "ISO function missing"
        return {
            "mapping_status": status,
            "mapping_reason": reason,
            "iiu_label_family": "revision",
            "expected_iso_family": "Correction_or_SelfCorrection",
        }

    # ASSERT / ELABORATE / EXPLAIN and L1 AFFIRM / EXPAND
    if op in {"ASSERT", "ELABORATE", "EXPLAIN"} or l1 in {"AFFIRM", "EXPAND"}:
        if not iso_primary:
            status = "unresolved"
            reason = "ISO function missing"
        elif iso_primary in QUESTION_FUNCS:
            status = "conflicting"
            reason = "IIU target statement mapped to ISO question function"
        elif rel == "RESPONDS_TO" and iso_primary == "Inform" and stimulus_status == "no_applicable_external_stimulus":
            status = "conflicting"
            reason = "IIU marks response to a question, ISO marks Inform with no external stimulus"
        elif rel == "RESPONDS_TO" and iso_primary in {"Answer", "Confirm", "Disconfirm", "Correction"}:
            status = "compatible_but_different_granularity"
            reason = "IIU ASSERT/ELABORATE/EXPLAIN describe information operations; ISO Answer/Confirm describe dialogue dependence"
        elif rel != "RESPONDS_TO" and iso_primary == "Inform":
            status = "equivalent" if l2 in {"OPEN", "FOLLOW", ""} or op in {"ASSERT", "ELABORATE", "EXPLAIN"} else "compatible_but_different_granularity"
            reason = "both sides treat the unit as information provision without a required question link"
        elif iso_primary in {"Answer", "Confirm", "Disconfirm"} and rel != "RESPONDS_TO":
            status = "compatible_but_different_granularity"
            reason = "ISO response function is more specific than IIU operation; dependence layer must be checked separately"
        elif iso_primary in RESPONSE_FUNCS:
            status = "compatible_but_different_granularity"
            reason = "IIU operation/L1 and ISO Task function occupy different taxonomies but both describe target information acts"
        else:
            status = "not_comparable"
            reason = "ISO function outside the comparable Task response set"
        # Task labels are never ISO functions
        if task:
            reason += f"; IIU Task={task} is a session-slot label and is not_comparable to ISO communicative function"
        return {
            "mapping_status": status,
            "mapping_reason": reason,
            "iiu_label_family": "information_operation",
            "expected_iso_family": "Inform_or_Answer_family",
        }

    return {
        "mapping_status": "not_comparable",
        "mapping_reason": "IIU label combination has no defined ISO communicative-function equivalent",
        "iiu_label_family": "other",
        "expected_iso_family": "",
    }


def main() -> None:
    iso_clips = read_csv(OUTPUTS / "DOLOS_ISO_clip_annotations_v1.csv")
    iso_units = read_csv(OUTPUTS / "DOLOS_ISO_functional_segments_v1.csv")
    iso_acts = read_csv(OUTPUTS / "DOLOS_ISO_dialogue_acts_v1.csv")
    iso_links = read_csv(OUTPUTS / "DOLOS_ISO_dependence_links_v1.csv")
    v10_clips = read_csv(OUTPUTS / "DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv")
    session_cmp = read_csv(OUTPUTS / "DOLOS_clip_session_assignment_comparison_v12.csv")
    iiu_units = read_jsonl(IIU_ROOT / "iiu_units.jsonl")
    iiu_questions = read_jsonl(IIU_ROOT / "questions.jsonl")
    iiu_clips = read_jsonl(IIU_ROOT / "clips.jsonl")
    sidecar = read_jsonl(SR_ROOT / "clip_event_sidecar.jsonl")
    teacher = read_jsonl(SR_ROOT / "teacher_visible_only.jsonl")
    private_rows = read_csv(LEGACY_QA / "private_task_mapping.csv")
    asr_bridge_rows = read_csv(DOLOS_WIN / "dolos_episode_asr_comparison_v1.csv")

    iso_by_anchor = {r["anchor_id"]: r for r in iso_clips}
    iso_by_clip = defaultdict(list)
    for r in iso_clips:
        iso_by_clip[r["clip_id"]].append(r)
    v10_by_anchor = {r["anchor_id"]: r for r in v10_clips}
    v10_by_clip = defaultdict(list)
    for r in v10_clips:
        v10_by_clip[r["clip_id"]].append(r)
    session_by_anchor = {r["anchor_id"]: r for r in session_cmp}
    session_by_clip = {}
    for r in session_cmp:
        session_by_clip.setdefault(r["clip_id"], r)

    units_by_anchor = defaultdict(list)
    for u in iso_units:
        units_by_anchor[u["anchor_id"]].append(u)
    acts_by_unit = defaultdict(list)
    acts_by_anchor = defaultdict(list)
    for a in iso_acts:
        acts_by_unit[a["unit_id"]].append(a)
        acts_by_anchor[a["anchor_id"]].append(a)
    links_by_anchor = defaultdict(list)
    for link in iso_links:
        links_by_anchor[link["anchor_id"]].append(link)

    iiu_by_clip = defaultdict(list)
    for u in iiu_units:
        iiu_by_clip[u["clip_id"]].append(u)
    q_by_id = {q["question_id"]: q for q in iiu_questions}
    q_by_clip = defaultdict(list)
    for q in iiu_questions:
        q_by_clip[q["clip_id"]].append(q)
    iiu_clip_by_id = {c["clip_id"]: c for c in iiu_clips}
    formal_ids = {r["clip_id"] for r in private_rows}

    # Hash bridge, same conservative rules as v11, without using truth labels.
    bridge_by_hash = {r["id"]: r for r in asr_bridge_rows}
    clips_by_video = defaultdict(list)
    for r in v10_clips:
        clips_by_video[r.get("youtube_id", "")].append(r)

    sr_response_by_hash = {}
    for row in sidecar:
        texts = []
        for event in row.get("events") or []:
            if event.get("clip_response"):
                texts.append(event["clip_response"])
        sr_response_by_hash[row["clip_id"]] = " ".join(texts)

    def original_clip_for_hash(hash_id: str) -> tuple[str, str]:
        bridge = bridge_by_hash.get(hash_id)
        if bridge:
            video, start, end = bridge.get("video", ""), num(bridge.get("clip_start")), num(bridge.get("clip_end"))
            candidates = []
            if start is not None and end is not None and start < end:
                for clip in clips_by_video.get(video, []):
                    cs, ce = num(clip.get("clip_start_sec")), num(clip.get("clip_end_sec"))
                    if None in {cs, ce}:
                        continue
                    distance = abs(cs - start) + abs(ce - end)
                    overlap = max(0.0, min(end, ce) - max(start, cs))
                    candidates.append((distance, -overlap, clip["clip_id"], clip["anchor_id"]))
                if candidates:
                    distance, _, cid, aid = min(candidates)
                    if distance <= 1.0:
                        return cid, "time_bridge"
            query = bridge.get("corrected_asr", "")
            text_candidates = sorted(
                (similarity(query, clip.get("clip_text", "")), clip["clip_id"], clip["anchor_id"])
                for clip in clips_by_video.get(video, [])
            )
            if text_candidates:
                best_score, best_id, best_anchor = text_candidates[-1]
                second = text_candidates[-2][0] if len(text_candidates) > 1 else 0.0
                if best_score >= 0.45 and best_score - second >= 0.08:
                    return best_id, "text_bridge_within_video"
        query = sr_response_by_hash.get(hash_id, "")
        global_candidates = sorted(
            (similarity(query, clip.get("clip_text", "")), clip["clip_id"]) for clip in v10_clips
        )
        if global_candidates:
            best_score, best_id = global_candidates[-1]
            second = global_candidates[-2][0] if len(global_candidates) > 1 else 0.0
            if best_score >= 0.78 and best_score - second >= 0.12:
                return best_id, "global_response_text_bridge"
        return "", "unbridged"

    # Label definition map
    label_map_rows = [
        {
            "legacy_field": "L1",
            "legacy_value": "AFFIRM",
            "legacy_definition": "target establishes or affirms content",
            "iso_counterpart": "Inform or Answer/Confirm depending on question dependence",
            "default_mapping_status": "compatible_but_different_granularity",
        },
        {
            "legacy_field": "L1",
            "legacy_value": "EXPAND",
            "legacy_definition": "target elaborates previously opened content",
            "iso_counterpart": "Inform or Answer; ISO has no EXPAND function",
            "default_mapping_status": "compatible_but_different_granularity",
        },
        {
            "legacy_field": "L1",
            "legacy_value": "HEDGE",
            "legacy_definition": "target qualifies certainty or commitment",
            "iso_counterpart": "certainty=uncertain qualifier, not a Task function",
            "default_mapping_status": "not_comparable",
        },
        {
            "legacy_field": "L1",
            "legacy_value": "REJECT",
            "legacy_definition": "target rejects prior content",
            "iso_counterpart": "Disconfirm or Disagreement",
            "default_mapping_status": "equivalent",
        },
        {
            "legacy_field": "operation",
            "legacy_value": "ASSERT",
            "legacy_definition": "assert a proposition",
            "iso_counterpart": "Inform or Answer",
            "default_mapping_status": "compatible_but_different_granularity",
        },
        {
            "legacy_field": "operation",
            "legacy_value": "ELABORATE",
            "legacy_definition": "add detail",
            "iso_counterpart": "Inform or Answer",
            "default_mapping_status": "compatible_but_different_granularity",
        },
        {
            "legacy_field": "operation",
            "legacy_value": "EXPLAIN",
            "legacy_definition": "give cause or explanation",
            "iso_counterpart": "Inform or Answer",
            "default_mapping_status": "compatible_but_different_granularity",
        },
        {
            "legacy_field": "operation",
            "legacy_value": "QUALIFY",
            "legacy_definition": "qualify a proposition",
            "iso_counterpart": "certainty/conditionality qualifier",
            "default_mapping_status": "not_comparable",
        },
        {
            "legacy_field": "operation",
            "legacy_value": "CONFIRM",
            "legacy_definition": "confirm prior proposition",
            "iso_counterpart": "Confirm",
            "default_mapping_status": "equivalent",
        },
        {
            "legacy_field": "operation",
            "legacy_value": "DENY",
            "legacy_definition": "deny prior proposition",
            "iso_counterpart": "Disconfirm",
            "default_mapping_status": "equivalent",
        },
        {
            "legacy_field": "operation",
            "legacy_value": "REVISE",
            "legacy_definition": "replace earlier content",
            "iso_counterpart": "Correction or SelfCorrection",
            "default_mapping_status": "compatible_but_different_granularity",
        },
        {
            "legacy_field": "task",
            "legacy_value": "ESTABLISH|DETAIL|CLARIFY|CAUSE|VERIFY|OPEN",
            "legacy_definition": "session information-slot / discourse task",
            "iso_counterpart": "no ISO communicative function equivalent",
            "default_mapping_status": "not_comparable",
        },
        {
            "legacy_field": "L2_center",
            "legacy_value": "OPEN|ANSWER|FOLLOW",
            "legacy_definition": "position of the unit in the local exchange",
            "iso_counterpart": "stimulus_status and Answer/Inform family, not a 1:1 function",
            "default_mapping_status": "compatible_but_different_granularity",
        },
        {
            "legacy_field": "relation_to_question",
            "legacy_value": "RESPONDS_TO|NONE",
            "legacy_definition": "whether the IIU is linked to a related question",
            "iso_counterpart": "functionalDependence link",
            "default_mapping_status": "compatible_but_different_granularity",
        },
        {
            "legacy_field": "related_question_id",
            "legacy_value": "question id or empty",
            "legacy_definition": "single related question pointer",
            "iso_counterpart": "stimulus unit plus one or more dependence antecedents",
            "default_mapping_status": "compatible_but_different_granularity",
        },
    ]

    # ---------- clip-level annotation comparison ----------
    clip_cmp_rows = []
    iiu_crosswalk = []
    question_crosswalk = []
    confirmed_old = []
    confirmed_new = []
    standard_diff = []
    unresolved = []

    def add_issue(bucket, **kwargs):
        kwargs.setdefault("truth_lie_used", "no")
        bucket.append(kwargs)

    formal_clip_ids = sorted(formal_ids)
    extra_iso_anchors = [r for r in iso_clips if r["clip_id"] not in formal_ids]

    for clip_id in formal_clip_ids:
        iso_rows = iso_by_clip.get(clip_id, [])
        iso = iso_rows[0] if iso_rows else {}
        # If duplicate clip_id, keep both later via anchors; formal set currently unique.
        anchor_id = iso.get("anchor_id", "")
        v10 = v10_by_clip.get(clip_id, [{}])[0]
        sess = session_by_clip.get(clip_id, {})
        iiu_clip = iiu_clip_by_id.get(clip_id, {})
        units = iiu_by_clip.get(clip_id, [])
        questions = q_by_clip.get(clip_id, [])
        iso_unit_rows = units_by_anchor.get(anchor_id, [])
        response_units = [u for u in iso_unit_rows if u.get("unit_role") == "response"]
        stimulus_units = [u for u in iso_unit_rows if u.get("unit_role") == "stimulus"]
        response_text_iso = " | ".join(u.get("text", "") for u in response_units) or iso.get("response_text", "")
        stimulus_text_iso = " | ".join(u.get("text", "") for u in stimulus_units) or iso.get("stimulus_text", "")
        iiu_text = " ".join(u.get("text", "") for u in units)
        clip_text = v10.get("clip_text", "")
        conf = iso.get("annotation_confidence", "") or "missing"
        target_old = iiu_clip.get("participant_id", "")
        target_new = iso.get("target_person", "") or v10.get("participant", "")
        target_match = "yes" if names_overlap(target_old, target_new) or (target_old and target_old == target_new) else "no"
        if not target_old or not target_new:
            target_match = "unresolved"

        text_sim_iiu_iso = similarity(iiu_text, response_text_iso)
        text_sim_iiu_clip = similarity(iiu_text, clip_text)
        text_sim_iso_clip = similarity(response_text_iso, clip_text)
        if not units and not response_units:
            text_status = "both_missing"
        elif not units:
            text_status = "legacy_iiu_missing"
        elif not response_units and not iso.get("response_text"):
            text_status = "iso_response_missing"
        elif text_sim_iiu_iso >= 0.80:
            text_status = "consistent"
        elif text_sim_iiu_iso >= 0.50:
            text_status = "partially_consistent"
        else:
            text_status = "divergent"

        pairs, unmatched_new = greedy_align(units, response_units)
        matched = sum(1 for _, j, score in pairs if j is not None)
        if not units and not response_units:
            seg_status = "both_missing"
        elif len(units) == len(response_units) and matched == len(units) and not unmatched_new:
            seg_status = "same_count_and_aligned"
        elif matched and (len(units) != len(response_units) or unmatched_new):
            seg_status = "different_granularity"
        elif not matched:
            seg_status = "unaligned"
        else:
            seg_status = "partially_aligned"

        old_q_texts = [q.get("text", "") for q in questions]
        old_q_join = " || ".join(old_q_texts)
        related_q_ids = unique_join(u.get("related_question_id") or "" for u in units)
        related_q_texts = unique_join(
            (q_by_id.get(qid, {}) or {}).get("text", "") for qid in related_q_ids.split(";") if qid
        )
        stim_status = iso.get("stimulus_status", "")
        q_vs_iso = similarity(related_q_texts or old_q_join, stimulus_text_iso)
        nearest_q = v10.get("nearest_prior_question_text_v10", "")
        q_vs_nearest = similarity(related_q_texts or old_q_join, nearest_q)

        if not (related_q_texts or old_q_texts) and stim_status == "no_applicable_external_stimulus":
            stim_cmp = "both_no_external_stimulus"
        elif not (related_q_texts or old_q_texts) and stim_status == "identified":
            stim_cmp = "iso_adds_stimulus_legacy_has_none"
        elif (related_q_texts or old_q_texts) and stim_status == "identified" and q_vs_iso >= 0.70:
            stim_cmp = "stimulus_text_consistent"
        elif (related_q_texts or old_q_texts) and stim_status == "identified" and q_vs_iso >= 0.40:
            stim_cmp = "stimulus_text_partial"
        elif (related_q_texts or old_q_texts) and stim_status == "identified":
            stim_cmp = "stimulus_text_divergent"
        elif (related_q_texts or old_q_texts) and stim_status == "ambiguous_multiple_candidates":
            stim_cmp = "iso_ambiguous_legacy_has_question"
        elif (related_q_texts or old_q_texts) and stim_status in {"unknown_unrecoverable", "no_applicable_external_stimulus", ""}:
            stim_cmp = "legacy_has_question_iso_has_no_identified_stimulus"
        elif stim_status == "ambiguous_multiple_candidates":
            stim_cmp = "iso_ambiguous_legacy_has_none"
        else:
            stim_cmp = "unresolved_stimulus_comparison"

        links = links_by_anchor.get(anchor_id, [])
        fd_links = [l for l in links if l.get("relation_type") == "functionalDependence"]
        old_responds = any(u.get("relation_to_question") == "RESPONDS_TO" for u in units)
        iso_has_fd = bool(fd_links)
        if old_responds and iso_has_fd and stim_cmp == "stimulus_text_consistent":
            dep_cmp = "dependence_consistent"
        elif old_responds and iso_has_fd:
            dep_cmp = "both_have_dependence_stimulus_differs_or_partial"
        elif old_responds and not iso_has_fd:
            dep_cmp = "legacy_dependence_iso_none"
        elif (not old_responds) and iso_has_fd:
            dep_cmp = "iso_dependence_legacy_none"
        elif (not old_responds) and not iso_has_fd:
            dep_cmp = "both_no_question_dependence"
        else:
            dep_cmp = "unresolved_dependence"

        # speaker of ISO stimulus
        stim_speakers = unique_join(u.get("speaker", "") for u in stimulus_units)
        stim_is_target = any(names_overlap(u.get("speaker", ""), target_new) for u in stimulus_units)

        # judgments, conservative
        clip_issues = []
        if target_match == "no":
            clip_issues.append("target_person_mismatch")
        if text_status == "iso_response_missing" and iiu_text:
            clip_issues.append("iso_response_missing")
        if text_status == "divergent":
            clip_issues.append("response_text_divergent")
        if stim_is_target and stimulus_text_iso:
            clip_issues.append("iso_stimulus_speaker_is_target")
        if sess.get("judgment") == "confirmed_alignment_or_timeline_mismatch":
            clip_issues.append("session_timeline_mismatch_blocks_annotation_judgment")

        # unit crosswalk + label mapping
        mapping_statuses = []
        for i, unit in enumerate(units):
            pair = next((p for p in pairs if p[0] == i), (i, None, 0.0))
            new_unit = response_units[pair[1]] if pair[1] is not None else {}
            acts = acts_by_unit.get(new_unit.get("unit_id", ""), [])
            task_acts = [a for a in acts if a.get("dimension") == "Task"]
            iso_funcs = [a.get("communicative_function", "") for a in task_acts]
            iso_cert = [a.get("certainty", "") for a in acts]
            mapping = map_iiu_to_iso(unit, iso_funcs, iso_cert, stim_status)
            mapping_statuses.append(mapping["mapping_status"])
            unit_links = [
                l
                for l in fd_links
                if l.get("dependent_dialogue_act_id") in {a.get("dialogue_act_id") for a in acts}
            ]
            iiu_crosswalk.append(
                {
                    "clip_id": clip_id,
                    "anchor_id": anchor_id,
                    "legacy_iiu_id": unit.get("iiu_id", ""),
                    "legacy_iiu_session_id": unit.get("session_id", ""),
                    "legacy_text": unit.get("text", ""),
                    "legacy_t_start_sec_clip_local": unit.get("t_start_sec", ""),
                    "legacy_t_end_sec_clip_local": unit.get("t_end_sec", ""),
                    "legacy_L1": unit.get("L1", ""),
                    "legacy_operation": unit.get("operation", ""),
                    "legacy_task": unit.get("task", ""),
                    "legacy_L2_center": unit.get("L2_center", ""),
                    "legacy_related_question_id": unit.get("related_question_id") or "",
                    "legacy_relation_to_question": unit.get("relation_to_question", ""),
                    "legacy_annotation_confidence": unit.get("annotation_confidence", ""),
                    "iso_unit_id": new_unit.get("unit_id", ""),
                    "iso_text": new_unit.get("text", ""),
                    "iso_speaker": new_unit.get("speaker", ""),
                    "iso_start_sec_youtube": new_unit.get("start_sec_youtube", ""),
                    "iso_end_sec_youtube": new_unit.get("end_sec_youtube", ""),
                    "text_similarity": f"{pair[2]:.4f}",
                    "alignment_status": "aligned" if pair[1] is not None else "unaligned",
                    "iso_task_functions": unique_join(iso_funcs),
                    "iso_certainty_values": unique_join(iso_cert),
                    "iso_dialogue_act_ids": unique_join(a.get("dialogue_act_id", "") for a in acts),
                    "iso_functional_dependence_antecedents": unique_join(
                        l.get("antecedent_dialogue_act_id", "") for l in unit_links
                    ),
                    "mapping_status": mapping["mapping_status"],
                    "mapping_reason": mapping["mapping_reason"],
                    "iiu_label_family": mapping["iiu_label_family"],
                    "expected_iso_family": mapping["expected_iso_family"],
                    "iso_annotation_confidence": conf,
                    "session_judgment": sess.get("judgment", ""),
                    "v10_claim_session_id": iso.get("claim_session_id", "") or v10.get("v9_claim_session_id", ""),
                    "time_basis_note": "IIU times are clip-local; ISO times are YouTube episode times; alignment uses text, not raw timestamps",
                    "truth_lie_used": "no",
                }
            )

            # issue classification at unit level, conservative
            if mapping["mapping_status"] in {"equivalent", "compatible_but_different_granularity", "not_comparable"}:
                add_issue(
                    standard_diff,
                    asset="iiu_unit",
                    record_id=unit.get("iiu_id", ""),
                    clip_id=clip_id,
                    classification="standard_or_granularity_difference"
                    if mapping["mapping_status"] != "not_comparable"
                    else "not_comparable_label_systems",
                    reason=mapping["mapping_reason"],
                    confidence="medium",
                    iso_annotation_confidence=conf,
                    evidence_source="iiu_units;iso_functional_segments;iso_dialogue_acts",
                    evidence_quote=unit.get("text", "")[:240],
                )
            elif mapping["mapping_status"] == "conflicting":
                # Do not auto-declare which side is wrong.
                add_issue(
                    unresolved,
                    asset="iiu_unit",
                    record_id=unit.get("iiu_id", ""),
                    clip_id=clip_id,
                    classification="unresolved_label_conflict",
                    reason=mapping["mapping_reason"],
                    confidence="low",
                    iso_annotation_confidence=conf,
                    evidence_source="iiu_units;iso_dialogue_acts",
                    evidence_quote=unit.get("text", "")[:240],
                    unresolved_reason="label conflict across taxonomies; requires turn and question review",
                )

        for q in questions:
            q_text = q.get("text", "")
            sim_iso = similarity(q_text, stimulus_text_iso)
            sim_nearest = similarity(q_text, nearest_q)
            if stim_status == "identified" and sim_iso >= 0.70:
                q_status = "consistent_with_iso_stimulus"
            elif stim_status == "identified" and sim_iso >= 0.40:
                q_status = "partial_with_iso_stimulus"
            elif stim_status == "identified":
                q_status = "divergent_from_iso_stimulus"
            elif stim_status == "ambiguous_multiple_candidates":
                q_status = "iso_ambiguous"
            elif not stimulus_text_iso:
                q_status = "iso_stimulus_absent"
            else:
                q_status = "unresolved"
            question_crosswalk.append(
                {
                    "legacy_question_id": q.get("question_id", ""),
                    "clip_id": clip_id,
                    "anchor_id": anchor_id,
                    "legacy_iiu_session_id": q.get("session_id", ""),
                    "legacy_question_text": q_text,
                    "legacy_question_speaker": q.get("speaker_id", ""),
                    "legacy_question_status": q.get("question_status", ""),
                    "legacy_linked_iiu_ids": unique_join(q.get("linked_iiu_ids") or []),
                    "iso_stimulus_status": stim_status,
                    "iso_stimulus_text": stimulus_text_iso,
                    "iso_stimulus_functions": iso.get("stimulus_functions", ""),
                    "iso_stimulus_speakers": stim_speakers,
                    "iso_stimulus_similarity": f"{sim_iso:.4f}",
                    "v10_nearest_prior_question_text": nearest_q,
                    "v10_nearest_similarity": f"{sim_nearest:.4f}",
                    "nearest_question_treated_as_gold": "no",
                    "question_comparison_status": q_status,
                    "iso_has_functional_dependence": "yes" if iso_has_fd else "no",
                    "iso_annotation_confidence": conf,
                    "v10_claim_session_id": iso.get("claim_session_id", ""),
                    "session_judgment": sess.get("judgment", ""),
                    "evidence_source": "iiu_questions;iso_clip_annotations;iso_functional_segments;v10_clip_mapping",
                    "truth_lie_used": "no",
                }
            )

        # clip-level confirmed errors, only with strong evidence
        clip_class = "unresolved_or_mixed"
        clip_reason = []
        if "session_timeline_mismatch_blocks_annotation_judgment" in clip_issues:
            clip_class = "unresolved"
            clip_reason.append("Session/timeline mismatch must be settled before annotation differences can be judged")
        elif text_status == "iso_response_missing" and text_sim_iiu_clip >= 0.70:
            clip_class = "confirmed_new_annotation_error"
            clip_reason.append("ISO response text missing while legacy IIU text matches DOLOS clip text")
            add_issue(
                confirmed_new,
                asset="clip",
                record_id=anchor_id or clip_id,
                clip_id=clip_id,
                classification=clip_class,
                reason=clip_reason[-1],
                confidence="high",
                iso_annotation_confidence=conf,
                evidence_source="iso_clip_annotations;iiu_units;v10_clip_text",
                evidence_quote=iiu_text[:240],
            )
        elif stim_is_target and stimulus_text_iso and not looks_like_question(stimulus_text_iso):
            clip_class = "confirmed_new_annotation_error"
            clip_reason.append("ISO stimulus speaker is the target person and the stimulus text is not a question")
            add_issue(
                confirmed_new,
                asset="clip",
                record_id=anchor_id or clip_id,
                clip_id=clip_id,
                classification=clip_class,
                reason=clip_reason[-1],
                confidence="medium",
                iso_annotation_confidence=conf,
                evidence_source="iso_functional_segments",
                evidence_quote=stimulus_text_iso[:240],
            )
        elif questions and all(not looks_like_question(q.get("text", "")) for q in questions) and similarity(
            old_q_join, iiu_text
        ) >= 0.70:
            clip_class = "confirmed_old_annotation_error"
            clip_reason.append("legacy question text is not question-like and overlaps the target IIU response")
            add_issue(
                confirmed_old,
                asset="clip",
                record_id=clip_id,
                clip_id=clip_id,
                classification=clip_class,
                reason=clip_reason[-1],
                confidence="medium",
                iso_annotation_confidence=conf,
                evidence_source="iiu_questions;iiu_units",
                evidence_quote=old_q_join[:240],
            )
        elif text_status == "consistent" and stim_cmp in {
            "both_no_external_stimulus",
            "stimulus_text_consistent",
        } and dep_cmp in {"dependence_consistent", "both_no_question_dependence"}:
            clip_class = "consistent_or_standard_difference"
            clip_reason.append("response text, stimulus and dependence agree at comparison thresholds")
        elif stim_cmp == "iso_adds_stimulus_legacy_has_none":
            clip_class = "organization_or_coverage_difference"
            clip_reason.append("ISO recovered a stimulus candidate that historical IIU did not store; nearest/ISO stimulus is not auto-accepted as gold")
        elif text_status in {"partially_consistent", "divergent"} or stim_cmp.endswith("divergent") or "divergent" in stim_cmp:
            clip_class = "unresolved"
            clip_reason.append("text or stimulus differs; neither side is treated as gold")
        else:
            clip_class = "unresolved_or_standard_difference"
            clip_reason.append("remaining differences are granularity, missing evidence, or incomplete alignment")

        if clip_class == "unresolved":
            add_issue(
                unresolved,
                asset="clip",
                record_id=anchor_id or clip_id,
                clip_id=clip_id,
                classification=clip_class,
                reason="; ".join(clip_reason),
                confidence="low",
                iso_annotation_confidence=conf,
                evidence_source="iiu;iso;v10",
                evidence_quote=(response_text_iso or iiu_text)[:240],
                unresolved_reason="; ".join(clip_reason),
            )

        clip_cmp_rows.append(
            {
                "clip_id": clip_id,
                "anchor_id": anchor_id,
                "iso_anchor_count_for_clip": str(len(iso_rows)),
                "legacy_target_person": target_old,
                "iso_target_person": target_new,
                "target_person_match": target_match,
                "legacy_iiu_session_id": iiu_clip.get("session_id", ""),
                "v10_claim_session_id": iso.get("claim_session_id", "") or v10.get("v9_claim_session_id", ""),
                "session_judgment": sess.get("judgment", ""),
                "legacy_iiu_unit_count": str(len(units)),
                "iso_response_unit_count": str(len(response_units)),
                "iso_stimulus_unit_count": str(len(stimulus_units)),
                "legacy_iiu_text": iiu_text,
                "iso_response_text": response_text_iso,
                "dolos_clip_text": clip_text,
                "iiu_vs_iso_response_similarity": f"{text_sim_iiu_iso:.4f}",
                "iiu_vs_clip_text_similarity": f"{text_sim_iiu_clip:.4f}",
                "iso_vs_clip_text_similarity": f"{text_sim_iso_clip:.4f}",
                "response_text_status": text_status,
                "segmentation_status": seg_status,
                "legacy_question_count": str(len(questions)),
                "legacy_related_question_texts": related_q_texts,
                "iso_stimulus_status": stim_status,
                "iso_stimulus_text": stimulus_text_iso,
                "iso_stimulus_speakers": stim_speakers,
                "stimulus_comparison": stim_cmp,
                "legacy_has_responds_to": "yes" if old_responds else "no",
                "iso_functional_dependence_count": str(len(fd_links)),
                "dependence_comparison": dep_cmp,
                "iso_response_functions": iso.get("response_functions", ""),
                "iso_certainty_values": iso.get("response_certainty_values", ""),
                "label_mapping_statuses": unique_join(mapping_statuses),
                "iso_annotation_confidence": conf,
                "iso_review_required": iso.get("review_required", ""),
                "clip_classification": clip_class,
                "clip_classification_reason": "; ".join(clip_reason),
                "v10_nearest_question_used_as_gold": "no",
                "truth_lie_used": "no",
                "evidence_source": "iiu_units;iiu_questions;iso_annotations;v10_clip_mapping;session_comparison_v12",
            }
        )

    # extra ISO anchors outside formal IIU set
    extra_rows = []
    for iso in extra_iso_anchors:
        extra_rows.append(
            {
                "anchor_id": iso.get("anchor_id", ""),
                "clip_id": iso.get("clip_id", ""),
                "iso_annotation_confidence": iso.get("annotation_confidence", ""),
                "stimulus_status": iso.get("stimulus_status", ""),
                "response_text": iso.get("response_text", ""),
                "claim_session_id": iso.get("claim_session_id", ""),
                "comparison_status": "no_legacy_iiu_sr_formal_record",
                "note": "Present in new 1678-anchor ISO set; historical IIU/S-R formal release covers 1479 clips",
                "truth_lie_used": "no",
            }
        )

    # S-R crosswalk
    sr_rows = []
    teacher_by_hash = {r["clip_id"]: r for r in teacher}
    bridge_counts = Counter()
    for row in sidecar:
        hash_id = row["clip_id"]
        original, bridge_method = original_clip_for_hash(hash_id)
        bridge_counts[bridge_method] += 1
        iso = iso_by_clip.get(original, [{}])[0] if original else {}
        v10 = v10_by_clip.get(original, [{}])[0] if original else {}
        events = row.get("events") or []
        stim_texts = [e.get("stimulus_text") for e in events if e.get("stimulus_text")]
        responses = [e.get("clip_response") for e in events if e.get("clip_response")]
        stim_join = " || ".join(stim_texts)
        resp_join = " || ".join(responses)
        iso_stim = iso.get("stimulus_text", "")
        iso_resp = iso.get("response_text", "")
        stim_sim = similarity(stim_join, iso_stim)
        resp_sim = similarity(resp_join, iso_resp)
        if not original:
            status = "unbridged_hash"
        elif not events:
            status = "legacy_sr_event_missing"
        elif not stim_join and iso.get("stimulus_status") == "identified":
            status = "legacy_stimulus_missing_iso_identified"
        elif not stim_join and iso.get("stimulus_status") == "no_applicable_external_stimulus":
            status = "both_lack_external_stimulus_or_opening"
        elif stim_join and stim_sim >= 0.70:
            status = "stimulus_consistent"
        elif stim_join and iso_stim:
            status = "stimulus_divergent"
        elif stim_join and not iso_stim:
            status = "legacy_has_stimulus_iso_absent"
        else:
            status = "unresolved"
        sr_rows.append(
            {
                "hashed_clip_id": hash_id,
                "original_clip_id": original,
                "bridge_method": bridge_method,
                "legacy_sr_session_id": row.get("session_id", ""),
                "legacy_clip_stage": row.get("clip_stage", ""),
                "legacy_event_count": str(len(events)),
                "legacy_stimulus_text": stim_join,
                "legacy_response_text": resp_join,
                "legacy_stimulus_missing": "yes" if events and not stim_join else "no",
                "iso_anchor_id": iso.get("anchor_id", ""),
                "iso_stimulus_status": iso.get("stimulus_status", ""),
                "iso_stimulus_text": iso_stim,
                "iso_response_text": iso_resp,
                "stimulus_similarity": f"{stim_sim:.4f}",
                "response_similarity": f"{resp_sim:.4f}",
                "iso_annotation_confidence": iso.get("annotation_confidence", ""),
                "v10_claim_session_id": iso.get("claim_session_id", "") or v10.get("v9_claim_session_id", ""),
                "v10_nearest_question_text": v10.get("nearest_prior_question_text_v10", ""),
                "nearest_question_treated_as_gold": "no",
                "sr_comparison_status": status,
                "teacher_visible_observation_count": str(len((teacher_by_hash.get(hash_id) or {}).get("observations") or [])),
                "truth_lie_used": "no",
                "evidence_source": "sr_sidecar;asr_bridge;iso_clip_annotations;v10_clip_mapping",
            }
        )

    # stratified stats
    def stratify(rows, key="iso_annotation_confidence"):
        out = {}
        for level in ["high", "medium", "low", "missing"]:
            subset = [r for r in rows if (r.get(key) or "missing") == level]
            out[level] = {
                "n": len(subset),
                "response_text_status": dict(Counter(r.get("response_text_status", "") for r in subset)),
                "segmentation_status": dict(Counter(r.get("segmentation_status", "") for r in subset)),
                "stimulus_comparison": dict(Counter(r.get("stimulus_comparison", "") for r in subset)),
                "dependence_comparison": dict(Counter(r.get("dependence_comparison", "") for r in subset)),
                "clip_classification": dict(Counter(r.get("clip_classification", "") for r in subset)),
                "target_person_match": dict(Counter(r.get("target_person_match", "") for r in subset)),
            }
        return out

    stats = {
        "task": "B_annotation_comparison_v12",
        "created_at": datetime.now(CST).isoformat(timespec="seconds"),
        "truth_lie_used_for_matching_or_judgment": False,
        "nearest_question_treated_as_gold": False,
        "session_change_counted_as_dialogue_act_error": False,
        "source_files_modified": False,
        "formal_clips_compared": len(clip_cmp_rows),
        "iso_anchors": len(iso_clips),
        "extra_iso_anchors_without_legacy_iiu": len(extra_rows),
        "iiu_units": len(iiu_units),
        "iiu_crosswalk_rows": len(iiu_crosswalk),
        "legacy_questions": len(iiu_questions),
        "sr_rows": len(sr_rows),
        "sr_bridge_methods": dict(bridge_counts),
        "response_text_status": dict(Counter(r["response_text_status"] for r in clip_cmp_rows)),
        "segmentation_status": dict(Counter(r["segmentation_status"] for r in clip_cmp_rows)),
        "stimulus_comparison": dict(Counter(r["stimulus_comparison"] for r in clip_cmp_rows)),
        "dependence_comparison": dict(Counter(r["dependence_comparison"] for r in clip_cmp_rows)),
        "clip_classification": dict(Counter(r["clip_classification"] for r in clip_cmp_rows)),
        "target_person_match": dict(Counter(r["target_person_match"] for r in clip_cmp_rows)),
        "label_mapping_status": dict(Counter(r["mapping_status"] for r in iiu_crosswalk)),
        "question_comparison_status": dict(Counter(r["question_comparison_status"] for r in question_crosswalk)),
        "sr_comparison_status": dict(Counter(r["sr_comparison_status"] for r in sr_rows)),
        "by_iso_confidence": stratify(clip_cmp_rows),
        "issue_list_counts": {
            "confirmed_old": len(confirmed_old),
            "confirmed_new": len(confirmed_new),
            "standard_or_granularity": len(standard_diff),
            "unresolved": len(unresolved),
        },
        "notes": [
            "ISO annotations are an automatic baseline, not gold.",
            "IIU L1/L2/Operation/Task are not scored by string equality against ISO functions.",
            "Session reassignment is recorded but not counted as a dialogue-act error.",
        ],
    }

    write_csv(OUTPUTS / "DOLOS_ISO_vs_IIU_clip_comparison_v12.csv", clip_cmp_rows)
    write_csv(OUTPUTS / "DOLOS_IIU_to_ISO_functional_act_crosswalk_v12.csv", iiu_crosswalk)
    write_csv(OUTPUTS / "DOLOS_IIU_question_to_ISO_stimulus_crosswalk_v12.csv", question_crosswalk)
    write_csv(OUTPUTS / "DOLOS_SR_to_ISO_stimulus_dependence_crosswalk_v12.csv", sr_rows)
    write_csv(OUTPUTS / "DOLOS_IIU_ISO_label_definition_map_v12.csv", label_map_rows)
    write_csv(OUTPUTS / "DOLOS_ISO_extra_anchors_without_legacy_IIU_v12.csv", extra_rows)
    write_csv(OUTPUTS / "DOLOS_annotation_confirmed_old_errors_v12.csv", confirmed_old)
    write_csv(OUTPUTS / "DOLOS_annotation_confirmed_new_errors_v12.csv", confirmed_new)
    write_csv(OUTPUTS / "DOLOS_annotation_standard_differences_v12.csv", standard_diff)
    write_csv(OUTPUTS / "DOLOS_annotation_unresolved_v12.csv", unresolved)
    (OUTPUTS / "DOLOS_annotation_comparison_stats_v12.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (WORK / "annotation_comparison_checkpoint_v12.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: stats[k] for k in stats if k != "by_iso_confidence"}, ensure_ascii=False, indent=2))
    print("BY_CONFIDENCE")
    print(json.dumps(stats["by_iso_confidence"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
