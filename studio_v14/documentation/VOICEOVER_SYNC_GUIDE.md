# Voiceover Sync Guide (V14)

## Audio policy reconciliation (read first)

The 2026-12-16 visual-only override (completely silent, no captions/text)
governs the **native AI cinematic route** and all test clips. For the **3D
studio route**, V14 §22–24 supersedes it **when the user supplies a
voiceover**: user voice + optional SFX/music + captions are then part of the
deliverable. If no voice is supplied, the 3D route stays silent/no-text
unless a test is specifically exercising sync/captions. Never invent a
voice (no unsuitable TTS) and never alter supplied voice speed/pitch.

## Tool

`studio_v14/audio_sync/voiceover_sync.py` — stdlib + ffmpeg/ffprobe only.

```bash
python3 voiceover_sync.py voice.m4a --transcript script_tamil.txt \
    --target 60 --out shot_timeline.json
```

- Duration via ffprobe; decode 16 kHz mono; RMS-energy silence segmentation
  (20 ms frames, adaptive threshold, pauses < 0.35 s merged as intra-sentence).
- Transcript: plain Tamil/English sentences, or the studio numbered format
  `1. [000.0s - 006.0s] …` (timestamps stripped; header lines ignored).
- Alignment: 1:1 when counts match; merges across smallest pauses when the
  voice has extra segments; splits longest segments (flagged `estimated`)
  when it has fewer. Estimated splits must be eyeballed before production.
- Output shot timeline JSON: per segment start/end/duration, narration,
  visual-beat placeholder (fill in during storyboarding), `label_cue`
  (start +0.3 s, or proportional cue-word position) and `arrow_cue`
  (midpoint). Exit code 2 + suggestions when audio exceeds `--target`:
  trim script / extend target / split / tighten pauses in CapCut.
  **Speed/pitch are never changed by this tool.**

## Validation (TEST19, 2026-12-17)

- Synthetic speech-like bursts at known boundaries: 5/5 segments detected,
  **0.000 s max boundary error** (clean pauses; real voice will be ±0.1–0.3 s).
- Real supplied voice (`Video_Project_6__5__0_2efh.m4a`, 1020.288 s):
  60 s window at 30 s → 13 phrase segments, voiced fraction 0.584.
- Tamil Yakhchāl 11-line script aligned to its known segment timings:
  11 shots, total 60.0 s, cues in bounds, Unicode preserved.
- Over-target case (15.3 s vs 10 s) correctly flagged with options.

## Captions

`studio_v14/captions/captions.py timeline.json --out captions.srt`
Tamil Unicode + English SRT, wrapped ≤32 chars/2 lines (use ≤22 chars/line
if burning in, to avoid libass re-wrapping). Optional burn-in via
`captions.burn_in()` — libass, Noto Sans Tamil (installed), mobile safe
margins at 1080×1920: FontSize 54, MarginV 140, MarginL/R 60, bottom-centre,
boxed. TEST19 verified SRT round-trip exact (Tamil 11 + English 5 entries)
and a burned 360×640 frame visually inspected: Tamil shaping correct.
Sidecar SRT remains the authoritative deliverable; burn-in only on request.

## Limits

Energy segmentation finds pauses, not words: no forced alignment/ASR.
Word-level cues are proportional estimates. Music/SFX under voice will
degrade segmentation — sync against the clean voice track, mix afterwards.
