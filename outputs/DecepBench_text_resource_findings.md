# DecepBench text-resource findings

Checked: 2026-12-17 (Asia/Shanghai)

## Paper identified

The intended paper is **DecepBench: Benchmarking Multimodal Deception Detection** (Braverman et al., SICon/ACL 2025), not the unrelated LLM benchmark named DeceptionBench.

- ACL Anthology: https://aclanthology.org/2025.sicon-1.3/
- Paper PDF: https://aclanthology.org/2025.sicon-1.3.pdf
- OpenReview: https://openreview.net/forum?id=NdL3PSmIyj
- Official author repository: https://github.com/EthanBraverman30/DecepBench--Benchmarking-Multimodal-Deception-Detection

## What the paper says about text

- The authors augmented the 1,675-clip DOLOS dataset with transcripts as a third modality.
- Audio was transcribed with Whisper.
- Ten percent of clips were manually validated; the paper reports word error rate below 5% for that validation subset.
- Disfluencies such as “um” and pauses were retained.
- Punctuation and capitalization were preserved.
- The transcripts were used for text-only BERT and zero-shot GPT-4/Gemini experiments and for lexical/linguistic feature extraction.

## Public-release check

The paper describes the transcript resource, but a public transcript file or clip-to-transcript table was **not found**.

Evidence checked:

- The official GitHub repository currently contains only `README.md` and `paper.tex` on its sole `main` branch.
- The repository has no releases and no tags.
- Its commit history contains README/paper changes only; no deleted transcript/data files were found in the visible history.
- A second repository under co-author Akhil Ganti contains a paper template, bibliography/style files and figures, but no DOLOS transcripts or processing code.
- GitHub repository search and Hugging Face/web searches did not identify an author-published DecepBench transcript dataset.
- The ACL paper and PDF do not provide a data-download or code URL.

## Practical conclusion

DecepBench confirms that a Whisper-based DOLOS text version was created and documents several preservation choices, but the authors have not publicly exposed the actual transcript corpus in the locations checked. It is therefore a methodological reference, not currently a downloadable text source.

Our Subsaga full-episode captions remain independently useful and more richly timed, but they are not identical to DecepBench’s clip-level Whisper transcripts. DecepBench transcripts may have been generated separately for each 2–19 second DOLOS clip, so their boundaries and wording may differ from full-program subtitles.

## Recommended follow-up

Contact the corresponding authors and request:

1. clip filename / YouTube ID / start-end mapping;
2. raw Whisper transcript per clip;
3. model/version and decoding settings;
4. the 10% manually validated subset and correction protocol;
5. whether pauses were stored as timestamps, tokens, or punctuation;
6. license and redistribution conditions.
