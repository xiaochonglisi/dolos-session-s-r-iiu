from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[1]
OUTPUTS = WORKSPACE / "outputs"
WORK = WORKSPACE / "work"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def norm_name(value: str) -> str:
    text = re.sub(r"[^a-z0-9 ]+", " ", (value or "").lower())
    text = re.sub(r"\s+", " ", text).strip()
    aliases = {
        "lee": "lee mack", "david": "david mitchell", "rob": "rob brydon",
        "carol voderman": "carol vorderman", "russel howard": "russell howard",
        "ronnie corbert": "ronnie corbett", "gabbie": "gabby", "mckinsey": "mackenzie",
        "rod": "rhod", "grey": "greg", "claire": "clare", "jon": "john",
        "catherine": "katherine", "xander": "alexander", "ashley": "aisling",
        "shawn": "seann",
    }
    text = aliases.get(text, text)
    tokens = [token for token in text.split() if token not in {"dr", "sir", "dame"}]
    return " ".join(tokens)


def name_score(left: str, right: str) -> float:
    a, b = norm_name(left), norm_name(right)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    aa, bb = a.split(), b.split()
    if len(aa) == 1 and aa[0] in bb:
        return 0.92
    if len(bb) == 1 and bb[0] in aa:
        return 0.92
    if aa[-1] == bb[-1] or aa[0] == bb[0]:
        return 0.9
    return SequenceMatcher(None, a, b).ratio()


def norm_text(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (value or "").lower().replace("’", "'")))


def text_score(left: str, right: str) -> float:
    a, b = norm_text(left), norm_text(right)
    if not a or not b:
        return 0.0
    if a in b or b in a:
        return min(len(a), len(b)) / max(len(a), len(b)) * 0.25 + 0.75
    return SequenceMatcher(None, a, b).ratio()


def is_reveal_or_host(text: str) -> bool:
    value = norm_text(text)
    cues = (
        "truth or lie", "please reveal", "were you telling the truth", "are you telling the truth",
        "what do you think", "final answer", "next up", "our final round", "quick fire lies",
    )
    return any(cue in value for cue in cues)


def is_procedural_host_prompt(text: str) -> bool:
    value = norm_text(text)
    cues = (
        "read the card", "read your card", "can you see it", "side of your desk",
        "bring out the possession", "you are first", "you re first", "you are next",
        "your turn", "what is your relationship", "how do you know", "where do you want to start",
    )
    return any(cue in value for cue in cues)


