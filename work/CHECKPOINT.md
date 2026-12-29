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
- A user-supplied print-page sample (`t=247021`, Series 16 Episode 7, outside the DOLOS mapping) was inspected on 2026-12-18.
- It contains sporadic explicit speaker evidence such as `DAVID:`, `ALL:`, and person-plus-action cues such as `LEE CLUCKS`, but most dialogue turns remain unlabelled.
- Therefore explicit cues can be preserved as high-confidence speaker anchors, but the page cannot support full automatic speaker attribution by itself. It also has no timestamps.
- Direct command-line download reaches an Anubis JavaScript challenge page. Browser automation was unavailable due the browser authority/usage gate; no challenge or CAPTCHA was bypassed.
- Added `work/parse_foreverdreaming_saved_html.py` for user-saved completed HTML pages. It emits explicit speaker cues, speaker actions, stage directions, and `unattributed_text` separately and never propagates a speaker across unlabelled lines.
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

## Forever Dreaming manual-save checkpoint (2026-12-19)

- The user saved 30 completed HTML pages into `outputs/ForeverDreaming_manual_save_kit/saved_html/`.
- Browser-generated descriptive filenames are accepted; the batch parser now detects the embedded `NNxNN` episode code and does not require renaming.
- All 30 saved pages parsed successfully.
- Parsed row types: 45 explicit `NAME:` speaker cues, 9 person-action cues, 325 stage directions, and 19,765 unattributed text lines.
- 33 indexed pages are still absent from the folder. `04x01` and `04x02` remain separate source gaps because Forever Dreaming did not index them.
- Resume files: `parse_summary.csv`, `missing_pages.csv`, and `02_继续保存缺失页面.html` in the manual-save kit.

### Forever Dreaming manual-save completion (2026-12-19)

- 63 HTML pages are now present, covering every Forever Dreaming page indexed for the 65 mapped DOLOS episodes.
- Episode-code check: 63 unique recognized codes, no duplicates.
- Batch parsing: 63 / 63 successful, 0 parse errors, 0 indexed pages still missing.
- Parsed total: 42,700 rows — 115 explicit `NAME:` cues, 25 person-action cues, 997 stage directions, and 41,563 unattributed text rows.
- `04x01` and `04x02` remain unavailable from this source because no corresponding forum pages were found.
- Main outputs: `outputs/DOLOS_ForeverDreaming_dialogue_63episodes.csv`, `outputs/DOLOS_ForeverDreaming_parse_summary.csv`, and `outputs/DOLOS_ForeverDreaming_explicit_speaker_cues.csv`.

### 04x01 / 04x02 source-gap diagnosis (2026-12-19)

- Checked all five DOLOS YouTube IDs through a public oEmbed metadata endpoint.
- All five returned current metadata: S04E01 Parts 1–3 by PK Wonder and S04E02 Parts 1–2 by Daniel Taylor.
- This is strong evidence that the missing transcript pages are not explained by the DOLOS videos simply disappearing. It does not guarantee playback in every country or rule out a regional copyright restriction.
- Forever Dreaming has no indexed WILTY pages for these two episodes; Subsaga episode candidates return 404; WILTY Wiki candidate access remains blocked by 403.
- Classification: transcript-source coverage gap, not confirmed copyright takedown.
- Detailed table: `outputs/DOLOS_04x01_04x02_source_gap_diagnosis.csv`.

### All-DOLOS YouTube metadata availability audit (2026-12-19)

- Rechecked all 75 unique YouTube IDs from the DOLOS mapping through a public oEmbed metadata endpoint.
- Result: 75 / 75 returned HTTP 200 metadata; no ID currently appears deleted or private at the metadata level.
- This does not prove playback in every country and does not exclude regional copyright, age, login, or embedding restrictions.
- No local video files are present beside the supplied DOLOS spreadsheets/timestamp tables, so a recollection of “missing videos” may refer to an earlier playback/download failure or to missing local media rather than a currently dead ID.
- Audit table: `outputs/DOLOS_YouTube_75_video_availability_audit.csv`; playback status is deliberately recorded as `not_verified`.

## WILTY Wiki manual acquisition kit (2026-12-20)

- Created `outputs/WILTY_Wiki_manual_save_kit/` and `outputs/WILTY_Wiki_manual_save_kit.zip`.
- The navigation page contains all 65 mapped episode candidate transcript URLs plus episode-overview fallback links.
- Navigation state distinguishes `saved`, `page missing/no transcript`, and `pending`; progress is retained in browser local storage.
- Inputs supported: browser-saved HTML in `saved_html/` and manually copied UTF-8 text in `saved_text/`.
- The parser targets Fandom `mw-parser-output`, extracts two-column table speaker turns and explicit `NAME: dialogue` lines, removes duplicates, and never assigns a speaker to unlabelled text.
- Empty-kit verification passed: 65 links, 0 recognized files, 0 parse errors, 65 not yet saved.

