# DOLOS WILTY source resource package

Generated: 2026-12-17 (Asia/Shanghai)

## Scope

This package only organizes source resources derived from `Dolos.xlsx`. It does not compare or modify Session, S-R, or IIU annotations, and it does not use truth/deception labels for dialogue recovery.

## Coverage

- DOLOS rows: 1678
- YouTube videos: 75
- Actual WILTY episode codes: 65
- Subsaga ASS/SRT episodes downloaded: 47
- Samples covered by Subsaga ASS: 1231 (73.3611%)
- Videos covered by Subsaga ASS: 52 (69.3333%)
- Parsed ASS dialogue events: 24,549
- Forever Dreaming indexed full-episode links: 63 / 65 mapped episodes

## Important limitations

- ASS style colours are retained exactly, including inline overrides, but the Actor field is empty in every downloaded episode. Colours must not be treated as fixed speaker identities without external evidence.
- WILTY Wiki is the second source. Series 3 Episode 1 is confirmed as an indexed, named-speaker transcript; its navigation points to Series 3 Episode 2. Direct automated retrieval is currently blocked by HTTP 403/connectivity, so candidate-page discovery and local-download status are separate fields.
- Forever Dreaming was discovered as an additional backup source. It has full-episode text for 63 mapped episodes and sporadic high-confidence `NAME:` / `NAME ACTION` cues, but most dialogue is unlabelled and it has no timestamps. Print URLs are retained separately.
- `parse_foreverdreaming_saved_html.py` parses a browser-saved completed page without inventing speakers: explicit cues are retained and every other line is marked `unattributed_text`.
- DecepBench documents clip-level Whisper transcripts with 10% manual validation, but no public transcript corpus was found in the checked author repositories, releases, or tags.
- Low/medium mapping cases are retained in the Unresolved sheet and are not silently forced.
- Different YouTube edits can have timing offsets from full BBC episode captions.

## Key files

- `manifests/video_mapping.csv`: one row per DOLOS YouTube video.
- `manifests/episode_sources.csv`: one row per mapped WILTY episode and source status.
- `manifests/wilty_wiki_manual_links.csv`: clickable candidate transcript/episode links for manual retrieval.
- `research/DecepBench_text_resource_findings.md`: paper/repository audit of DecepBench transcript availability.
- `manifests/foreverdreaming_links.csv`: additional full-episode transcript links discovered during source research.
- `parsed/subsaga_dialogue_full.csv`: complete parsed ASS events with timestamps, raw text, plain text, style and colour metadata.
- `parsed/subsaga_ass_styles.csv`: per-episode style definitions and event counts.
- `raw/subsaga/`: original downloaded ASS/SRT files.
- `checkpoint/CHECKPOINT.md`: resumable work checkpoint.
