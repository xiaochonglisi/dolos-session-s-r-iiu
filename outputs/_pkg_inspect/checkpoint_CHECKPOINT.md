# DOLOS subtitle resource checkpoint

Updated: 2026-12-17 (Asia/Shanghai)

## Scope

Current scope is limited to organizing resources from `Dolos.xlsx`:

- Build DOLOS sample/video to actual WILTY series/episode mapping.
- Collect Subsaga ASS/SRT where available.
- Collect or register WILTY Wiki transcript pages as the second transcript source.
- Preserve source text, timestamps, ASS styles/colors, source URLs, match confidence, and unresolved cases.
- Do not compare or modify existing Session, S-R, or IIU assets in this phase.
- Do not use truth/deception labels to recover dialogue.

## Source files

- User source: `C:\Users\HRH\Desktop\实验\研究项目\数据集\Dolos\DOLOS\Dolos.xlsx`
- Read-only working copy: `work/Dolos_source.xlsx`
- Adjacent timestamp table: `C:\Users\HRH\Desktop\实验\研究项目\数据集\Dolos\DOLOS\dolos_timestamps.csv`
- Original source is open/locked by another process, but `Copy-Item` produced a complete 422,621-byte working copy.

## Inventory findings

- Worksheet: `Sheet1`
- Data rows: 1,678 (rows 4–1681)
- Columns: 49
- Show-name variants: `Would I Lie To You` (1,629), `Would I Lie to You` (49)
- Unique YouTube video IDs: 75
- Unique EP tokens: 75
- EP token range: 1–76
- Distinct participant strings before normalization: 206
- All records are WILTY samples.
- `dolos_timestamps.csv` repeats the key clip fields: YouTube ID, file name, start, end, label.

Known mapping anomalies to retain rather than silently repair:

- EP74 is absent.
- EP43 appears twice with the same YouTube ID but two URL/index variants.
- EP75 is split across two YouTube IDs; one of those IDs also carries EP76 rows.
- Several episode groups list only a subset of the panel because DOLOS contains only selected speakers/clips.
- Participant spellings include abbreviations, trailing spaces, first names only, and misspellings.
- Label spelling/case varies; labels are not needed for dialogue-source recovery.

## Source checks completed

### Subsaga

- Series pages enumerate episodes and episode pages expose full timestamped transcripts.
- Download endpoints are POST requests to relative `.srt` and `.ass` paths.
- Verified ASS sample: Series 3, Episode 1.
- ASS contains millisecond timestamps, styles `s0`–`s3`, four colors, and inline color overrides.
- ASS `Actor` field is empty. Styles/colors can support turn separation but are not fixed person-name labels.
- Resource fetch completed for all 65 mapped episode codes.
- 47 episode pages yielded both ASS and SRT files.
- Coverage from the DOLOS rows is 1,231 / 1,678 samples = 73.3611%.
- Coverage by YouTube video is 52 / 75 videos = 69.3333%.
- Raw downloads are stored under `work/resources/subsaga/raw/series-XX/`.
- Fetch state is persisted in `work/resource_fetch_checkpoint.json` and `work/resource_fetch_manifest.json`.

### WILTY Wiki

- Must be included as the second transcript source.
- Use transcript pages for explicit person-name attribution where available.
- Direct requests currently return HTTP 403. This must be recorded as `access_blocked_403`, not interpreted as transcript absence.
- The known Series 3 Episode 1 transcript page remains a confirmed candidate; indexed discovery will be recorded separately from direct download status.

### Official episode list

- Wikipedia episode page is readable through the web text tool and provides series/episode, air date, and both teams' guest lists.
- Direct `curl` download was attempted twice and reset by the remote connection. Resume by using the web text source or another stable endpoint.

## Working scripts

- `work/inspect_dolos_py.py`: inspects workbook structure and typed cell values.
- `work/analyze_dolos_inventory.py`: groups rows by YouTube ID and EP token and prints the resource inventory.
- `work/inspect_dolos.mjs`: attempted Artifact Tool inspection, but the documented `@oai/artifact-tool` package is unavailable in the local runtime. Python/openpyxl fallback is active as allowed by the spreadsheet skill.
- `work/build_episode_mapping.py`: official guest registry, normalized participant matching, and documented manual overrides.
- `work/fetch_subtitle_resources.py`: resumable Subsaga/WILTY Wiki resource probing and download.

## Mapping checkpoint

- 75 YouTube videos mapped to 65 actual episode codes.
- Confidence: 72 high, 1 medium, 2 low.
- Unresolved/weak mappings retained for review:
  - `Af5tAj0w2Ig` / EP25: tentative Series 4 Episode 1, low confidence.
  - `7aahLFGgU4s` / EP40: Series 4 Episode 9 compilation, medium confidence.
  - `zeY-HNXhvrg` / EP75: tentative Series 10 Episode 2, low confidence.
