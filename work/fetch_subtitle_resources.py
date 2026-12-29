from __future__ import annotations

import csv
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
MAPPING = ROOT / "dolos_episode_mapping_draft.csv"
RESOURCE_ROOT = ROOT / "resources"
MANIFEST = ROOT / "resource_fetch_manifest.json"
CHECKPOINT = ROOT / "resource_fetch_checkpoint.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DOLOS-resource-audit/1.0"


def atomic_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def fetch(url: str, method: str = "GET", timeout: int = 18, retries: int = 2) -> tuple[int | None, bytes, str]:
    last_error = ""
    for attempt in range(retries + 1):
        try:
            req = Request(url, data=b"" if method == "POST" else None, method=method, headers={"User-Agent": UA, "Accept": "*/*"})
            with urlopen(req, timeout=timeout) as response:
                return response.status, response.read(), response.geturl()
        except HTTPError as exc:
            body = exc.read() if exc.fp else b""
            return exc.code, body, url
        except (URLError, TimeoutError, OSError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
    return None, b"", last_error


def subsaga_candidates(code: str) -> list[str]:
    series = int(code[:2])
    episode = code[3:].lower()
    base = f"https://subsaga.com/bbc/comedy/would-i-lie-to-you/series-{series}/"
    episode_slug = str(int(episode)) if episode.isdigit() else episode
    names = [f"episode-{episode_slug}.html"]
    if episode == "09":
        names.extend([f"the-unseen-bits-of-series-{series}.html", "the-unseen-bits.html"])
    if episode == "sp":
        names.extend(["christmas-special.html", "at-christmas.html"])
    return [urljoin(base, name) for name in names]


def validate_ass(data: bytes) -> bool:
    head = data[:2000].decode("utf-8", errors="ignore")
    return "[Script Info]" in head and "[Events]" in data.decode("utf-8", errors="ignore")


def validate_srt(data: bytes) -> bool:
    head = data[:5000].decode("utf-8", errors="ignore")
    return "-->" in head and len(data) > 200


def fetch_episode(code: str) -> dict:
    series = int(code[:2])
    episode = code[3:].lower()
    result = {
        "episode_code": code,
        "series": series,
        "episode": episode,
        "subsaga_page_url": "",
        "subsaga_page_status": "not_found",
        "ass_url": "",
        "ass_status": "not_available",
        "ass_path": "",
        "srt_url": "",
        "srt_status": "not_available",
        "srt_path": "",
        "wilty_wiki_url": "",
        "wilty_wiki_status": "not_checked",
        "wilty_wiki_http": None,
        "notes": [],
    }

    page_bytes = b""
    page_url = ""
    for candidate in subsaga_candidates(code):
        status, body, final_url = fetch(candidate, "GET")
        if status == 200 and (b"Download Subtitles" in body or b"## Transcript" in body or b"subtitles-style" in body):
            page_bytes = body
            page_url = final_url
            result["subsaga_page_url"] = final_url
            result["subsaga_page_status"] = "available"
            break
        result["notes"].append(f"Subsaga candidate {candidate}: HTTP {status}")

    if page_bytes:
        text = page_bytes.decode("utf-8", errors="ignore")
        actions = dict((ext.lower(), action) for action, ext in re.findall(r'<form[^>]+action="([^"]+\.(ass|srt))"', text, flags=re.I))
        out_dir = RESOURCE_ROOT / "subsaga" / "raw" / f"series-{series:02d}"
        out_dir.mkdir(parents=True, exist_ok=True)
        for ext, validator in [("ass", validate_ass), ("srt", validate_srt)]:
            episode_slug = str(int(episode)) if episode.isdigit() else episode
            action = next((action for action, found_ext in re.findall(r'<form[^>]+action="([^"]+\.(ass|srt))"', text, flags=re.I) if found_ext.lower() == ext), f"episode-{episode_slug}.{ext}")
            file_url = urljoin(page_url, action)
            status, data, final_url = fetch(file_url, "POST")
            result[f"{ext}_url"] = final_url if isinstance(final_url, str) and final_url.startswith("http") else file_url
            if status == 200 and validator(data):
                out_path = out_dir / f"{code}.{ext}"
                out_path.write_bytes(data)
                result[f"{ext}_status"] = "downloaded"
                result[f"{ext}_path"] = str(out_path.relative_to(ROOT)).replace("\\", "/")
            else:
                result[f"{ext}_status"] = f"invalid_or_http_{status}"

    if episode.isdigit():
        wiki_url = f"https://wilty.fandom.com/wiki/Series_{series}%2C_Episode_{int(episode)}_Transcript"
        result["wilty_wiki_url"] = wiki_url
        status, body, _ = fetch(wiki_url, "GET", timeout=12, retries=1)
        result["wilty_wiki_http"] = status
        if status == 200:
            low = body.lower()
            if b"there is currently no text in this page" in low or b"noarticletext" in low:
                result["wilty_wiki_status"] = "page_missing"
            elif b"transcript" in low and len(body) > 5000:
                result["wilty_wiki_status"] = "available"
                wiki_dir = RESOURCE_ROOT / "wilty_wiki" / "pages"
                wiki_dir.mkdir(parents=True, exist_ok=True)
                wiki_path = wiki_dir / f"{code}.html"
                wiki_path.write_bytes(body)
                result["wilty_wiki_path"] = str(wiki_path.relative_to(ROOT)).replace("\\", "/")
            else:
                result["wilty_wiki_status"] = "unexpected_content"
        elif status is None:
            result["wilty_wiki_status"] = "connection_failed"
        else:
            result["wilty_wiki_status"] = f"http_{status}"
    return result


with MAPPING.open("r", encoding="utf-8-sig", newline="") as f:
    mapping_rows = list(csv.DictReader(f))
codes = sorted({row["matched_episode"] for row in mapping_rows})

results = []
completed = []
with ThreadPoolExecutor(max_workers=6) as pool:
    future_map = {pool.submit(fetch_episode, code): code for code in codes}
    for future in as_completed(future_map):
        code = future_map[future]
        try:
            item = future.result()
        except Exception as exc:
            item = {"episode_code": code, "fatal_error": f"{type(exc).__name__}: {exc}"}
        results.append(item)
        completed.append(code)
        atomic_json(CHECKPOINT, {"completed_count": len(completed), "total": len(codes), "completed": sorted(completed), "partial_results": sorted(results, key=lambda x: x["episode_code"])})
        print(f"[{len(completed):02d}/{len(codes):02d}] {code} subsaga={item.get('subsaga_page_status')} ass={item.get('ass_status')} wiki={item.get('wilty_wiki_status')}", flush=True)

results.sort(key=lambda x: x["episode_code"])
atomic_json(MANIFEST, results)

by_code = {item["episode_code"]: item for item in results}
summary = {
    "mapped_videos": len(mapping_rows),
    "mapped_samples": sum(int(row["sample_count"]) for row in mapping_rows),
    "unique_episode_codes": len(codes),
    "subsaga_episode_pages": sum(by_code[c].get("subsaga_page_status") == "available" for c in codes),
    "ass_downloaded": sum(by_code[c].get("ass_status") == "downloaded" for c in codes),
    "srt_downloaded": sum(by_code[c].get("srt_status") == "downloaded" for c in codes),
    "wilty_wiki_available": sum(by_code[c].get("wilty_wiki_status") == "available" for c in codes),
    "samples_with_subsaga_ass": sum(int(row["sample_count"]) for row in mapping_rows if by_code[row["matched_episode"]].get("ass_status") == "downloaded"),
    "videos_with_subsaga_ass": sum(by_code[row["matched_episode"]].get("ass_status") == "downloaded" for row in mapping_rows),
    "samples_with_wilty_wiki": sum(int(row["sample_count"]) for row in mapping_rows if by_code[row["matched_episode"]].get("wilty_wiki_status") == "available"),
    "videos_with_wilty_wiki": sum(by_code[row["matched_episode"]].get("wilty_wiki_status") == "available" for row in mapping_rows),
}
summary["subsaga_ass_sample_coverage"] = summary["samples_with_subsaga_ass"] / summary["mapped_samples"] if summary["mapped_samples"] else None
summary["subsaga_ass_video_coverage"] = summary["videos_with_subsaga_ass"] / summary["mapped_videos"] if summary["mapped_videos"] else None
summary["wilty_wiki_sample_coverage"] = summary["samples_with_wilty_wiki"] / summary["mapped_samples"] if summary["mapped_samples"] else None
atomic_json(ROOT / "resource_coverage_summary.json", summary)
print(json.dumps(summary, ensure_ascii=False, indent=2))