### WILTY Wiki link-format correction and parser validation (2026-12-20)

- User clarified that the useful primary pages use the episode-entry format, e.g. `https://wilty.fandom.com/wiki/Series_1,_Episode_1`, rather than requiring a `_Transcript` suffix.
- Web inspection confirmed these pages contain structured episode metadata, guests, rounds, named statements/connections, outcomes, and final scores; they are not full turn-by-turn dialogue transcripts.
- The manual kit navigation now opens the episode-entry page as the primary target and retains the `_Transcript` candidate only as an optional secondary attempt.
- Parser semantics were corrected: guest tables are not treated as dialogue; explicit `NAME: item` lines become named statements/items; raw Wiki True/Lie outcomes are preserved in a separate field and are not used for dialogue recovery.
- Synthetic parser validation passed: 3 named statements, 3 unique speaker labels, metadata labels excluded, guest table excluded.
- Corrected archive: `outputs/WILTY_Wiki_manual_save_kit_v2.zip`.

### WILTY Wiki dual-source confirmation (2026-12-20)

- User supplied the Wiki home/quick-links page and a confirmed full transcript example: `Series_14,_Episode_7_Transcript`.
- Inspection confirmed two distinct page types: episode overview pages and full transcript pages.
- Full transcript pages contain explicit `Speaker: dialogue` turns, stage directions, uncertain labels such as `Nicola?`, unknown labels such as `??`, and descriptive labels such as `Rob, now seated`.
- Manual kit v3 now accepts both files for the same episode: `NNxNN_overview.html` and `NNxNN_transcript.html`; neither suppresses the other.
- Parser v3 keeps `speaker_raw`, normalizes descriptive labels conservatively, records `speaker_confidence`, maps `??` to `UNKNOWN`, and preserves all ambiguous labels rather than forcing identity.
- Synthetic validation passed for both page types: overview 3/3 named items; transcript 5/5 turns including high- and low-confidence labels.
- Latest archive: `outputs/WILTY_Wiki_manual_save_kit_v3.zip`.

### Current WILTY Wiki acquisition scope (2026-12-20)

- User selected the episode overview pages as the current target, not the full Transcript pages.
- Required overview fields: episode metadata, guests/teams, rounds, named statements and connections, final score, and raw Wiki outcome where present.
- Raw True/Lie is retained only as source metadata and must not be used for dialogue recovery.
- Added a browser-side MediaWiki Action API collector with a dedicated `只获取65个条目页` mode and a JSON bundle parser.
- Synthetic API-bundle test passed: overview metadata labels excluded; named statements extracted; missing pages recorded without forced inference.
- Current package: `outputs/WILTY_Wiki_overview_batch_kit.zip`.

### WILTY Wiki direct API completion (2026-12-20)

- Direct MediaWiki API acquisition completed for all 65 actual DOLOS-target programme pages: 65 / 65, 100% coverage.
- Raw per-page API JSON and wikitext are stored under `work/resources/wilty_wiki/overview_api_raw/`; revision IDs and timestamps are retained.
- Structured outputs contain 630 round items, 597 explicitly named items, and 279 guest/team rows.
- Confirmed one legacy mapping correction: DOLOS code `08x08`, YouTube `r_EYquoGsK0`, is actual WILTY `08x09`; YouTube oEmbed title and the four-person guest combination agree. Both legacy and actual codes are retained in outputs.
- `08x06` correctly records guest captain Greg Davies and a five-person guest/captain set.
- Wiki source typo `Sanjeev Bhaska` in `06x02` is preserved as raw source text and documented rather than silently normalized.
- `04x09` is a compilation page and legitimately lacks a standard result/final score.
- True/Lie remains raw source metadata only and is not used for dialogue recovery.
- Machine checkpoint: `work/wilty_wiki_overview_checkpoint.json`.

### Consolidated resource inventory (2026-12-21)

- Recounted the current assets from the actual CSV, HTML, ASS, SRT and JSON files.
- Current base scope: 65 actual programme episodes, 75 YouTube videos and 1,678 DOLOS samples.
- Subsaga: 47 episodes, 1,231 samples (73.36%), 24,549 timed subtitle events, 47 ASS and 47 SRT files.
- Forever Dreaming: 63 episodes, 1,607 samples (95.77%), 42,700 rows, 140 explicit speaker/action cues; missing 04x01 and 04x02.
- WILTY Wiki overview: 65/65 actual target episodes, 630 round items, 597 named items and 279 guest/team rows.
- YouTube oEmbed audit: 75/75 IDs returned metadata; playback remains unverified.
- DecepBench remains a methodological reference with no author-published transcript corpus found.
- New reader inventory: `outputs/DOLOS_resource_inventory_current.md`.
- New machine-readable source matrix: `outputs/DOLOS_resource_source_summary_current.csv`.
- A five-sheet live workbook was created with Summary, Source Matrix, Episode Coverage, File Index and Issues views.