- Mapping draft: `work/dolos_episode_mapping_draft.csv`.
- Official registry: `work/wilty_official_episode_registry.json`.

## Next actions

1. Parse ASS into a flat dialogue table with timestamps, style, color, inline overrides, raw text, and no forced speaker name.
2. Register WILTY Wiki transcript candidates and distinguish indexed availability from `access_blocked_403` download status.
3. Create the user-facing mapping/coverage workbook and resource manifest under `outputs/` without modifying the source workbook.
4. Package raw ASS/SRT, parsed tables, manifests, README, and checkpoint in a resumable archive.

## Intended deliverables

- Mapping workbook with confidence and unresolved cases.
- Raw subtitle resource tree (`ASS`/`SRT`) and source manifest.
- Parsed full-dialogue table preserving styles and timestamps.
- Coverage summary for Subsaga and WILTY Wiki.

## Latest completed checkpoint (2026-12-17)

### Subsaga processing complete for available DOLOS episodes

- 47 ASS files and 47 SRT files downloaded and preserved raw.
- 24,549 ASS dialogue events parsed into a flat table.
- 188 per-episode ASS style records parsed.
- 3,944 dialogue events contain inline colour overrides.
- No downloaded ASS event contains a non-empty Actor field.
- Sample coverage: 1,231 / 1,678 = 73.3611%.
- Video coverage: 52 / 75 = 69.3333%.

### WILTY Wiki second source status

- Series 3 Episode 1 full named-speaker transcript is confirmed in the web index.
- The confirmed page navigation explicitly points to Series 3 Episode 2 Transcript.
- Direct page/API/Special:Export requests are blocked by HTTP 403 or connection failure.
- In-app and Edge browser automation also failed at the browser-control layer while the tab title showed the target page.
- Therefore Wiki candidate discovery and local transcript download are recorded separately. Do not report Wiki as fully downloaded or as zero true availability.
- A dedicated 65-row manual link table is now available at `outputs/DOLOS_WILTY_Wiki_manual_links.csv` and in the workbook sheet `Wiki Manual Links`.
- Each row includes episode code, DOLOS video/sample counts, guests, transcript candidate URL, episode overview URL, discovery status, and manual-copy action.

### Additional transcript source discovered: Forever Dreaming

- The public WILTY transcript forum index was inspected across all three pages.
- Full-episode transcript topic links were found for 63 of the 65 mapped DOLOS episode codes.
- The two mapped episodes not found in its index are `04x01` and `04x02`.
- These transcripts generally do not retain reliable speaker names or timestamps, so they are a gap-filling text source rather than a replacement for Subsaga or named-speaker Wiki transcripts.
- Link table: `outputs/DOLOS_ForeverDreaming_transcript_links.csv` and workbook sheet `ForeverDreaming`.

### DecepBench investigation

- Paper identified: `DecepBench: Benchmarking Multimodal Deception Detection` (Braverman et al., SICon/ACL 2025).
- The paper reports Whisper transcription of all 1,675 DOLOS clips, with 10% manual validation and reported validation WER below 5%.
- It says disfluencies/pauses, punctuation, and capitalization were retained.
- The official author GitHub repository was found and inspected. Its only files are `README.md` and `paper.tex`; the sole branch has no transcript data or processing code.
- The repository has no releases and no tags; visible commit history contains no deleted data files.
- A second co-author repository also contains only paper/template assets.
- No author-published DecepBench transcript corpus was found via GitHub repository search, Hugging Face/web search, the ACL paper, or OpenReview metadata.
- Conclusion: DecepBench is currently a methodological reference, not a downloadable text source.
- Research note: `outputs/DecepBench_text_resource_findings.md` and workbook sheet `DecepBench`.

### User-facing deliverables generated

- `outputs/DOLOS_WILTY_resource_inventory.xlsx`
- `outputs/DOLOS_WILTY_resource_package.zip`
- `outputs/DOLOS_WILTY_resource_manifest.csv`
- `outputs/DOLOS_Subsaga_dialogue_full.csv`
- `outputs/DOLOS_Subsaga_ASS_styles.csv`
- `outputs/DOLOS_WILTY_Wiki_manual_links.csv`
- `outputs/DOLOS_ForeverDreaming_transcript_links.csv`
- `outputs/DecepBench_text_resource_findings.md`

Workbook verification:

- Style check passed.
- Formula/calculation check passed.
- Sheets: Summary, Video Mapping, Episode Sources, Wiki Manual Links, ForeverDreaming, DecepBench, ASS Styles, Unresolved.
- Archive verified: 102 entries, including 47 ASS and 47 SRT raw files.

