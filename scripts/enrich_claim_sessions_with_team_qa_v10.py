from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
WORK = ROOT / "work"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def num(value, default=0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def norm_text(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (value or "").lower()))


def norm_name(value: str) -> str:
    cleaned = re.sub(r"\([^)]*\)", " ", value or "")
    text = " ".join(re.findall(r"[a-z]+", cleaned.lower()))
    aliases = {
        "david": "david mitchell", "lee": "lee mack", "greg": "gregg wallace",
        "gabbie": "gabby logan", "grey": "greg davies", "ronnie corbert": "ronnie corbett",
        "david michell": "david mitchell", "neil morrisey": "neil morrissey",
    }
    return aliases.get(text, text)


def turn_key(row: dict) -> tuple[float, float, str]:
    return (round(num(row.get("start_sec_youtube")), 3), round(num(row.get("end_sec_youtube")), 3), norm_text(row.get("text", "")))


def opposite_team(team: str) -> str:
    if team == "David's Team":
        return "Lee's Team"
    if team == "Lee's Team":
        return "David's Team"
    if team == "Greg's Team":
        return "David's Team"
    return ""


def evidence_priority(row: dict) -> int:
    basis = row.get("speaker_basis", "")
    if basis == "ForeverDreaming_explicit_speaker_cue_text_aligned":
        return 100
    if basis == "DOLOS_protagonist_design_confirmed_by_user":
        return 95
    if basis.startswith("WILTY_host_"):
        return 90
    if basis == "WILTY_Wiki_claim_text_continuation":
        return 85
    if basis == "WILTY_opposing_team_question_structure":
        return 70
    return 0


