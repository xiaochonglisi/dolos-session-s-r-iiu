from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
WORK = ROOT / "work"

MAP_FILE = OUT / "DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv"
TURN_FILE = OUT / "DOLOS_claim_session_turns_v10_team_qa_enriched.csv"


def clean(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).replace("\u200b", " ").replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip().strip('"')


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def split_functional_segments(text: str) -> list[str]:
    text = clean(text)
    if not text:
        return []
    text = re.sub(r"^[-–—]\s*", "", text)
    parts = re.split(r"\s+[-–—]\s+|(?<=[?!])\s+(?=[A-Z\"'])", text)
    return [clean(part) for part in parts if clean(part)]


WH = r"(?:who|what|where|when|why|how|which|whose)"
AUX = r"(?:is|are|am|was|were|do|does|did|have|has|had|can|could|would|will|shall|should|may|might|must)"


def is_question(text: str) -> bool:
    low = clean(text).lower()
    if not low:
        return False
    # A question mark inside a title or quotation does not necessarily make
    # the whole functional segment a question.
    if low.rstrip('"\' ').endswith("?"):
        return True
    if re.match(rf"^{AUX}\b", low):
        return True
    if re.match(r"^(?:where|when|why|how)\s+(?:is|are|was|were|do|does|did|have|has|had|can|could|would|will|should)\b", low):
        return True
    if re.match(r"^how\s+(?:long|old|many|much|far)\s+(?:is|are|was|were|do|does|did|have|has|had|can|could|would|will)\b", low):
        return True
    if re.match(r"^(?:who|what|which|whose)\b", low) and not re.match(
        r"^(?:who|what|which|whose)\s+(?:i|we|he|she|they|it)\s+(?:am|are|is|was|were|did|do|have|had)\b",
        low,
    ):
        return True
    if re.match(r"^(?:tell|explain|describe)\b", low):
        return True
    return False


def classify_question(text: str) -> tuple[str, str]:
    low = clean(text).lower()
    if re.search(r"\b(?:read|bring|show|perform|do)\b", low) and re.match(
        r"^(?:can|could|would|will)\s+(?:you|we)\b", low
    ):
        return "Request", "medium"
    if re.match(r"^(?:tell|explain|describe)\b", low):
        return "SetQuestion", "high"
    if " or " in low and ("?" in low or re.match(rf"^(?:{AUX}|{WH})\b", low)):
        return "ChoiceQuestion", "high"
    if re.search(r"\b(?:right|correct)\s*\?$", low) or re.search(
        r",\s*(?:isn't|aren't|wasn't|weren't|don't|doesn't|didn't|haven't|hasn't|won't|wouldn't|can't|couldn't)\s+(?:you|he|she|it|they|we)\s*\?$",
        low,
    ) or (low.startswith("so ") and "?" in low):
        return "CheckQuestion", "high"
    if re.search(rf"\b{WH}\b", low):
        return "SetQuestion", "high"
    if re.match(rf"^{AUX}\b", low):
        return "PropositionalQuestion", "high"
    return "Question", "medium"


UNCERTAIN = re.compile(
    r"\b(?:maybe|perhaps|probably|possibly|i think|i guess|i suppose|not sure|might|could be|seem(?:s|ed)?|apparently)\b",
    re.I,
)
CERTAIN = re.compile(r"\b(?:definitely|certainly|absolutely|for sure|no doubt|i am certain|i'm certain)\b", re.I)
YES = re.compile(r"^(?:yes|yeah|yep|correct|right|exactly|absolutely|definitely|i did|i do|i was|i am|it is|that's right)\b", re.I)
NO = re.compile(r"^(?:no|nope|not at all|i didn't|i don't|i wasn't|i'm not|it isn't|that's not)\b", re.I)


def certainty(text: str) -> str:
    if UNCERTAIN.search(text):
        return "uncertain"
    if CERTAIN.search(text):
        return "certain"
    return ""


