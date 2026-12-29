from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
WORK = ROOT / "work"

LEGACY_DATA = Path(r"C:\Users\HRH\Desktop\实验\数据")
LEGACY_QA = Path(r"C:\Users\HRH\Desktop\实验\研究项目\clip_context_and_session_qa")
IIU_ROOT = Path(r"C:\Users\HRH\Desktop\实验\研究项目\IIU\dolos_iiu_release_v1")
SR_ROOT = Path(r"C:\Users\HRH\Desktop\实验\研究项目\dolos_win\cdom_iiu_pavf_v1\external_text_knowledge_transfer_v1\v5\results\event_teacher_sidecar_v1")
DOLOS_WIN = Path(r"C:\Users\HRH\Desktop\dolos_win")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    if fields is None:
        fields = list(rows[0]) if rows else ["no_differences"]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def num(value, default=None):
    try:
        if value is None or value == "" or pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def norm_text(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(value or "").lower().replace("’", "'")))


def token_set(value: str) -> set[str]:
    return set(norm_text(value).split())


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


def unique(values) -> str:
    result = []
    for value in values:
        for part in str(value or "").split(";"):
            part = part.strip()
            if part and part not in result and part.lower() != "nan":
                result.append(part)
    return ";".join(result)


def parse_legacy_session_ids(value: str) -> list[str]:
    return re.findall(r"SESS_\d+", str(value or ""))


def old_topic_key(row: dict) -> tuple[str, str, str, str]:
    def clean(value):
        if value is None or pd.isna(value):
            return ""
        text = str(value).strip()
        return text[:-2] if text.endswith(".0") else text
    return clean(row.get("集数")), clean(row.get("主角")), clean(row.get("真假")), clean(row.get("话题"))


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


