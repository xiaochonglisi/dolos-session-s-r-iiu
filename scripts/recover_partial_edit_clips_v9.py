from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from build_claim_anchored_sessions_v9 import score_text


def norm_name(value: str) -> str:
    text = " ".join(__import__("re").findall(r"[a-z]+", (value or "").lower()))
    aliases = {"david": "david mitchell", "lee": "lee mack", "greg": "gregg wallace", "ronnie corbert": "ronnie corbett"}
    return aliases.get(text, text)


def owner_agreement(participants: str, owners: str) -> float:
    people = [norm_name(value) for value in (participants or "").split(";")]
    claim_owners = [norm_name(value) for value in (owners or "").split(";")]
    return 1.0 if any(person and person in claim_owners for person in people) else 0.0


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


def best_window(query: str, texts: list[str]) -> tuple[float, str]:
    best = (0.0, "")
    for start in range(len(texts)):
        combined = ""
        for width in range(1, 13):
            end = start + width
            if end > len(texts):
                break
            combined = (combined + " " + texts[end - 1]).strip()
            score = score_text(query, combined)
            if score > best[0]:
                best = (score, combined)
    return best


def main() -> None:
    unresolved = read_csv(OUTPUTS / "DOLOS_claim_anchored_v9_unresolved_clips.csv")
    sessions = read_csv(OUTPUTS / "DOLOS_claim_anchored_sessions_v9.csv")
    turns = read_csv(OUTPUTS / "DOLOS_claim_anchored_session_turns_v9.csv")

    session_by_id = {row["claim_session_id"]: row for row in sessions}
    turns_by_session: dict[str, list[dict]] = defaultdict(list)
    for row in turns:
        turns_by_session[row["claim_session_id"]].append(row)
    for rows in turns_by_session.values():
        rows.sort(key=lambda row: int(row["turn_index"]))

    candidates_by_episode: dict[str, list[dict]] = defaultdict(list)
    for session in sessions:
        candidates_by_episode[session["actual_episode_code"]].append(session)

    groups: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for row in unresolved:
        if row["v9_unresolved_reason"] != "claim_opening_not_reliably_located_in_this_video_edit":
            continue
        groups[(row["youtube_id"], row["actual_episode_code"], row["semantic_session_id"])].append(row)

    output = []
    for (video, episode, old_sid), clips in groups.items():
        query = " ".join(row["clip_text"] for row in clips if row["clip_text"])
        scored = []
        for candidate in candidates_by_episode.get(episode, []):
            texts = [row["text"] for row in turns_by_session[candidate["claim_session_id"]]]
            dialogue_score, window = best_window(query, texts)
            claim_score = score_text(candidate["wiki_claim_text"], query)
            person_score = owner_agreement(";".join(dict.fromkeys(row["participant"] for row in clips)), candidate["claim_owner"])
            # A single shared word can inflate the legacy dialogue score. Claim
            # content and owner agreement therefore contribute materially here.
            combined_score = 0.68 * dialogue_score + 0.24 * claim_score + 0.08 * person_score
            scored.append((combined_score, dialogue_score, claim_score, candidate, window, person_score))
        scored.sort(key=lambda item: item[0], reverse=True)
        best = scored[0] if scored else None
        second = scored[1][0] if len(scored) > 1 else 0.0
        if best:
            total, dialogue_score, claim_score, candidate, window, person_score = best
            margin = total - second
            if total >= 0.62 and dialogue_score >= 0.60 and margin >= 0.06:
                status = "recovered_high_cross_version"
            elif total >= 0.48 and dialogue_score >= 0.48 and margin >= 0.04:
                status = "recovered_medium_cross_version"
            else:
                status = "review_candidate_only"
        else:
            total = dialogue_score = claim_score = person_score = margin = second = 0.0
            candidate = {}
            window = ""
            status = "unmatched"
        output.append(
            {
                "youtube_id": video,
                "actual_episode_code": episode,
                "source_v8_session_id": old_sid,
                "clip_ids": ";".join(row["clip_id"] for row in clips),
                "clip_protagonists": ";".join(dict.fromkeys(row["participant"] for row in clips)),
                "clip_count": len(clips),
                "combined_clip_text": query,
                "recovery_status": status,
                "candidate_claim_session_id": candidate.get("claim_session_id", ""),
                "candidate_source_video": candidate.get("youtube_id", ""),
                "candidate_claim_owner": candidate.get("claim_owner", ""),
                "candidate_wiki_claim_sequence": candidate.get("wiki_claim_sequence", ""),
                "candidate_wiki_claim_text": candidate.get("wiki_claim_text", ""),
                "dialogue_window_match_score": f"{dialogue_score:.4f}",
                "claim_text_match_score": f"{claim_score:.4f}",
                "claim_owner_agreement": f"{person_score:.4f}",
                "combined_recovery_score": f"{total:.4f}",
                "second_candidate_score": f"{second:.4f}",
                "score_margin": f"{margin:.4f}",
                "matched_dialogue_window": window,
                "timing_note": "claim ownership recovered from another confirmed episode session; opening timestamp unavailable in this video edit",
            }
        )

    write_csv(
        OUTPUTS / "DOLOS_claim_anchored_v9_partial_edit_recovery.csv",
        output,
        list(output[0]),
    )
    summary = {
        "stage": "recover_partial_edit_clips_v9",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "partial_edit_groups": len(output),
        "clip_rows_considered": sum(int(row["clip_count"]) for row in output),
        "recovery_status": dict(Counter(row["recovery_status"] for row in output)),
        "truth_lie_labels_used": False,
    }
    (WORK / "partial_edit_recovery_checkpoint_v9.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