def classify_response(text: str, clip_role: str, stimulus_function: str) -> tuple[str, str]:
    text = clean(text)
    low = text.lower()
    if is_question(text):
        return classify_question(text)
    if clip_role == "opening_claim":
        return "Inform", "high"
    if re.search(r"\b(?:actually|in fact)\b", low) and (NO.search(text) or "not " in low):
        return "Correction", "medium"
    if re.match(r"^(?:i agree|agreed|exactly|that's true|that is true)\b", low):
        return "Agreement", "high"
    if re.match(r"^(?:i disagree|i don't agree|that's not true|that is not true)\b", low):
        return "Disagreement", "high"
    if stimulus_function in {"CheckQuestion", "PropositionalQuestion"}:
        if YES.search(text):
            return "Confirm", "high"
        if NO.search(text):
            return "Disconfirm", "high"
        return "Answer", "medium"
    if stimulus_function in {"SetQuestion", "ChoiceQuestion", "Question"}:
        return "Answer", "high"
    if stimulus_function == "Request":
        if YES.search(text) or re.match(r"^(?:sure|okay|ok)\b", low):
            return "AcceptRequest", "medium"
        if NO.search(text) or re.search(r"\b(?:can't|cannot|won't)\b", low):
            return "DeclineRequest", "medium"
        return "AddressRequest", "low"
    return "Inform", "medium"


def secondary_acts(text: str) -> list[tuple[str, str, str]]:
    low = clean(text).lower()
    acts = []
    if re.search(r"\b(?:i don't know|i do not know|no idea|can't remember|cannot remember)\b", low):
        acts.append(("AutoFeedback", "ExecNegativeAutoFeedback", "medium"))
    if re.match(r"^(?:well|um+|uh+|er+|let me see|let's see)\b", low):
        acts.append(("TimeManagement", "Stalling", "medium"))
    if re.search(r"\b(?:i mean|rather|sorry,? not)\b", low):
        acts.append(("OwnCommunicationManagement", "SelfCorrection", "low"))
    return acts


def same_person(a: str, b: str) -> bool:
    a = re.sub(r"[^a-z0-9]", "", clean(a).lower())
    b = re.sub(r"[^a-z0-9]", "", clean(b).lower())
    return bool(a and b and (a == b or a in b or b in a))


