# Studio V14 — workstream C: audio sync, captions, recovery, performance, docs

Built 2026-12-17. ₹0, stdlib Python + ffmpeg/ffprobe only. Other V14
workstreams own character/environment/renderer quality; this tree must not
be used to claim visual-quality status.

## Structure

```
studio_v14/
  audio_sync/voiceover_sync.py   voice duration, phrase segmentation,
                                 transcript alignment -> shot timeline JSON
  captions/captions.py           timeline -> SRT (Tamil+English), round-trip
                                 validation, optional libass burn-in
  rendering/recovery.py          frame manifest, checksum scan, exact-missing
                                 resume, verified assembly
  rendering/PERFORMANCE_REPORT.md measured rates, 60s estimates, 2h breakers
  documentation/                 this README + guides below
  tests_production/test19_20.py  TEST19 sync/captions, TEST20 recovery
  tests_production/test_results.json + artifacts/   evidence
```

## Audio policy (reconciliation)

Visual-only/silent governs the AI cinematic route and test clips. On the 3D
studio route, V14 §22–24 applies **when the user supplies voiceover**:
voice + optional SFX/music + captions. No voice supplied → silent/no-text.
Never alter voice speed/pitch; never substitute unsuitable TTS.

## Quick start

```bash
# 1. sync supplied voice + script -> shot timeline
python3 audio_sync/voiceover_sync.py voice.m4a --transcript script.txt \
    --target 60 --out shot_timeline.json
# 2. captions
python3 captions/captions.py shot_timeline.json --out captions.srt
# 3. render with recovery (from production code)
#    FrameManifest(dir, 3600, 60, 300, config) -> render_missing(...) -> assemble(...)
# 4. after any interruption
python3 rendering/recovery.py scan --frames-dir frames/ --total 3600 \
    --config-json '{"scene":"...","camera":"...","timing_hash":"..."}'
```

## Recovery instructions (summary)

Don't delete frames. Scan with the original config (hash mismatch refuses
by design). Resume renders only missing/corrupt frames. Assemble only when
scan is complete; require ffprobe `verified: true`. Full procedure and the
proven V11 resume precedent: `RECOVERY_GUIDE.md`.

## Docs

- `VOICEOVER_SYNC_GUIDE.md` — sync + captions, TEST19 evidence, limits
- `RECOVERY_GUIDE.md` — manifest system, V11 precedent, TEST20 evidence
- `PRODUCTION_WORKFLOW.md` — 17-step future-video workflow
- `KNOWN_LIMITATIONS.md` — honest draft from V12 evidence
- `../rendering/PERFORMANCE_REPORT.md` — measured performance