def main() -> None:
    pages = read_csv(OUTPUTS / "DOLOS_WILTY_Wiki_overview_pages.csv")
    guests = read_csv(OUTPUTS / "DOLOS_WILTY_Wiki_overview_guests.csv")
    sessions = read_csv(OUTPUTS / "DOLOS_independent_sessions_v5_semantic_boundaries.csv")
    turns = read_csv(OUTPUTS / "DOLOS_independent_session_turns_v5_semantic_boundaries.csv")
    clip_map = read_csv(OUTPUTS / "DOLOS_independent_clip_to_session_v5_semantic_boundaries.csv")
    qa_rows = read_csv(OUTPUTS / "DOLOS_independent_clip_qa_candidates_v2.csv")
    fd_cues = read_csv(OUTPUTS / "DOLOS_ForeverDreaming_explicit_speaker_cues.csv")

    roster_by_episode: dict[str, list[dict]] = defaultdict(list)
    for row in guests:
        roster_by_episode[row["episode_code"]].append(
            {"person": row["guest_name"], "team": row["team"], "role": "guest", "source": row["source_url"]}
        )
    for page in pages:
        captains = [value.strip() for value in page["team_captains"].split(";") if value.strip()]
        for captain in captains:
            canonical = norm_name(captain)
            if "david mitchell" in canonical:
                team = "David's Team"
            elif "lee mack" in canonical:
                team = "Lee's Team"
            else:
                team = ""
            roster_by_episode[page["episode_code"]].append(
                {"person": captain, "team": team, "role": "team_captain", "source": page["source_url"]}
            )
        series = int(page["series"] or 0)
        host = "Angus Deayton" if series <= 2 else "Rob Brydon"
        roster_by_episode[page["episode_code"]].append(
            {"person": host, "team": "HOST", "role": "host", "source": page["source_url"]}
        )

    roster_rows = []
    for episode, people in sorted(roster_by_episode.items()):
        seen = set()
        for person in people:
            key = (norm_name(person["person"]), person["team"], person["role"])
            if key in seen:
                continue
            seen.add(key)
            roster_rows.append({"episode_code": episode, **person})
    write_csv(OUTPUTS / "DOLOS_WILTY_team_roster_v1.csv", roster_rows, list(roster_rows[0]))

    def resolve_person(episode: str, person: str):
        scored = sorted(((name_score(person, row["person"]), row) for row in roster_by_episode.get(episode, [])), key=lambda pair: pair[0], reverse=True)
        if not scored or scored[0][0] < 0.72:
            return {"matched_person": "", "team": "", "role": "", "score": 0.0}
        score, row = scored[0]
        return {"matched_person": row["person"], "team": row["team"], "role": row["role"], "score": score}

    def opposing_team(episode: str, team: str) -> str:
        teams = sorted({row["team"] for row in roster_by_episode.get(episode, []) if row["team"] and row["team"] != "HOST"})
        others = [value for value in teams if value != team]
        return others[0] if len(others) == 1 else ""

    enriched_sessions = []
    session_meta = {}
    clip_rows_by_session: dict[str, list[dict]] = defaultdict(list)
    for row in clip_map:
        clip_rows_by_session[row["semantic_session_id"]].append(row)
    for session in sessions:
        resolved = resolve_person(session["actual_episode_code"], session["target_participant"])
        ordered_clips = sorted(clip_rows_by_session[session["semantic_session_id"]], key=lambda row: float(row["clip_start_sec"]))
        first_clip_role = ordered_clips[0]["clip_text_role"] if ordered_clips else ""
        updated = dict(session)
        updated.update(
            {
                "target_roster_name": resolved["matched_person"],
                "target_team": resolved["team"],
                "target_team_role": resolved["role"],
                "target_team_match_score": f"{resolved['score']:.4f}",
                "expected_questioning_team": opposing_team(session["actual_episode_code"], resolved["team"]),
                "first_clip_text_role": first_clip_role,
                "dolos_protagonist_rule": "clip protagonist is statement owner or respondent",
            }
        )
        enriched_sessions.append(updated)
        session_meta[session["semantic_session_id"]] = updated

    # Align the sparse ForeverDreaming explicit speaker cues to timed turns by text.
    turns_by_episode: dict[str, list[dict]] = defaultdict(list)
    for turn in turns:
        session = session_meta[turn["semantic_session_id"]]
        turns_by_episode[session["actual_episode_code"]].append(turn)
    explicit_by_turn_key = {}
    explicit_matches = []
    for cue in fd_cues:
        best = None
        best_score = 0.0
        for turn in turns_by_episode.get(cue["episode_code"], []):
            score = text_score(cue["text"], turn["text"])
            if score > best_score:
                best_score = score
                best = turn
        if best and best_score >= 0.82:
            key = (best["semantic_session_id"], best["turn_index"])
            if key not in explicit_by_turn_key or best_score > explicit_by_turn_key[key]["score"]:
                explicit_by_turn_key[key] = {"speaker": cue["speaker_explicit"], "score": best_score, "evidence": cue["speaker_evidence"]}
            explicit_matches.append(
                {
                    "episode_code": cue["episode_code"], "semantic_session_id": best["semantic_session_id"],
                    "turn_index": best["turn_index"], "speaker_explicit": cue["speaker_explicit"],
                    "match_score": f"{best_score:.4f}", "cue_text": cue["text"], "turn_text": best["text"],
                }
            )

    enriched_turns = []
    for turn in turns:
        session = session_meta[turn["semantic_session_id"]]
        updated = dict(turn)
        explicit = explicit_by_turn_key.get((turn["semantic_session_id"], turn["turn_index"]))
        is_target = bool(turn["overlapping_clip_ids"].strip())
        if is_target:
            updated["speaker"] = session["target_participant"]
            updated["speaker_confidence"] = "high"
            updated["speaker_basis"] = "DOLOS_protagonist_design_confirmed_by_user"
            updated["speaker_team"] = session["target_team"]
            updated["interaction_direction"] = "target_response_to_questioning_team" if "answer" in turn["role"] else "target_statement_to_panel"
        elif explicit:
            resolved = resolve_person(session["actual_episode_code"], explicit["speaker"])
            updated["speaker"] = resolved["matched_person"] or explicit["speaker"]
            updated["speaker_confidence"] = "high" if explicit["score"] >= 0.9 else "medium"
            updated["speaker_basis"] = "ForeverDreaming_explicit_speaker_cue_text_aligned"
            updated["speaker_team"] = resolved["team"]
            updated["interaction_direction"] = "explicit_speaker_turn"
        elif session["wiki_claim_text"] and len(norm_text(turn["text"]).split()) >= 3 and text_score(session["wiki_claim_text"], turn["text"]) >= 0.82:
            updated["speaker"] = session["target_participant"]
            updated["speaker_confidence"] = "high"
            updated["speaker_basis"] = "WILTY_Wiki_claim_text_continuation"
            updated["speaker_team"] = session["target_team"]
            updated["interaction_direction"] = "target_opening_statement_to_panel"
            updated["role"] = "opening_claim_continuation"
        elif turn["is_question_candidate"] == "yes" and session["expected_questioning_team"]:
            before_core = float(turn["end_sec_youtube"]) <= float(session["core_start_sec"]) + 0.5
            if is_procedural_host_prompt(turn["text"]) or (before_core and session["first_clip_text_role"] == "opening_claim"):
                updated["speaker"] = "HOST_EXPECTED"
                updated["speaker_confidence"] = "role_level_medium"
                updated["speaker_basis"] = "WILTY_host_procedural_prompt"
                updated["speaker_team"] = "HOST"
                updated["interaction_direction"] = "host_prompt_to_target"
            else:
                updated["speaker"] = "UNKNOWN_MEMBER_OF_" + session["expected_questioning_team"].replace(" ", "_").upper()
                updated["speaker_confidence"] = "team_level_medium"
                updated["speaker_basis"] = "WILTY_opposing_team_question_structure"
                updated["speaker_team"] = session["expected_questioning_team"]
                updated["interaction_direction"] = "opposing_team_question_to_target"
        elif is_reveal_or_host(turn["text"]):
            updated["speaker"] = "HOST_EXPECTED"
            updated["speaker_confidence"] = "role_level_medium"
            updated["speaker_basis"] = "WILTY_host_transition_or_reveal_structure"
            updated["speaker_team"] = "HOST"
            updated["interaction_direction"] = "host_to_panel"
        else:
            updated["speaker_basis"] = "unresolved"
            updated["speaker_team"] = ""
            updated["interaction_direction"] = ""
        updated["target_team"] = session["target_team"]
        updated["expected_questioning_team"] = session["expected_questioning_team"]
        enriched_turns.append(updated)

    enriched_clip_map = []
    qa_by_anchor = {row["anchor_id"]: row for row in qa_rows}
    for row in clip_map:
        session = session_meta[row["semantic_session_id"]]
        qa = qa_by_anchor.get(row["anchor_id"], {})
        updated = dict(row)
        updated.update(
            {
                "target_team": session["target_team"],
                "expected_questioning_team": session["expected_questioning_team"],
                "question_text": qa.get("question_text", ""),
                "question_speaker_side": session["expected_questioning_team"] if qa.get("question_text") else "",
                "answer_speaker": session["target_participant"],
                "answer_speaker_confidence": "high" if row["clip_text"] else "unresolved_text_missing",
                "protagonist_role": "statement_owner_or_respondent",
            }
        )
        enriched_clip_map.append(updated)

    write_csv(OUTPUTS / "DOLOS_independent_sessions_v6_team_aware.csv", enriched_sessions, list(enriched_sessions[0]))
    write_csv(OUTPUTS / "DOLOS_independent_session_turns_v6_team_aware.csv", enriched_turns, list(enriched_turns[0]))
    write_csv(OUTPUTS / "DOLOS_independent_clip_to_session_v6_team_aware.csv", enriched_clip_map, list(enriched_clip_map[0]))
    if explicit_matches:
        write_csv(OUTPUTS / "DOLOS_ForeverDreaming_speaker_turn_matches_v1.csv", explicit_matches, list(explicit_matches[0]))

    summary = {
        "stage": "independent_team_aware_sessions_v6",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generation_used_old_session_annotations": False,
        "sessions": len(enriched_sessions),
        "target_team_coverage": dict(Counter(row["target_team"] or "UNRESOLVED" for row in enriched_sessions)),
        "turn_speaker_basis": dict(Counter(row["speaker_basis"] for row in enriched_turns)),
        "explicit_foreverdreaming_turn_matches": len(explicit_matches),
        "target_overlap_turns_promoted_to_high_speaker_confidence": sum(row["speaker_basis"] == "DOLOS_protagonist_design_confirmed_by_user" for row in enriched_turns),
        "note": "Team-level questioner assignment is a structural prior, not an exact person identity. Exact speaker names are only used when explicitly evidenced.",
    }
    (WORK / "independent_team_aware_sessions_checkpoint_v6.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