def main() -> None:
    mapping = pd.read_csv(MAP_FILE).fillna("")
    turns = pd.read_csv(TURN_FILE).fillna("")
    turns_by_session = {
        sid: group.sort_values(["start_sec_youtube", "turn_index"]).to_dict("records")
        for sid, group in turns.groupby("claim_session_id", sort=False)
    }

    units: list[dict] = []
    acts: list[dict] = []
    links: list[dict] = []
    clips: list[dict] = []
    review: list[dict] = []
    used_unit_ids: Counter = Counter()

    def new_unit_id(anchor_id: str, role: str) -> str:
        key = f"{anchor_id}_{role}"
        used_unit_ids[key] += 1
        return f"{key}_{used_unit_ids[key]:02d}"

    for _, clip in mapping.iterrows():
        anchor_id = clean(clip["anchor_id"])
        clip_id = clean(clip["clip_id"])
        participant = clean(clip["participant"])
        session_id = clean(clip["v9_claim_session_id"])
        clip_role = clean(clip["clip_text_role"])
        episode = clean(clip["actual_episode_code"])
        expected_team = clean(clip["expected_questioning_team"])
        clip_start = float(clip["clip_start_sec"]) if clip["clip_start_sec"] != "" else None
        clip_end = float(clip["clip_end_sec"]) if clip["clip_end_sec"] != "" else None
        session_turns = turns_by_session.get(session_id, [])

        overlapping = []
        for turn in session_turns:
            overlap_ids = {x for x in clean(turn["overlapping_clip_ids"]).split(";") if x}
            if clip_id in overlap_ids:
                overlapping.append(turn)

        response_segments = []
        embedded_questions = []
        mixed_subtitle = False
        for turn in overlapping:
            parts = split_functional_segments(turn["text"])
            if len(parts) > 1 and any(is_question(x) for x in parts) and any(not is_question(x) for x in parts):
                mixed_subtitle = True
            duration = max(float(turn["end_sec_youtube"]) - float(turn["start_sec_youtube"]), 0.001)
            weights = [max(len(part), 1) for part in parts] or [1]
            total_weight = sum(weights)
            cursor = float(turn["start_sec_youtube"])
            for part, weight in zip(parts, weights):
                part_end = cursor + duration * weight / total_weight
                item = {
                    "text": part,
                    "start": round(cursor, 3),
                    "end": round(part_end, 3),
                    "turn": turn,
                }
                if is_question(part):
                    embedded_questions.append(item)
                elif same_person(turn["speaker_v10"], participant) or same_person(turn["speaker"], participant) or clean(turn["role"]) in {
                    "opening_claim",
                    "clip_protagonist_response_or_statement",
                }:
                    response_segments.append(item)
                cursor = part_end

        has_target_opening_turn = any(
            clean(turn.get("role", "")) == "opening_claim"
            and (
                same_person(turn.get("speaker_v10", ""), participant)
                or same_person(turn.get("speaker", ""), participant)
            )
            for turn in overlapping
        )
        effective_clip_role = (
            "opening_claim"
            if clip_role == "opening_claim" and has_target_opening_turn and not embedded_questions
            else ("answer_to_prior_question" if embedded_questions else clip_role)
        )

        response_source = "v10_overlapping_target_turn"
        if not response_segments and clean(clip["clip_text"]):
            response_segments = [{
                "text": clean(clip["clip_text"]),
                "start": clip_start,
                "end": clip_end,
                "turn": {},
            }]
            response_source = "clip_text_fallback"

        first_response_start = min((x["start"] for x in response_segments if x["start"] is not None), default=clip_start)
        question_candidates = list(embedded_questions)
        if first_response_start is not None:
            for turn in session_turns:
                turn_start = float(turn["start_sec_youtube"])
                turn_end = float(turn["end_sec_youtube"])
                if turn_start > first_response_start + 0.25 or turn_end < first_response_start - 60:
                    continue
                for part in split_functional_segments(turn["text"]):
                    if not is_question(part):
                        continue
                    if same_person(turn["speaker_v10"], participant) and clean(turn["role"]) not in {
                        "question_candidate",
                    }:
                        continue
                    question_candidates.append({"text": part, "start": turn_start, "end": turn_end, "turn": turn})

        unique_candidates = {}
        for candidate in question_candidates:
            key = (round(float(candidate["start"]), 3), clean(candidate["text"]).lower())
            unique_candidates[key] = candidate
        question_candidates = sorted(unique_candidates.values(), key=lambda x: (x["end"], x["start"]))
        prior_candidates = [
            x for x in question_candidates
            if first_response_start is None or float(x["start"]) <= first_response_start + 0.25
        ]

        stimulus = prior_candidates[-1] if prior_candidates and effective_clip_role != "opening_claim" else None
        close_candidates = []
        if stimulus:
            close_candidates = [x for x in prior_candidates if float(stimulus["end"]) - float(x["end"]) <= 5]

        if effective_clip_role == "opening_claim":
            stimulus_status = "no_applicable_external_stimulus"
        elif stimulus and len(close_candidates) > 1:
            stimulus_status = "ambiguous_multiple_candidates"
        elif stimulus:
            stimulus_status = "identified"
        else:
            stimulus_status = "unknown_unrecoverable"

        stimulus_unit_id = ""
        stimulus_act_id = ""
        stimulus_function = ""
        stimulus_text = ""
        if stimulus:
            stimulus_text = clean(stimulus["text"])
            stimulus_function, stimulus_confidence = classify_question(stimulus_text)
            stimulus_unit_id = new_unit_id(anchor_id, "S")
            stimulus_act_id = f"DA_{stimulus_unit_id}_01"
            turn = stimulus.get("turn", {})
            stimulus_speaker = clean(turn.get("speaker_v10", "")) or clean(turn.get("speaker", "")) or expected_team or "OTHER_UNKNOWN"
            if same_person(stimulus_speaker, participant):
                stimulus_speaker = expected_team or "OTHER_UNKNOWN"
                stimulus_confidence = "low"
            units.append({
                "unit_id": stimulus_unit_id,
                "anchor_id": anchor_id,
                "clip_id": clip_id,
                "claim_session_id": session_id,
                "unit_role": "stimulus",
                "start_sec_youtube": stimulus["start"],
                "end_sec_youtube": stimulus["end"],
                "speaker": stimulus_speaker,
                "addressee": participant,
                "text": stimulus_text,
                "source": "v10_session_turn",
                "segmentation_confidence": "medium" if mixed_subtitle else "high",
            })
            acts.append({
                "dialogue_act_id": stimulus_act_id,
                "unit_id": stimulus_unit_id,
                "anchor_id": anchor_id,
                "clip_id": clip_id,
                "dimension": "Task",
                "communicative_function": stimulus_function,
                "certainty": "",
                "conditionality": "",
                "sentiment": "",
                "annotation_confidence": stimulus_confidence,
                "annotation_basis": "rule_based_from_v10_session_context",
                "is_primary_clip_response": "no",
            })

        response_unit_ids = []
        response_act_ids = []
        response_functions = []
        response_texts = []
        response_confidences = []
        linked_antecedent_ids = set()
        for segment in response_segments:
            text = clean(segment["text"])
            if not text:
                continue
            unit_id = new_unit_id(anchor_id, "R")
            response_unit_ids.append(unit_id)
            response_texts.append(text)
            units.append({
                "unit_id": unit_id,
                "anchor_id": anchor_id,
                "clip_id": clip_id,
                "claim_session_id": session_id,
                "unit_role": "response",
                "start_sec_youtube": segment["start"],
                "end_sec_youtube": segment["end"],
                "speaker": participant,
                "addressee": expected_team or "PANEL",
                "text": text,
                "source": response_source,
                "segmentation_confidence": "low" if response_source == "clip_text_fallback" else ("medium" if mixed_subtitle else "high"),
            })
            function, function_confidence = classify_response(text, effective_clip_role, stimulus_function)
            if response_source == "clip_text_fallback" or not session_id:
                function_confidence = "low"
            act_id = f"DA_{unit_id}_01"
            response_act_ids.append(act_id)
            response_functions.append(function)
            response_confidences.append(function_confidence)
            acts.append({
                "dialogue_act_id": act_id,
                "unit_id": unit_id,
                "anchor_id": anchor_id,
                "clip_id": clip_id,
                "dimension": "Task",
                "communicative_function": function,
                "certainty": certainty(text),
                "conditionality": "",
                "sentiment": "",
                "annotation_confidence": function_confidence,
                "annotation_basis": "rule_based_from_v10_session_context",
                "is_primary_clip_response": "yes",
            })
            if stimulus_act_id and function in {
                "Answer", "Confirm", "Disconfirm", "Agreement", "Disagreement", "Correction",
                "AcceptRequest", "DeclineRequest", "AddressRequest",
            }:
                links.append({
                    "link_id": f"FD_{len(links)+1:06d}",
                    "anchor_id": anchor_id,
                    "clip_id": clip_id,
                    "dependent_dialogue_act_id": act_id,
                    "antecedent_dialogue_act_id": stimulus_act_id,
                    "relation_type": "functionalDependence",
                    "relation_confidence": "medium" if stimulus_status == "ambiguous_multiple_candidates" else "high",
                    "relation_basis": "nearest_semantically_question_like_v10_session_unit_before_response",
                })
                linked_antecedent_ids.add(stimulus_act_id)
            for dimension, secondary_function, secondary_confidence in secondary_acts(text):
                secondary_id = f"DA_{unit_id}_{len([a for a in acts if a['unit_id'] == unit_id])+1:02d}"
                acts.append({
                    "dialogue_act_id": secondary_id,
                    "unit_id": unit_id,
                    "anchor_id": anchor_id,
                    "clip_id": clip_id,
                    "dimension": dimension,
                    "communicative_function": secondary_function,
                    "certainty": "",
                    "conditionality": "",
                    "sentiment": "",
                    "annotation_confidence": secondary_confidence,
                    "annotation_basis": "rule_based_multidimensional_candidate",
                    "is_primary_clip_response": "yes",
                })
                if stimulus_act_id and dimension == "AutoFeedback":
                    links.append({
                        "link_id": f"FB_{len(links)+1:06d}",
                        "anchor_id": anchor_id,
                        "clip_id": clip_id,
                        "dependent_dialogue_act_id": secondary_id,
                        "antecedent_dialogue_act_id": stimulus_act_id,
                        "relation_type": "feedbackDependence",
                        "relation_confidence": "medium",
                        "relation_basis": "rule_based_negative_execution_feedback_candidate",
                    })

        reasons = []
        if not session_id:
            reasons.append("clip_not_mapped_to_v10_claim_session")
        if not response_segments:
            reasons.append("response_text_not_recovered")
        if response_source == "clip_text_fallback":
            reasons.append("response_uses_unsegmented_clip_text_fallback")
        if stimulus_status == "unknown_unrecoverable" and effective_clip_role == "answer_to_prior_question":
            reasons.append("expected_stimulus_not_recovered")
        if stimulus_status == "ambiguous_multiple_candidates":
            reasons.append("multiple_close_stimulus_candidates")
        if mixed_subtitle:
            reasons.append("mixed_speaker_subtitle_split_by_rule")
        if effective_clip_role != clip_role:
            reasons.append("v10_clip_text_role_reinterpreted_from_timed_turns")
        if any(x == "low" for x in response_confidences):
            reasons.append("low_response_function_confidence")
        if any(a[0] == "AutoFeedback" or a[0] == "OwnCommunicationManagement" for text in response_texts for a in secondary_acts(text)):
            reasons.append("multidimensional_candidate_requires_review")

        overall_confidence = "high"
        if reasons or stimulus_status == "ambiguous_multiple_candidates":
            overall_confidence = "medium"
        if not session_id or not response_segments or (effective_clip_role == "answer_to_prior_question" and not stimulus):
            overall_confidence = "low"

        clips.append({
            "anchor_id": anchor_id,
            "clip_id": clip_id,
            "youtube_id": clean(clip["youtube_id"]),
            "actual_episode_code": episode,
            "claim_session_id": session_id,
            "target_person": participant,
            "clip_start_sec": clip_start if clip_start is not None else "",
            "clip_end_sec": clip_end if clip_end is not None else "",
            "clip_text_role_v10": clip_role,
            "clip_text_role_effective": effective_clip_role,
            "stimulus_status": stimulus_status,
            "stimulus_unit_ids": stimulus_unit_id,
            "stimulus_text": stimulus_text,
            "stimulus_functions": stimulus_function,
            "response_unit_ids": ";".join(response_unit_ids),
            "response_text": " | ".join(response_texts),
            "response_functions": ";".join(response_functions),
            "response_certainty_values": ";".join(certainty(x) or "unmarked" for x in response_texts),
            "functional_dependence_antecedent_ids": ";".join(sorted(linked_antecedent_ids)),
            "annotation_confidence": overall_confidence,
            "review_required": "yes" if reasons else "no",
            "review_reasons": ";".join(sorted(set(reasons))),
            "annotation_version": "DOLOS_ISO24617_2_PROFILE_v1.1_auto_v1",
        })
        if reasons:
            priority = "A" if overall_confidence == "low" else "B"
            review.append({
                "priority": priority,
                "anchor_id": anchor_id,
                "clip_id": clip_id,
                "claim_session_id": session_id,
                "target_person": participant,
                "review_reasons": ";".join(sorted(set(reasons))),
                "stimulus_text_candidate": stimulus_text,
                "response_text_candidate": " | ".join(response_texts),
                "current_stimulus_function": stimulus_function,
                "current_response_functions": ";".join(response_functions),
                "recommended_review": "check v10 timed turns and original clip; revise units/acts/links, not source v10",
                "review_status": "pending",
            })

    write_csv(OUT / "DOLOS_ISO_clip_annotations_v1.csv", clips)
    write_csv(OUT / "DOLOS_ISO_functional_segments_v1.csv", units)
    write_csv(OUT / "DOLOS_ISO_dialogue_acts_v1.csv", acts)
    write_csv(OUT / "DOLOS_ISO_dependence_links_v1.csv", links)
    write_csv(OUT / "DOLOS_ISO_review_queue_v1.csv", sorted(review, key=lambda x: (x["priority"], x["anchor_id"])))

    summary = {
        "clip_rows": len(clips),
        "unique_anchor_ids": len({x["anchor_id"] for x in clips}),
        "unique_clip_ids": len({x["clip_id"] for x in clips}),
        "functional_segments": len(units),
        "dialogue_acts": len(acts),
        "dependence_links": len(links),
        "review_queue": len(review),
        "confidence_counts": dict(Counter(x["annotation_confidence"] for x in clips)),
        "stimulus_status_counts": dict(Counter(x["stimulus_status"] for x in clips)),
        "primary_response_function_counts": dict(Counter(f for x in clips for f in x["response_functions"].split(";") if f)),
        "review_reason_counts": dict(Counter(r for x in clips for r in x["review_reasons"].split(";") if r)),
        "source_files": [str(MAP_FILE), str(TURN_FILE)],
        "old_iiu_sr_used_as_labels": False,
        "truth_lie_used": False,
        "automatic_baseline_not_gold": True,
        "annotation_method_file": str(OUT / "DOLOS_ISO24617_ANNOTATION_METHOD_v1.md"),
        "annotation_profile_file": str(OUT / "DOLOS_ISO24617_2_PROFILE_v1_1.md"),
        "generator_script": str(Path(__file__).resolve()),
    }
    (WORK / "iso24617_clip_annotation_checkpoint_v1.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