def main() -> None:
    # New authoritative assets.
    v10_sessions = pd.read_csv(OUTPUTS / "DOLOS_claim_sessions_v10_team_qa_enriched.csv", dtype=str).fillna("")
    v10_turns = pd.read_csv(OUTPUTS / "DOLOS_claim_session_turns_v10_team_qa_enriched.csv", dtype=str).fillna("")
    v10_clips = pd.read_csv(OUTPUTS / "DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv", dtype=str).fillna("")
    v10_clips = v10_clips.drop_duplicates("clip_id", keep="first")
    v10_clip = v10_clips.set_index("clip_id").to_dict("index")
    v10_session = v10_sessions.set_index("claim_session_id").to_dict("index")
    turns_by_v10 = defaultdict(list)
    for row in v10_turns.to_dict("records"):
        turns_by_v10[row["claim_session_id"]].append(row)

    # Legacy Session assets.
    private = pd.read_csv(LEGACY_QA / "private_task_mapping.csv", dtype=str).fillna("")
    old_topics = pd.read_csv(LEGACY_DATA / "按话题拆开的session.csv", dtype=str).fillna("")
    old_text = pd.read_csv(LEGACY_DATA / "按话题拆开的session文本.csv", dtype=str).fillna("")
    private_clip = private.set_index("clip_id").to_dict("index")

    old_topic_records = []
    old_session_to_topics = defaultdict(list)
    for index, row in enumerate(old_topics.to_dict("records"), 1):
        topic_id = f"LEGACY_TOPIC_{index:04d}"
        session_ids = parse_legacy_session_ids(row.get("原session", ""))
        record = {**row, "legacy_topic_id": topic_id, "legacy_session_ids": ";".join(session_ids)}
        old_topic_records.append(record)
        for sid in session_ids:
            old_session_to_topics[sid].append(topic_id)

    text_by_topic_key = defaultdict(list)
    for row in old_text.to_dict("records"):
        text_by_topic_key[old_topic_key(row)].append(row)

    # Parse historical LLM outputs without modifying them.
    llm_by_session = {}
    for path in sorted((LEGACY_QA / "session_qa_batch_v1").glob("SESS_*.json")):
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
        output = obj.get("output") or {}
        llm_by_session[path.stem] = {
            "legacy_llm_semantic_id": output.get("session_id", ""),
            "legacy_llm_protagonist": output.get("protagonist", ""),
            "legacy_llm_claim_count": len(output.get("claims") or []),
            "legacy_llm_qa_count": len(output.get("qa") or []),
            "legacy_llm_clip_count": len(output.get("clips") or []),
            "legacy_llm_claim_text": " ".join((item.get("reconstructed") or item.get("raw") or "") for item in output.get("claims") or []),
            "legacy_llm_question_text": " || ".join((item.get("question_text") or item.get("question_raw") or "") for item in output.get("qa") or []),
        }

    # Common 1,479 clips in the formal legacy release.
    common_clip_ids = sorted(set(private["clip_id"]) & set(v10_clip))
    old_session_to_clips = defaultdict(list)
    for row in private.to_dict("records"):
        old_session_to_clips[row["session_id"]].append(row["clip_id"])

    old_crosswalk = []
    old_session_to_v10_ids = {}
    for old_sid, clip_ids in sorted(old_session_to_clips.items()):
        mapped_ids = [v10_clip[cid].get("v9_claim_session_id", "") for cid in clip_ids if cid in v10_clip and v10_clip[cid].get("v9_claim_session_id", "")]
        mapped_unique = unique(mapped_ids)
        ids = mapped_unique.split(";") if mapped_unique else []
        unmapped = sum(not v10_clip.get(cid, {}).get("v9_claim_session_id", "") for cid in clip_ids)
        if not ids:
            change = "all_clips_unmapped_in_v10"
        elif len(ids) > 1:
            change = "legacy_session_split_across_v10_claim_sessions"
        elif unmapped:
            change = "one_v10_session_with_some_unmapped_clips"
        else:
            change = "one_v10_claim_session"
        old_session_to_v10_ids[old_sid] = ids
        old_crosswalk.append(
            {
                "legacy_session_id": old_sid,
                "legacy_topic_ids": ";".join(old_session_to_topics.get(old_sid, [])),
                "legacy_clip_count": len(clip_ids),
                "v10_claim_session_ids": mapped_unique,
                "v10_session_count": len(ids),
                "unmapped_clip_count": unmapped,
                "change_type": change,
                **llm_by_session.get(old_sid, {}),
            }
        )

    v10_to_old_sessions = defaultdict(set)
    v10_to_iiu_sessions = defaultdict(set)
    for cid in common_clip_ids:
        new_sid = v10_clip[cid].get("v9_claim_session_id", "")
        if new_sid:
            v10_to_old_sessions[new_sid].add(private_clip[cid]["session_id"])

    new_crosswalk = []
    for sid, old_ids in sorted(v10_to_old_sessions.items()):
        new_crosswalk.append(
            {
                "v10_claim_session_id": sid,
                "youtube_id": v10_session[sid].get("youtube_id", ""),
                "actual_episode_code": v10_session[sid].get("actual_episode_code", ""),
                "claim_owner": v10_session[sid].get("claim_owner", ""),
                "wiki_round": v10_session[sid].get("wiki_round", ""),
                "wiki_claim_text": v10_session[sid].get("wiki_claim_text", ""),
                "legacy_session_ids": ";".join(sorted(old_ids)),
                "legacy_session_count": len(old_ids),
                "change_type": "v10_merges_multiple_legacy_sessions" if len(old_ids) > 1 else "one_legacy_session",
            }
        )

    new_old_count = {row["v10_claim_session_id"]: int(row["legacy_session_count"]) for row in new_crosswalk}
    old_new_count = {row["legacy_session_id"]: int(row["v10_session_count"]) for row in old_crosswalk}

    clip_differences = []
    for cid in common_clip_ids:
        old = private_clip[cid]
        new = v10_clip[cid]
        old_sid = old["session_id"]
        new_sid = new.get("v9_claim_session_id", "")
        split = old_new_count.get(old_sid, 0) > 1
        merge = bool(new_sid and new_old_count.get(new_sid, 0) > 1)
        if not new_sid:
            change = "clip_unmapped_in_v10"
        elif split and merge:
            change = "legacy_split_and_v10_merge"
        elif split:
            change = "legacy_session_split"
        elif merge:
            change = "v10_merges_legacy_sessions"
        else:
            change = "stable_one_to_one_grouping"
        if change == "stable_one_to_one_grouping":
            continue
        clip_differences.append(
            {
                "clip_id": cid,
                "youtube_id": old["source_video_id"],
                "participant": old["participant"],
                "clip_start_sec": old["episode_start_sec"],
                "clip_end_sec": old["episode_end_sec"],
                "legacy_session_id": old_sid,
                "legacy_topic_ids": ";".join(old_session_to_topics.get(old_sid, [])),
                "v10_claim_session_id": new_sid,
                "v10_claim_owner": new.get("claim_owner", ""),
                "v10_wiki_round": v10_session.get(new_sid, {}).get("wiki_round", ""),
                "v10_wiki_claim_text": new.get("wiki_claim_text_v9", ""),
                "change_type": change,
                "legacy_session_v10_count": old_new_count.get(old_sid, 0),
                "v10_legacy_session_count": new_old_count.get(new_sid, 0) if new_sid else 0,
                "assistant_action": "review_session_membership_only; no automatic correction applied",
            }
        )

    # Topic-level boundary and transcript comparison.
    topic_differences = []
    for record in old_topic_records:
        legacy_ids = record["legacy_session_ids"].split(";") if record["legacy_session_ids"] else []
        clip_ids = unique(cid for sid in legacy_ids for cid in old_session_to_clips.get(sid, [])).split(";")
        clip_ids = [cid for cid in clip_ids if cid]
        new_ids = unique(v10_clip.get(cid, {}).get("v9_claim_session_id", "") for cid in clip_ids)
        new_id_list = new_ids.split(";") if new_ids else []
        videos = unique(private_clip[cid]["source_video_id"] for cid in clip_ids if cid in private_clip)
        if not new_id_list:
            structure_change = "legacy_topic_unmapped_in_v10"
        elif len(new_id_list) > 1:
            structure_change = "legacy_topic_split_across_v10_sessions"
        else:
            structure_change = "legacy_topic_maps_one_v10_session"

        old_start, old_end = num(record.get("开头秒")), num(record.get("结束秒"))
        new_start = new_end = None
        boundary = "boundary_not_comparable"
        old_coverage = new_coverage = None
        text_change = "not_compared"
        legacy_text = " ".join(row.get("文本", "") for row in text_by_topic_key.get(old_topic_key(record), []))
        new_text = ""
        if len(new_id_list) == 1 and new_id_list[0] in v10_session:
            ns = v10_session[new_id_list[0]]
            new_start = num(ns.get("claim_anchor_start_sec_youtube"))
            if new_start is None:
                session_turns = turns_by_v10.get(new_id_list[0], [])
                new_start = min((num(row.get("start_sec_youtube")) for row in session_turns if num(row.get("start_sec_youtube")) is not None), default=None)
            new_end = num(ns.get("session_end_sec_youtube"))
            boundary = boundary_change(old_start, old_end, new_start, new_end)
            new_text = " ".join(row.get("text", "") for row in turns_by_v10.get(new_id_list[0], []))
            old_tokens, new_tokens = token_set(legacy_text), token_set(new_text)
            overlap = len(old_tokens & new_tokens)
            old_coverage = overlap / len(old_tokens) if old_tokens else None
            new_coverage = overlap / len(new_tokens) if new_tokens else None
            if old_coverage is None:
                text_change = "legacy_text_missing"
            elif old_coverage < 0.60:
                text_change = "substantial_legacy_text_not_found_in_v10"
            elif old_coverage < 0.85:
                text_change = "partial_legacy_text_coverage"
            elif new_coverage is not None and new_coverage < 0.75:
                text_change = "v10_adds_substantial_context"
            else:
                text_change = "text_substantially_overlaps"

        if structure_change == "legacy_topic_maps_one_v10_session" and boundary == "approximately_same_within_5s" and text_change == "text_substantially_overlaps":
            continue
        topic_differences.append(
            {
                "legacy_topic_id": record["legacy_topic_id"],
                "legacy_episode": record.get("集数", ""),
                "legacy_protagonist": record.get("主角", ""),
                "legacy_topic": record.get("话题", ""),
                "legacy_session_ids": record["legacy_session_ids"],
                "legacy_clip_count": len(clip_ids),
                "source_video_ids": videos,
                "v10_claim_session_ids": new_ids,
                "v10_session_count": len(new_id_list),
                "structure_change": structure_change,
                "legacy_start_sec": old_start,
                "legacy_end_sec": old_end,
                "v10_start_sec": new_start,
                "v10_end_sec": new_end,
                "v10_start_minus_legacy_sec": None if old_start is None or new_start is None else round(new_start - old_start, 3),
                "v10_end_minus_legacy_sec": None if old_end is None or new_end is None else round(new_end - old_end, 3),
                "boundary_change": boundary,
                "legacy_token_coverage_in_v10": None if old_coverage is None else round(old_coverage, 4),
                "v10_token_coverage_in_legacy": None if new_coverage is None else round(new_coverage, 4),
                "text_change": text_change,
                "legacy_opening_text": record.get("开头一句", ""),
                "v10_claim_text": " || ".join(v10_session[sid].get("wiki_claim_text", "") for sid in new_id_list if sid in v10_session),
                "assistant_action": "review_structure_boundary_text; no automatic correction applied",
            }
        )

    # Legacy speaker-role discrepancies against exact/near v10 timed turns.
    topic_by_id = {row["legacy_topic_id"]: row for row in old_topic_records}
    topic_videos = {}
    topic_new_ids = {}
    for row in topic_differences:
        topic_videos[row["legacy_topic_id"]] = row["source_video_ids"]
        topic_new_ids[row["legacy_topic_id"]] = row["v10_claim_session_ids"]
    # Also populate unchanged topic mappings for speaker audit.
    for record in old_topic_records:
        tid = record["legacy_topic_id"]
        if tid in topic_videos:
            continue
        legacy_ids = record["legacy_session_ids"].split(";") if record["legacy_session_ids"] else []
        clip_ids = [cid for sid in legacy_ids for cid in old_session_to_clips.get(sid, [])]
        topic_videos[tid] = unique(private_clip[cid]["source_video_id"] for cid in clip_ids if cid in private_clip)
        topic_new_ids[tid] = unique(v10_clip.get(cid, {}).get("v9_claim_session_id", "") for cid in clip_ids)

    speaker_differences = []
    topic_key_to_ids = defaultdict(list)
    for record in old_topic_records:
        topic_key_to_ids[old_topic_key(record)].append(record["legacy_topic_id"])
    for old_row in old_text.to_dict("records"):
        topic_ids = topic_key_to_ids.get(old_topic_key(old_row), [])
        if len(topic_ids) != 1:
            continue
        tid = topic_ids[0]
        new_ids = [sid for sid in topic_new_ids.get(tid, "").split(";") if sid]
        if len(new_ids) != 1:
            continue
        sid = new_ids[0]
        start, end = num(old_row.get("句开始")), num(old_row.get("句结束"))
        if start is None or end is None:
            continue
        candidates = []
        for turn in turns_by_v10.get(sid, []):
            ts, te = num(turn.get("start_sec_youtube")), num(turn.get("end_sec_youtube"))
            if ts is None or te is None:
                continue
            overlap = max(0.0, min(end, te) - max(start, ts))
            if overlap > 0 or abs(ts - start) <= 2.0:
                candidates.append((similarity(old_row.get("文本", ""), turn.get("text", "")), overlap, turn))
        if not candidates:
            continue
        _, _, turn = max(candidates, key=lambda item: (item[0], item[1]))
        old_role = old_row.get("谁", "")
        protagonist = old_row.get("主角", "")
        new_speaker = turn.get("speaker_v10", "")
        new_basis = turn.get("speaker_basis_v10", "")
        difference = ""
        if old_role == "主角" and new_speaker not in {protagonist, "CLAIM_OWNER_SET", "MULTIPLE_CLIP_PROTAGONISTS"}:
            if new_speaker == "OTHER_UNKNOWN" or new_speaker.startswith("UNKNOWN_MEMBER"):
                difference = "legacy_protagonist_v10_not_individually_confirmed"
            else:
                difference = "legacy_protagonist_v10_assigns_different_speaker"
        elif old_role != "主角" and new_speaker == protagonist:
            difference = "legacy_other_v10_assigns_protagonist"
        if not difference:
            continue
        speaker_differences.append(
            {
                "legacy_topic_id": tid,
                "v10_claim_session_id": sid,
                "start_sec": start,
                "end_sec": end,
                "legacy_protagonist": protagonist,
                "legacy_role": old_role,
                "legacy_text": old_row.get("文本", ""),
                "v10_speaker": new_speaker,
                "v10_speaker_team": turn.get("speaker_team_v10", ""),
                "v10_speaker_basis": new_basis,
                "v10_text": turn.get("text", ""),
                "difference_type": difference,
                "assistant_action": "speaker attribution review only",
            }
        )

    # IIU impact assessment.
    iiu_clips = read_jsonl(IIU_ROOT / "clips.jsonl")
    iiu_units = read_jsonl(IIU_ROOT / "iiu_units.jsonl")
    questions = read_jsonl(IIU_ROOT / "questions.jsonl")
    iiu_clip_by_id = {row["clip_id"]: row for row in iiu_clips}
    iiu_session_to_clips = defaultdict(list)
    for row in iiu_clips:
        iiu_session_to_clips[row["session_id"]].append(row["clip_id"])
    iiu_session_to_v10 = {}
    for old_sid, clip_ids in iiu_session_to_clips.items():
        iiu_session_to_v10[old_sid] = [sid for sid in unique(v10_clip.get(cid, {}).get("v9_claim_session_id", "") for cid in clip_ids).split(";") if sid]
        for sid in iiu_session_to_v10[old_sid]:
            v10_to_iiu_sessions[sid].add(old_sid)

    iiu_crosswalk = []
    for old_sid, clip_ids in sorted(iiu_session_to_clips.items()):
        new_ids = iiu_session_to_v10[old_sid]
        unmapped = sum(not v10_clip.get(cid, {}).get("v9_claim_session_id", "") for cid in clip_ids)
        if not new_ids:
            change = "iiu_session_unmapped"
        elif len(new_ids) > 1:
            change = "iiu_session_split_across_v10_sessions"
        elif unmapped:
            change = "one_v10_session_with_unmapped_clips"
        elif len(v10_to_iiu_sessions[new_ids[0]]) > 1:
            change = "v10_merges_multiple_iiu_sessions"
        else:
            change = "stable_one_to_one"
        iiu_crosswalk.append(
            {
                "legacy_iiu_session_id": old_sid,
                "clip_count": len(clip_ids),
                "v10_claim_session_ids": ";".join(new_ids),
                "v10_session_count": len(new_ids),
                "unmapped_clip_count": unmapped,
                "change_type": change,
                "assistant_action": "review IIU session_id and within-session relations" if change != "stable_one_to_one" else "none",
            }
        )

    iiu_change_by_session = {row["legacy_iiu_session_id"]: row["change_type"] for row in iiu_crosswalk}
    iiu_units_review = []
    for unit in iiu_units:
        change = iiu_change_by_session.get(unit["session_id"], "unknown")
        if change == "stable_one_to_one":
            continue
        iiu_units_review.append(
            {
                "iiu_id": unit["iiu_id"],
                "clip_id": unit["clip_id"],
                "legacy_iiu_session_id": unit["session_id"],
                "v10_claim_session_id": v10_clip.get(unit["clip_id"], {}).get("v9_claim_session_id", ""),
                "legacy_related_question_id": unit.get("related_question_id") or "",
                "legacy_related_unit_id": unit.get("related_unit_id") or "",
                "legacy_relation_to_question": unit.get("relation_to_question") or "",
                "legacy_relation_to_unit": unit.get("relation_to_unit") or "",
                "session_change_type": change,
                "assistant_action": "review session-scoped relation; preserve labels until reviewed",
            }
        )

    question_differences = []
    question_status_counts = Counter()
    for question in questions:
        clip = v10_clip.get(question["clip_id"], {})
        new_question = clip.get("nearest_prior_question_text_v10", "")
        score = similarity(question.get("text", ""), new_question)
        if not clip.get("v9_claim_session_id", ""):
            status = "clip_unmapped_in_v10"
        elif not new_question:
            status = "no_v10_nearest_question"
        elif score >= 0.75:
            status = "strong_text_agreement"
        elif score >= 0.45:
            status = "partial_text_agreement_review"
        else:
            status = "question_text_or_relation_differs"
        question_status_counts[status] += 1
        if status == "strong_text_agreement":
            continue
        question_differences.append(
            {
                "legacy_question_id": question["question_id"],
                "clip_id": question["clip_id"],
                "legacy_iiu_session_id": question["session_id"],
                "v10_claim_session_id": clip.get("v9_claim_session_id", ""),
                "legacy_question_text": question.get("text", ""),
                "v10_nearest_question_text": new_question,
                "v10_question_speaker": clip.get("nearest_prior_question_speaker_v10", ""),
                "v10_question_team": clip.get("nearest_prior_question_team_v10", ""),
                "text_similarity": round(score, 4),
                "difference_type": status,
                "assistant_action": "review question link; no automatic IIU update applied",
            }
        )

    # S-R hashed ID bridge via corrected ASR comparison (hash -> video/time -> original clip).
    asr_bridge = pd.read_csv(DOLOS_WIN / "dolos_episode_asr_comparison_v1.csv", dtype=str).fillna("")
    bridge_by_hash = asr_bridge.set_index("id").to_dict("index")
    clips_by_video = defaultdict(list)
    for cid, row in v10_clip.items():
        clips_by_video[row.get("youtube_id", "")].append((cid, num(row.get("clip_start_sec")), num(row.get("clip_end_sec"))))

    def original_clip_for_hash(hash_id: str) -> str:
        bridge = bridge_by_hash.get(hash_id)
        if bridge:
            video, start, end = bridge.get("video", ""), num(bridge.get("clip_start")), num(bridge.get("clip_end"))
            candidates = []
            if start is not None and end is not None and start < end:
                for cid, cs, ce in clips_by_video.get(video, []):
                    if None in {cs, ce}:
                        continue
                    distance = abs(cs - start) + abs(ce - end)
                    overlap = max(0.0, min(end, ce) - max(start, cs))
                    candidates.append((distance, -overlap, cid))
                if candidates:
                    distance, _, cid = min(candidates)
                    if distance <= 1.0:
                        return cid
            # A small number of rows in this historical CSV have shifted time
            # columns. Use text within the already-known video only.
            query = bridge.get("corrected_asr", "")
            text_candidates = sorted(
                (
                    similarity(query, v10_clip[cid].get("clip_text", "")),
                    cid,
                )
                for cid, _, _ in clips_by_video.get(video, [])
            )
            if text_candidates:
                best_score, best_id = text_candidates[-1]
                second_score = text_candidates[-2][0] if len(text_candidates) > 1 else 0.0
                if best_score >= 0.45 and best_score - second_score >= 0.08:
                    return best_id
        # One sidecar row has no comparison record. A very strong globally
        # unique response-text match is allowed only as an audit bridge.
        query = sr_response_by_hash.get(hash_id, "")
        global_candidates = sorted((similarity(query, row.get("clip_text", "")), cid) for cid, row in v10_clip.items())
        if global_candidates:
            best_score, best_id = global_candidates[-1]
            second_score = global_candidates[-2][0] if len(global_candidates) > 1 else 0.0
            if best_score >= 0.78 and best_score - second_score >= 0.12:
                return best_id
        return ""

    sidecar = read_jsonl(SR_ROOT / "clip_event_sidecar.jsonl")
    sr_response_by_hash = {
        row["clip_id"]: " ".join(
            event.get("clip_response") or ""
            for event in row.get("events") or []
            if event.get("clip_response")
        )
        for row in sidecar
    }
    sr_hash_to_original = {row["clip_id"]: original_clip_for_hash(row["clip_id"]) for row in sidecar}
    sr_session_to_v10 = defaultdict(set)
    sr_session_to_clips = defaultdict(list)
    for row in sidecar:
        original = sr_hash_to_original.get(row["clip_id"], "")
        sr_session_to_clips[row["session_id"]].append(row["clip_id"])
        new_sid = v10_clip.get(original, {}).get("v9_claim_session_id", "")
        if new_sid:
            sr_session_to_v10[row["session_id"]].add(new_sid)
    v10_to_sr_sessions = defaultdict(set)
    for old_sid, new_ids in sr_session_to_v10.items():
        for sid in new_ids:
            v10_to_sr_sessions[sid].add(old_sid)

    sr_differences = []
    for row in sidecar:
        hash_id = row["clip_id"]
        original = sr_hash_to_original.get(hash_id, "")
        clip = v10_clip.get(original, {})
        new_sid = clip.get("v9_claim_session_id", "")
        old_new_count_sr = len(sr_session_to_v10.get(row["session_id"], set()))
        new_old_count_sr = len(v10_to_sr_sessions.get(new_sid, set())) if new_sid else 0
        events = row.get("events") or []
        stimulus_texts = [event.get("stimulus_text") for event in events if event.get("stimulus_text")]
        new_question = clip.get("nearest_prior_question_text_v10", "")
        reasons = []
        if not original:
            reasons.append("hash_not_bridged_to_original_clip")
        elif not new_sid:
            reasons.append("clip_unmapped_in_v10")
        if old_new_count_sr > 1:
            reasons.append("legacy_sr_session_split")
        if new_old_count_sr > 1:
            reasons.append("v10_merges_legacy_sr_sessions")
        if new_question and not stimulus_texts:
            reasons.append("v10_question_available_but_sr_stimulus_missing")
        if not reasons:
            continue
        sr_differences.append(
            {
                "hashed_clip_id": hash_id,
                "original_clip_id": original,
                "legacy_sr_session_id": row["session_id"],
                "v10_claim_session_id": new_sid,
                "legacy_clip_stage": row.get("clip_stage", ""),
                "legacy_stimulus_text": " || ".join(stimulus_texts),
                "v10_nearest_question_text": new_question,
                "v10_question_speaker": clip.get("nearest_prior_question_speaker_v10", ""),
                "difference_types": ";".join(reasons),
                "assistant_action": "review S-R grouping/stimulus; do not overwrite automatically",
            }
        )

    # PECL target-text rows affected by changed IIU Session membership.
    pecl = read_jsonl(DOLOS_WIN / "pecl_v2_target_text_expanded_v3_retry.jsonl")
    pecl_review = []
    for row in pecl:
        original = original_clip_for_hash(row["id"])
        if not original:
            continue
        old_iiu_session = iiu_clip_by_id.get(original, {}).get("session_id", "")
        change = iiu_change_by_session.get(old_iiu_session, "unknown")
        if change == "stable_one_to_one":
            continue
        pecl_review.append(
            {
                "hashed_clip_id": row["id"],
                "original_clip_id": original,
                "legacy_iiu_session_id": old_iiu_session,
                "v10_claim_session_id": v10_clip.get(original, {}).get("v9_claim_session_id", ""),
                "pecl_source": row.get("e_source", ""),
                "pecl_span_count": len(row.get("e_spans") or []),
                "session_change_type": change,
                "assistant_action": "text span unchanged; review only session-dependent consumers",
            }
        )

    # Write only differences/review records plus crosswalks for traceability.
    write_csv(OUTPUTS / "DOLOS_v10_vs_legacy_clip_session_differences_v11.csv", clip_differences)
    write_csv(OUTPUTS / "DOLOS_v10_vs_legacy_topic_session_differences_v11.csv", topic_differences)
    write_csv(OUTPUTS / "DOLOS_v10_vs_legacy_speaker_differences_v11.csv", speaker_differences)
    write_csv(OUTPUTS / "DOLOS_legacy_session_to_v10_crosswalk_v11.csv", old_crosswalk)
    write_csv(OUTPUTS / "DOLOS_v10_to_legacy_session_crosswalk_v11.csv", new_crosswalk)
    write_csv(OUTPUTS / "DOLOS_IIU_session_to_v10_crosswalk_v11.csv", iiu_crosswalk)
    write_csv(OUTPUTS / "DOLOS_IIU_units_session_review_v11.csv", iiu_units_review)
    write_csv(OUTPUTS / "DOLOS_IIU_question_differences_v11.csv", question_differences)
    write_csv(OUTPUTS / "DOLOS_SR_session_stimulus_differences_v11.csv", sr_differences)
    write_csv(OUTPUTS / "DOLOS_PECL_session_reassignment_review_v11.csv", pecl_review)

    summary = {
        "stage": "compare_v10_with_legacy_assets_v11",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "mode": "difference_audit_only_no_corrections",
        "shared_formal_clips": len(common_clip_ids),
        "legacy_private_sessions": len(old_crosswalk),
        "legacy_topic_sessions": len(old_topic_records),
        "v10_sessions_represented_by_formal_clips": len(new_crosswalk),
        "legacy_session_change_types": dict(Counter(row["change_type"] for row in old_crosswalk)),
        "v10_merge_types": dict(Counter(row["change_type"] for row in new_crosswalk)),
        "clip_difference_rows": len(clip_differences),
        "clip_difference_types": dict(Counter(row["change_type"] for row in clip_differences)),
        "topic_difference_rows": len(topic_differences),
        "topic_structure_changes": dict(Counter(row["structure_change"] for row in topic_differences)),
        "topic_boundary_changes": dict(Counter(row["boundary_change"] for row in topic_differences)),
        "topic_text_changes": dict(Counter(row["text_change"] for row in topic_differences)),
        "speaker_difference_rows": len(speaker_differences),
        "speaker_difference_types": dict(Counter(row["difference_type"] for row in speaker_differences)),
        "iiu_session_change_types": dict(Counter(row["change_type"] for row in iiu_crosswalk)),
        "iiu_units_requiring_session_relation_review": len(iiu_units_review),
        "iiu_question_comparison": dict(question_status_counts),
        "iiu_question_difference_rows": len(question_differences),
        "sr_difference_rows": len(sr_differences),
        "sr_difference_reasons": dict(Counter(reason for row in sr_differences for reason in row["difference_types"].split(";"))),
        "pecl_rows_with_changed_legacy_iiu_session_grouping": len(pecl_review),
        "truth_lie_labels_used_for_matching": False,
        "legacy_files_modified": False,
    }
    (WORK / "legacy_comparison_checkpoint_v11.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
