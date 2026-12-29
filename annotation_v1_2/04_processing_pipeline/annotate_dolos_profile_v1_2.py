#!/usr/bin/env python3
"""DOLOS ISO Profile V1.2 incremental auto pre-annotation.

Reads v10 Sessions and V1.1 ISO layers. Writes only V1.2 outputs.
Does not overwrite V1.1, IIU, S-R, or source Session files.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = ROOT / "annotation_v1_2"
VERSION = "DOLOS_ISO24617_PROFILE_v1.2_auto_v2"

PILOT_SESSIONS = [
    "CLAIM_SESS_0001",
    "CLAIM_SESS_0002",
    "CLAIM_SESS_0003",
    "CLAIM_SESS_0004",
    "CLAIM_SESS_0005",
    "CLAIM_SESS_0007",
    "CLAIM_SESS_0030",
    "PARTIAL_CLAIM_SESS_0001",
]

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "to", "of", "in", "on", "for", "with",
    "i", "you", "he", "she", "it", "we", "they", "my", "your", "his", "her",
    "is", "was", "are", "were", "be", "been", "am", "do", "did", "does", "have",
    "has", "had", "that", "this", "these", "those", "so", "then", "just", "like",
    "yeah", "yes", "no", "oh", "um", "uh", "well", "right", "ok", "okay",
}

CONNECTIVES = [
    ("purpose", [r"\bso that\s+(i|you|he|she|we|they|it)\b", r"\bin order to\b", r"\bin order for\b"]),
    ("cause", [r"\bbecause\b", r"\bthat's why\b", r"\bthat is why\b", r"\btherefore\b", r"\bas a result\b"]),
    ("exemplification", [r"\bfor example\b", r"\bfor instance\b", r"\bsuch as\b"]),
    ("restatement", [r"\bin other words\b", r"\bthat is to say\b", r"\bi\.e\.\b"]),
    ("condition", [r"\bunless\b", r"\bas long as\b", r"(^|[,;:])\s*if\b", r"\bif i\b", r"\bif you\b", r"\bif we\b"]),
    ("contrast", [r"\bhowever\b", r"\bwhereas\b", r"\bon the other hand\b", r"\bbut\b", r"\balthough\b", r"\bthough\b"]),
    ("elaboration", [r"\bspecifically\b", r"\bin particular\b", r"\bmore specifically\b"]),
]

ROLE_MAP = {
    "cause": ("result", "reason"),
    "condition": ("consequent", "antecedent"),
    "purpose": ("enablement", "goal"),
    "exemplification": ("set", "instance"),
    "elaboration": ("broad", "specific"),
    "restatement": ("arg1", "arg2"),
    "expansion": ("narrative", "expander"),
    "contrast": ("arg1", "arg2"),
}

QUESTION_RULES = [
    ("evidence", [r"\bprove\b", r"\bevidence\b", r"\bshow (me|us)\b", r"\bdemonstrate\b", r"\bwhat proof\b"]),
    ("time", [r"\bwhen\b", r"\bhow long\b", r"\bhow often\b", r"\bwhat time\b", r"\bwhat year\b", r"\bwhat age\b", r"\bhow many (years|months|weeks|days|hours)\b"]),
    ("quantity", [r"\bhow many\b", r"\bhow much\b", r"\bhow old\b"]),
    ("place", [r"\bwhere\b", r"\bwhich (village|town|city|place|country|room|house)\b"]),
    ("person", [r"\bwho\b", r"\bwhom\b", r"\bwhose\b"]),
    ("purpose", [r"\bwhat for\b", r"\bwhy did you\b", r"\bwhy would you\b", r"\bwhy do you\b"]),
    ("cause", [r"\bwhy\b", r"\bhow come\b", r"\bwhat caused\b", r"\bwhat's the reason\b", r"\bwhat is the reason\b"]),
    ("manner", [r"\bhow did you\b", r"\bhow would you\b", r"\bin what way\b", r"\bhow do you (?!know\b)", r"\bhow\b"]),
    ("procedural", [r"\bread the card\b", r"\bshall we\b", r"\bcan i ask you something\b"]),
]


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fieldnames})


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").replace('"', " ")).strip()


def tokens(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[a-z0-9']+", norm(text).lower()) if tok not in STOPWORDS and len(tok) > 2}


def downgrade(conf: str) -> str:
    return {"high": "medium", "medium": "low", "low": "low"}[conf]


def mixed_speaker(text: str) -> bool:
    return bool(re.search(r"\s-\s|^\s*-", text or ""))


def find_connective(text: str) -> tuple[str, str] | None:
    lowered = text.lower()
    if re.search(r"\b(know|knew|said|says|wonder|wondered|asked|ask) if\b", lowered):
        # Embedded interrogative if is not a Condition connective.
        lowered_for_condition = re.sub(r"\b(know|knew|said|says|wonder|wondered|asked|ask) if\b", " ", lowered)
    else:
        lowered_for_condition = lowered
    for rel, patterns in CONNECTIVES:
        haystack = lowered_for_condition if rel == "condition" else lowered
        for pattern in patterns:
            match = re.search(pattern, haystack)
            if match:
                return rel, match.group(0).strip(" ,;:")
    return None


def split_on_connective(text: str, cue: str) -> tuple[str, str] | None:
    match = re.search(re.escape(cue), text, flags=re.IGNORECASE)
    if not match:
        return None
    left = norm(text[: match.start()])
    right = norm(text[match.end() :])
    if left and right:
        return left, right
    return None


def classify_question(question: str, prior: str) -> tuple[str, str, str, str]:
    q = norm(question)
    ql = q.lower()
    secondary = ""
    basis = "question_only"
    evidence = "surface_question_form"
    if not q:
        return "other", "", "low", "empty_question"
    if re.search(r"\bhow do you know\b", ql):
        return "other", "", "medium", "how_do_you_know_acquaintance_or_evidence_ambiguous"

    for label, patterns in QUESTION_RULES:
        for pattern in patterns:
            if re.search(pattern, ql):
                conf = "high" if label not in {"manner", "cause", "purpose"} else "medium"
                if label == "manner" and re.search(r"\bhow (did|do|would) you\b", ql):
                    conf = "high"
                if label == "cause" and re.search(r"\bwhy did you\b|\bwhy do you\b|\bwhy would you\b", ql):
                    # purpose rule should have fired first; keep as safety
                    return "purpose", "cause", "medium", "why_plus_agent_action"
                if label == "purpose":
                    basis = "question_plus_prior_context" if prior else "question_only"
                    evidence = f"purpose_cue:{pattern}"
                    return "purpose", "cause", conf, evidence
                if label == "cause" and prior:
                    basis = "question_plus_prior_context"
                evidence = f"need_cue:{pattern}"
                if mixed_speaker(q):
                    conf = downgrade(conf)
                return label, secondary, conf, evidence

    if re.search(r"\bhow do you know\b", ql):
        return "other", "", "medium", "how_do_you_know_acquaintance_or_evidence_ambiguous"
    if re.search(r"\b(what|which)\b", ql):
        conf = "medium" if mixed_speaker(q) else "high"
        return "other", "", conf, "what_or_which_without_specific_need"
    if q.endswith("?") or re.match(r"^(do|does|did|is|are|was|were|can|could|have|has|had|will|would)\b", ql):
        conf = "medium" if mixed_speaker(q) else "high"
        return "verification", "", conf, "yes_no_or_auxiliary_question"

    if mixed_speaker(q):
        return "other", "", "low", "mixed_speaker_unclassified"
    return "other", "", "low", "no_stable_need_cue"


def correction_cue(text: str) -> bool:
    lowered = text.lower().strip()
    return bool(
        re.match(r"^(no,|no\.|i mean\b)", lowered)
        or re.search(r"\bactually,? it was\b", lowered)
        or re.search(r"\bnot .+\bbut\b", lowered)
    )


def status_against_history(text: str, history: list[dict]) -> tuple[str, str, str, str]:
    current = tokens(text)
    if not current or re.fullmatch(r"(laughter|applause|music)", norm(text).lower()):
        return "uncertain", "", "low", "empty_or_function_only_text"
    if correction_cue(text):
        antecedent = history[-1]["point_id"] if history else ""
        return "correction", antecedent, "medium", "explicit_correction_cue"
    best = None
    best_score = 0.0
    for item in history:
        prev = tokens(item["point_text"])
        if not prev:
            continue
        overlap = len(current & prev) / max(1, len(current | prev))
        if overlap > best_score:
            best_score = overlap
            best = item
    if best and best_score >= 0.72:
        return "restatement", best["point_id"], "medium", f"high_overlap:{best_score:.2f}"
    if best and best_score >= 0.28 and len(current - tokens(best["point_text"])) >= 1:
        return "added_detail", best["point_id"], "medium", f"partial_overlap_plus_new:{best_score:.2f}"
    if history and re.match(r"^(when|because|so|and|with|to|despite|first|then|after)\b", norm(text).lower()):
        return "added_detail", history[-1]["point_id"], "medium", "continuation_fragment_after_prior_point"
    return "first_mention", "", "medium", "no_prior_proposition_match"


def assign_roles(rel: str, left_id: str, right_id: str, left_text: str, right_text: str, cue_in_right: bool) -> tuple[str, str, str, str, str, str]:
    """Return arg1_id, arg2_id, arg1_text, arg2_text, arg1_role, arg2_role using ISO semantic roles."""
    role1, role2 = ROLE_MAP[rel]
    if rel in {"cause", "purpose", "exemplification", "elaboration", "expansion", "restatement", "contrast"}:
        # Default: earlier text is Arg1, later text is Arg2, then swap if cue shows reverse semantics.
        arg1_id, arg2_id, arg1_text, arg2_text = left_id, right_id, left_text, right_text
        if rel == "purpose":
            left_goal = bool(re.search(r"\b(in order to|so that)\b", left_text.lower()))
            right_goal = bool(re.search(r"\b(in order to|so that)\b", right_text.lower()))
            # ISO Purpose: Arg1 = Enablement, Arg2 = Goal.
            if left_goal and not right_goal:
                return right_id, left_id, right_text, left_text, role1, role2
        return arg1_id, arg2_id, arg1_text, arg2_text, role1, role2
    if rel == "condition":
        left_has = bool(re.search(r"\b(if|unless)\b", left_text.lower()))
        right_has = bool(re.search(r"\b(if|unless)\b", right_text.lower()))
        # ISO: Arg1 = Consequent, Arg2 = Antecedent.
        if left_has and not right_has:
            return right_id, left_id, right_text, left_text, role1, role2
        return left_id, right_id, left_text, right_text, role1, role2
    return left_id, right_id, left_text, right_text, role1, role2


class Annotator:
    def __init__(self, sessions_filter: set[str] | None):
        self.sessions_filter = sessions_filter
        self.exceptions: list[dict] = []
        self.sessions = read_csv(ROOT / "outputs" / "DOLOS_claim_sessions_v10_team_qa_enriched.csv")
        self.turns = read_csv(ROOT / "outputs" / "DOLOS_claim_session_turns_v10_team_qa_enriched.csv")
        self.clips = read_csv(ROOT / "outputs" / "DOLOS_ISO_clip_annotations_v1.csv")
        self.segments = read_csv(ROOT / "outputs" / "DOLOS_ISO_functional_segments_v1.csv")
        self.turns_by_session: dict[str, list[dict]] = defaultdict(list)
        for turn in self.turns:
            self.turns_by_session[turn["claim_session_id"]].append(turn)
        for session_id in self.turns_by_session:
            self.turns_by_session[session_id].sort(key=lambda row: int(row["turn_index"]))
        self.segments_by_anchor: dict[str, list[dict]] = defaultdict(list)
        for seg in self.segments:
            self.segments_by_anchor[seg["anchor_id"]].append(seg)

    def selected_sessions(self) -> set[str]:
        ids = {row["claim_session_id"] for row in self.sessions}
        if self.sessions_filter:
            return ids & self.sessions_filter
        return ids

    def log(self, kind: str, **payload) -> None:
        self.exceptions.append({"kind": kind, **payload})

    def run(self) -> dict[str, list[dict]]:
        selected = self.selected_sessions()
        drlinks: list[dict] = []
        questions: list[dict] = []
        points: list[dict] = []
        link_n = 0
        q_n = 0
        p_n = 0

        clips = [row for row in self.clips if row["claim_session_id"] in selected]
        for clip in clips:
            session_id = clip["claim_session_id"]
            session_turns = self.turns_by_session.get(session_id, [])
            if not session_turns:
                self.log("missing_session_turns", anchor_id=clip["anchor_id"], claim_session_id=session_id)

            # Question needs for V1.1 stimuli
            if clip.get("stimulus_unit_ids"):
                q_n += 1
                prior = self.prior_text(session_turns, float(clip["clip_start_sec"] or 0))
                need, secondary, conf, evidence = classify_question(clip.get("stimulus_text", ""), prior)
                if clip.get("stimulus_status") in {"ambiguous_multiple_candidates", "unknown_unrecoverable"}:
                    conf = downgrade(conf)
                questions.append({
                    "question_id": f"Q_V12_{q_n:05d}",
                    "claim_session_id": session_id,
                    "unit_id": clip.get("stimulus_unit_ids", ""),
                    "anchor_id": clip["anchor_id"],
                    "question_text": clip.get("stimulus_text", ""),
                    "prior_context": prior[-400:],
                    "information_need": need,
                    "secondary_need": secondary,
                    "iso_question_function": clip.get("stimulus_functions", ""),
                    "judgment_basis": "question_plus_prior_context" if prior else "question_only",
                    "confidence": conf,
                    "review_required": "yes" if conf != "high" or clip.get("stimulus_status") != "identified" else "no",
                    "evidence": evidence + f";stimulus_status={clip.get('stimulus_status','')}",
                    "annotation_version": VERSION,
                })

            segs = self.segments_by_anchor.get(clip["anchor_id"], [])
            responses = [seg for seg in segs if seg["unit_role"] == "response"]
            if not responses:
                self.log("no_response_segments", anchor_id=clip["anchor_id"])

            # Intra-clip drLinks
            for left, right in zip(responses, responses[1:]):
                created = self.relate_pair(
                    session_id, clip, left["unit_id"], right["unit_id"], left["text"], right["text"],
                    cross_segment=True, cross_turn=False,
                )
                for item in created:
                    link_n += 1
                    item["link_id"] = f"DR_V12_{link_n:05d}"
                    drlinks.append(item)

            for seg in responses:
                found = find_connective(seg["text"])
                if found:
                    rel, cue = found
                    parts = split_on_connective(seg["text"], cue)
                    if parts:
                        left_text, right_text = parts
                        created = self.make_link(
                            session_id, clip, f"{seg['unit_id']}_L", f"{seg['unit_id']}_R",
                            left_text, right_text, rel, cue, "explicit",
                            "high" if rel not in {"contrast", "condition"} else "medium",
                            False, False, f"intra_unit_connective:{cue}",
                        )
                        link_n += 1
                        created["link_id"] = f"DR_V12_{link_n:05d}"
                        drlinks.append(created)

            # Cross-turn same-speaker narrative near the clip
            nearby = [
                turn for turn in session_turns
                if turn.get("overlapping_clip_ids") and clip["clip_id"] in turn.get("overlapping_clip_ids", "")
            ]
            for left, right in zip(nearby, nearby[1:]):
                if left.get("speaker_v10") and left.get("speaker_v10") == right.get("speaker_v10"):
                    created = self.relate_pair(
                        session_id, clip,
                        f"{session_id}_T{int(left['turn_index']):03d}",
                        f"{session_id}_T{int(right['turn_index']):03d}",
                        left["text"], right["text"],
                        cross_segment=True, cross_turn=True,
                    )
                    for item in created:
                        link_n += 1
                        item["link_id"] = f"DR_V12_{link_n:05d}"
                        drlinks.append(item)

        # Session-level questions and information-point history
        for session_id in sorted(selected):
            session_turns = self.turns_by_session.get(session_id, [])
            history: list[dict] = []
            clip_by_id = {row["clip_id"] + "|" + row["anchor_id"]: row for row in clips if row["claim_session_id"] == session_id}
            anchors_for_clip = defaultdict(list)
            for row in clips:
                if row["claim_session_id"] == session_id:
                    anchors_for_clip[row["clip_id"]].append(row)

            for turn in session_turns:
                text = norm(turn.get("text", ""))
                if not text:
                    self.log("empty_turn", claim_session_id=session_id, turn_index=turn.get("turn_index"))
                    continue
                looks_like_question = (
                    turn.get("is_question_candidate") == "yes"
                    and turn.get("role") not in {"opening_claim", "clip_protagonist_response_or_statement"}
                    and (
                        "?" in text
                        or bool(re.search(r"\b(what|who|whom|whose|where|when|why|how|which)\b", text.lower()))
                        or bool(re.match(r"^(do|does|did|is|are|was|were|can|could|have|has|had|will|would)\b", text.lower()))
                    )
                )
                if looks_like_question:
                    q_n += 1
                    prior = self.prior_text(session_turns, float(turn["start_sec_youtube"] or 0))
                    need, secondary, conf, evidence = classify_question(text, prior)
                    questions.append({
                        "question_id": f"Q_V12_{q_n:05d}",
                        "claim_session_id": session_id,
                        "unit_id": f"{session_id}_T{int(turn['turn_index']):03d}",
                        "anchor_id": "",
                        "question_text": text,
                        "prior_context": prior[-400:],
                        "information_need": need,
                        "secondary_need": secondary,
                        "iso_question_function": "",
                        "judgment_basis": "question_plus_prior_context" if prior else "question_only",
                        "confidence": conf,
                        "review_required": "yes" if conf != "high" else "no",
                        "evidence": evidence,
                        "annotation_version": VERSION,
                    })

                overlapping = [cid for cid in (turn.get("overlapping_clip_ids") or "").split(";") if cid]
                scene = "statement" if turn.get("role") == "opening_claim" else "answer"
                if (
                    looks_like_question
                    or text.endswith("?")
                    or re.fullmatch(r"(laughter|applause|music)", text.lower())
                    or bool(re.match(r"^(what|who|where|when|why|how|which|do you|did you|is that)\b", text.lower()))
                ):
                    continue
                target_like = turn.get("role") in {
                    "opening_claim",
                    "clip_protagonist_response_or_statement",
                } or bool(overlapping)
                if not target_like:
                    # Still add non-target informational turns to history for later status recovery.
                    if turn.get("role") not in {"question_candidate"}:
                        history.append({
                            "point_id": f"{session_id}_T{int(turn['turn_index']):03d}",
                            "point_text": text,
                        })
                    continue

                anchor_id = ""
                clip_id = overlapping[0] if overlapping else ""
                if clip_id and anchors_for_clip.get(clip_id):
                    # Prefer the anchor whose clip window overlaps the turn.
                    chosen = anchors_for_clip[clip_id][0]
                    for candidate in anchors_for_clip[clip_id]:
                        start = float(candidate["clip_start_sec"] or 0)
                        end = float(candidate["clip_end_sec"] or 0)
                        t0 = float(turn["start_sec_youtube"] or 0)
                        if start <= t0 <= end or abs(start - t0) < 3:
                            chosen = candidate
                            break
                    anchor_id = chosen["anchor_id"]
                    clip_id = chosen["clip_id"]
                    if chosen.get("clip_text_role_effective") == "opening_claim":
                        scene = "statement"
                    elif chosen.get("clip_text_role_effective") == "answer_to_prior_question":
                        scene = "answer"

                p_n += 1
                status, antecedent, conf, evidence = status_against_history(text, history)
                if mixed_speaker(text):
                    conf = downgrade(conf)
                point = {
                    "point_id": f"IP_V12_{p_n:05d}",
                    "claim_session_id": session_id,
                    "anchor_id": anchor_id,
                    "clip_id": clip_id,
                    "scene_type": scene,
                    "unit_id": f"{session_id}_T{int(turn['turn_index']):03d}",
                    "point_index": "1",
                    "point_text": text,
                    "information_status": status,
                    "antecedent_point_id": antecedent,
                    "evidence": evidence,
                    "confidence": conf,
                    "review_required": "yes" if conf != "high" or status == "uncertain" else "no",
                    "annotation_version": VERSION,
                }
                # first_mention with clear content can be medium; keep review for non-high.
                points.append(point)
                history.append(point)

        return {
            "drlinks": drlinks,
            "questions": questions,
            "points": points,
            "exceptions": self.exceptions,
        }

    def prior_text(self, turns: list[dict], start_sec: float) -> str:
        parts = []
        for turn in turns:
            try:
                t0 = float(turn["start_sec_youtube"] or 0)
            except ValueError:
                continue
            if t0 < start_sec:
                parts.append(norm(turn.get("text", "")))
        return " | ".join(parts[-8:])

    def relate_pair(self, session_id, clip, left_id, right_id, left_text, right_text, cross_segment, cross_turn) -> list[dict]:
        left_text = norm(left_text)
        right_text = norm(right_text)
        if not left_text or not right_text:
            self.log("empty_relation_argument", left_id=left_id, right_id=right_id)
            return []
        found = find_connective(right_text) or find_connective(left_text + " " + right_text)
        if found:
            rel, cue = found
            conf = "high" if cue not in {"but", "if", "so", "though", "although"} else "medium"
            if mixed_speaker(left_text) or mixed_speaker(right_text):
                conf = downgrade(conf)
            return [self.make_link(
                session_id, clip, left_id, right_id, left_text, right_text, rel, cue, "explicit",
                conf, cross_segment, cross_turn, f"explicit_cue:{cue}",
            )]

        # Conservative implicit candidates
        left_toks = tokens(left_text)
        right_toks = tokens(right_text)
        if left_toks and right_toks:
            overlap = len(left_toks & right_toks) / max(1, len(left_toks | right_toks))
            if overlap >= 0.25 and len(right_toks - left_toks) >= 1:
                return [self.make_link(
                    session_id, clip, left_id, right_id, left_text, right_text, "elaboration", "",
                    "implicit", "low", cross_segment, cross_turn, f"implicit_elaboration_overlap:{overlap:.2f}",
                )]
            left_is_question = left_text.endswith("?") or bool(re.search(r"\b(what|who|where|when|why|how|do you|did you)\b", left_text.lower()))
            right_is_question = right_text.endswith("?") or bool(re.search(r"\b(what|who|where|when|why|how|do you|did you)\b", right_text.lower()))
            if (not left_is_question) and (not right_is_question) and overlap > 0 and overlap < 0.25 and len(right_toks) >= 3:
                return [self.make_link(
                    session_id, clip, left_id, right_id, left_text, right_text, "expansion", "",
                    "implicit", "low", cross_segment, cross_turn, f"implicit_expansion_shared_entity:{overlap:.2f}",
                )]
        return []

    def make_link(self, session_id, clip, left_id, right_id, left_text, right_text, rel, cue, realization, conf, cross_segment, cross_turn, evidence) -> dict:
        cue_in_right = bool(cue) and cue.lower() in right_text.lower()
        arg1_id, arg2_id, arg1_text, arg2_text, role1, role2 = assign_roles(
            rel, left_id, right_id, left_text, right_text, cue_in_right
        )
        return {
            "link_id": "",
            "claim_session_id": session_id,
            "anchor_id": clip.get("anchor_id", ""),
            "clip_id": clip.get("clip_id", ""),
            "arg1_id": arg1_id,
            "arg2_id": arg2_id,
            "arg1_text": arg1_text,
            "arg2_text": arg2_text,
            "relation_type": rel,
            "arg1_role": role1,
            "arg2_role": role2,
            "rel_domain": "semantic",
            "realization": realization,
            "connective_or_cue": cue,
            "evidence": evidence,
            "confidence": conf,
            "cross_segment": "yes" if cross_segment else "no",
            "cross_turn": "yes" if cross_turn else "no",
            "review_required": "yes" if conf != "high" else "no",
            "annotation_version": VERSION,
            "source_rule": "A.3",
        }


DR_FIELDS = [
    "link_id", "claim_session_id", "anchor_id", "clip_id", "arg1_id", "arg2_id",
    "arg1_text", "arg2_text", "relation_type", "arg1_role", "arg2_role", "rel_domain",
    "realization", "connective_or_cue", "evidence", "confidence", "cross_segment",
    "cross_turn", "review_required", "annotation_version", "source_rule",
]
Q_FIELDS = [
    "question_id", "claim_session_id", "unit_id", "anchor_id", "question_text",
    "prior_context", "information_need", "secondary_need", "iso_question_function",
    "judgment_basis", "confidence", "review_required", "evidence", "annotation_version",
]
P_FIELDS = [
    "point_id", "claim_session_id", "anchor_id", "clip_id", "scene_type", "unit_id",
    "point_index", "point_text", "information_status", "antecedent_point_id",
    "evidence", "confidence", "review_required", "annotation_version",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["pilot", "full"], required=True)
    args = parser.parse_args()
    sessions = set(PILOT_SESSIONS) if args.mode == "pilot" else None
    annotator = Annotator(sessions)
    result = annotator.run()
    if args.mode == "pilot":
        out_dir = OUT_ROOT / "05_pilot_annotation"
    else:
        out_dir = OUT_ROOT / "06_annotations" / "auto_preannotation"
    write_csv(out_dir / "DOLOS_ISO_drlinks_v1_2.csv", result["drlinks"], DR_FIELDS)
    write_csv(out_dir / "DOLOS_ISO_question_needs_v1_2.csv", result["questions"], Q_FIELDS)
    write_csv(out_dir / "DOLOS_ISO_information_points_v1_2.csv", result["points"], P_FIELDS)
    (out_dir / "exception_log_v1_2.json").write_text(
        json.dumps(result["exceptions"], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary = {
        "mode": args.mode,
        "version": VERSION,
        "sessions": sorted(annotator.selected_sessions()),
        "drlink_count": len(result["drlinks"]),
        "question_count": len(result["questions"]),
        "information_point_count": len(result["points"]),
        "exception_count": len(result["exceptions"]),
    }
    (out_dir / "run_summary_v1_2.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