def main() -> None:
    sessions = read_csv(OUTPUTS / "DOLOS_claim_anchored_sessions_v9_1_consolidated.csv")
    turns = read_csv(OUTPUTS / "DOLOS_claim_anchored_session_turns_v9_1_consolidated.csv")
    clips = read_csv(OUTPUTS / "DOLOS_clip_to_claim_session_v9_1_consolidated.csv")
    old_sessions = read_csv(OUTPUTS / "DOLOS_independent_sessions_v8_semantic_merged.csv")
    old_turns = read_csv(OUTPUTS / "DOLOS_independent_session_turns_v8_semantic_merged.csv")
    roster = read_csv(OUTPUTS / "DOLOS_WILTY_team_roster_v1.csv")

    video_by_old_session = {row["semantic_session_id"]: row["youtube_id"] for row in old_sessions}
    video_by_claim_session = {row["claim_session_id"]: row["youtube_id"] for row in sessions}
    episode_by_claim_session = {row["claim_session_id"]: row["actual_episode_code"] for row in sessions}
    team_by_episode_person = {}
    for row in roster:
        if row["team"]:
            team_by_episode_person[(row["episode_code"], norm_name(row["person"]))] = row["team"]

    old_evidence: dict[tuple[str, tuple], list[dict]] = defaultdict(list)
    for row in old_turns:
        video = video_by_old_session[row["semantic_session_id"]]
        old_evidence[(video, turn_key(row))].append(row)

    enriched_sessions = []
    session_team = {}
    expected_question_team = {}
    for session in sessions:
        episode = session["actual_episode_code"]
        owner_teams = []
        for owner in session["claim_owner"].split(";"):
            team = team_by_episode_person.get((episode, norm_name(owner)), "")
            if team and team not in owner_teams:
                owner_teams.append(team)
        owner_team = ";".join(owner_teams)
        expected = opposite_team(owner_teams[0]) if len(owner_teams) == 1 else ""
        updated = dict(session)
        updated["claim_owner_team"] = owner_team
        updated["expected_questioning_team"] = expected
        updated["team_assignment_confidence"] = "high" if len(owner_teams) == 1 else "medium" if owner_teams else "unresolved"
        enriched_sessions.append(updated)
        session_team[session["claim_session_id"]] = owner_team
        expected_question_team[session["claim_session_id"]] = expected

    conflicts = []
    enriched_turns = []
    for turn in turns:
        sid = turn["claim_session_id"]
        video = video_by_claim_session[sid]
        candidates = old_evidence.get((video, turn_key(turn)), [])
        candidates = [row for row in candidates if evidence_priority(row) > 0]
        expected = expected_question_team[sid]
        owner_team = session_team[sid]

        # Keep v9 claim-owner and clip-grounded individual identities.
        v9_known = turn["speaker"] not in {"OTHER_UNKNOWN", "CLAIM_OWNER_SET", "MULTIPLE_CLIP_PROTAGONISTS"}
        chosen = None
        conflict = False
        if not v9_known and candidates:
            question_candidates = [
                row for row in candidates
                if row.get("speaker_basis") == "WILTY_opposing_team_question_structure"
                and (not expected or row.get("speaker_team") == expected)
            ]
            non_question_candidates = [row for row in candidates if row.get("speaker_basis") != "WILTY_opposing_team_question_structure"]
            pool = non_question_candidates or question_candidates
            if pool:
                best_priority = max(evidence_priority(row) for row in pool)
                best = [row for row in pool if evidence_priority(row) == best_priority]
                identities = {(row["speaker"], row.get("speaker_team", "")) for row in best}
                if len(identities) == 1:
                    chosen = best[0]
                else:
                    conflict = True
                    conflicts.append(
                        {
                            "claim_session_id": sid,
                            "youtube_id": video,
                            "start_sec_youtube": turn["start_sec_youtube"],
                            "end_sec_youtube": turn["end_sec_youtube"],
                            "text": turn["text"],
                            "candidate_identities": "; ".join(sorted(f"{speaker}|{team}" for speaker, team in identities)),
                            "candidate_bases": "; ".join(sorted({row["speaker_basis"] for row in best})),
                            "decision": "left_unresolved_due_conflict",
                        }
                    )

        updated = dict(turn)
        if v9_known:
            updated["speaker_v10"] = turn["speaker"]
            updated["speaker_confidence_v10"] = turn["speaker_confidence"]
            updated["speaker_basis_v10"] = "v9_claim_or_clip_grounding"
            updated["speaker_team_v10"] = team_by_episode_person.get(
                (episode_by_claim_session[sid], norm_name(turn["speaker"])), ""
            )
        elif chosen:
            updated["speaker_v10"] = chosen["speaker"]
            updated["speaker_confidence_v10"] = chosen["speaker_confidence"]
            updated["speaker_basis_v10"] = "transferred_from_v8:" + chosen["speaker_basis"]
            updated["speaker_team_v10"] = chosen.get("speaker_team", "")
        else:
            updated["speaker_v10"] = turn["speaker"]
            updated["speaker_confidence_v10"] = "conflict_unresolved" if conflict else turn["speaker_confidence"]
            updated["speaker_basis_v10"] = "v8_conflict_unresolved" if conflict else "no_transferable_v8_evidence"
            updated["speaker_team_v10"] = ""

        speaker_team = updated["speaker_team_v10"]
        if updated["role"] == "opening_claim":
            direction = "claim_owner_statement_to_panel"
        elif updated["speaker_v10"] == "HOST_EXPECTED" or speaker_team == "HOST":
            direction = "host_to_panel_or_claim_owner"
        elif expected and speaker_team == expected and str(updated["is_question_candidate"]).lower() in {"yes", "true"}:
            direction = "opposing_team_question_to_claim_owner_side"
        elif owner_team and speaker_team and speaker_team in owner_team:
            direction = "claim_owner_side_response_or_statement"
        elif updated["role"] == "clip_protagonist_response_or_statement":
            direction = "clip_protagonist_response_or_statement"
        else:
            direction = "unresolved"
        updated["interaction_direction_v10"] = direction
        enriched_turns.append(updated)

    turns_by_session: dict[str, list[dict]] = defaultdict(list)
    for row in enriched_turns:
        turns_by_session[row["claim_session_id"]].append(row)
    for rows in turns_by_session.values():
        rows.sort(key=lambda row: (num(row["start_sec_youtube"]), int(row["turn_index"])))

    enriched_clips = []
    for clip in clips:
        updated = dict(clip)
        sid = clip.get("v9_claim_session_id", "")
        updated["claim_owner_team"] = session_team.get(sid, "")
        updated["expected_questioning_team"] = expected_question_team.get(sid, "")
        updated["nearest_prior_question_text_v10"] = ""
        updated["nearest_prior_question_speaker_v10"] = ""
        updated["nearest_prior_question_team_v10"] = ""
        updated["question_to_clip_gap_sec_v10"] = ""
        updated["question_relation_confidence_v10"] = "unavailable"
        if sid:
            clip_start = num(clip["clip_start_sec"])
            questions = [
                row for row in turns_by_session.get(sid, [])
                if str(row["is_question_candidate"]).lower() in {"yes", "true"}
                and num(row["start_sec_youtube"]) <= clip_start + 1.0
                and clip_start - num(row["end_sec_youtube"]) <= 60.0
            ]
            if questions:
                question = max(questions, key=lambda row: num(row["start_sec_youtube"]))
                gap = max(0.0, clip_start - num(question["end_sec_youtube"]))
                updated["nearest_prior_question_text_v10"] = question["text"]
                updated["nearest_prior_question_speaker_v10"] = question["speaker_v10"]
                updated["nearest_prior_question_team_v10"] = question["speaker_team_v10"]
                updated["question_to_clip_gap_sec_v10"] = f"{gap:.3f}"
                updated["question_relation_confidence_v10"] = "high" if gap <= 10 else "medium" if gap <= 30 else "low"
        enriched_clips.append(updated)

    write_csv(OUTPUTS / "DOLOS_claim_sessions_v10_team_qa_enriched.csv", enriched_sessions, list(enriched_sessions[0]))
    write_csv(OUTPUTS / "DOLOS_claim_session_turns_v10_team_qa_enriched.csv", enriched_turns, list(enriched_turns[0]))
    write_csv(OUTPUTS / "DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv", enriched_clips, list(enriched_clips[0]))
    conflict_fields = [
        "claim_session_id", "youtube_id", "start_sec_youtube", "end_sec_youtube",
        "text", "candidate_identities", "candidate_bases", "decision",
    ]
    write_csv(OUTPUTS / "DOLOS_claim_session_v10_speaker_conflicts.csv", conflicts, conflict_fields)

    summary = {
        "stage": "claim_sessions_v10_team_qa_enriched",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "sessions": len(enriched_sessions),
        "turns": len(enriched_turns),
        "speaker_basis_v10": dict(Counter(row["speaker_basis_v10"] for row in enriched_turns)),
        "interaction_direction_v10": dict(Counter(row["interaction_direction_v10"] for row in enriched_turns)),
        "speaker_conflicts_left_unresolved": len(conflicts),
        "mapped_clips_with_nearest_question": sum(bool(row["nearest_prior_question_text_v10"]) for row in enriched_clips),
        "question_relation_confidence": dict(Counter(row["question_relation_confidence_v10"] for row in enriched_clips)),
        "truth_lie_labels_used": False,
        "authoritative_session_skeleton": "v9.1",
    }
    (WORK / "claim_sessions_checkpoint_v10.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
