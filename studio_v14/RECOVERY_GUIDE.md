# Render Recovery Guide (V14)

## Proven precedent — V11 (2026-12-16)

Service restart ~17:27 UTC killed the V11 render at segment 11 start
(frame 3300/3600; segments 0–10 complete, `seg_11` tmp 48 bytes). Resumed
~17:28 UTC: segments 0–10 skipped as complete, segment 11 rendered
(avg 1.682 s/frame), assembly finished ~17:41 UTC, independently
ffprobe-verified 60.000 s / 1080×1920 / 60 fps / 3600 frames. No valid work
was re-rendered. (Source: V11 `PROJECT_PROGRESS.md`, `REVIEW_LOG.md`,
`RENDER_MANIFEST.json` — 12×300-frame segments.)

## V14 system — `studio_v14/rendering/recovery.py`

Frame-level generalisation of the V11 segment approach:

- `FrameManifest(frames_dir, total, fps, segment_frames=300, config={...})`
  Config must include scene/renderer settings, camera path id and animation
  timing hash. Its SHA-256 (`config_hash`) is stored in
  `frame_manifest.json`; reopening with a different config **refuses** —
  frames from two scene versions can never be silently mixed.
- `record_frame(i)` after each frame: size + SHA-256, manifest written
  atomically (tmp + `os.replace`), so a kill loses at most the in-flight frame.
- `scan()` → valid / missing / corrupt. Corrupt = zero-size, bad PNG
  signature/IEND, or size/checksum mismatch (catches same-size corruption).
- `render_missing(render_one)` renders **exactly** the missing+corrupt
  frames (grouped by segment in the scan report), records each, and never
  touches valid frames.
- `assemble(out.mp4)` refuses if incomplete; otherwise encodes and
  ffprobe-verifies frame count, duration and resolution.

CLI: `recovery.py scan|plan|assemble --frames-dir … --total 3600 --fps 60
--config-json '{...}' [--out final.mp4]`

## Validation (TEST20, 2026-12-17)

120 synthetic frames (128×228, 12 fps, 4×30 segments). Damage simulated:
frames 35–44 + 119 deleted, frame 70 truncated, frame 5 byte-flipped at
same size. Scan found exactly missing=[35…44,119], corrupt=[5,70]; resume
rendered exactly those 13 frames; all 107 valid frames byte-identical
before/after; restored frames identical to originals; config-hash mismatch
refused; assembled MP4 ffprobe-verified 120 frames / 10.000 s.

## Operator procedure after an interruption

1. Do not delete anything. Check `ps` — is a render actually still running?
2. `recovery.py scan …` with the **original** config JSON.
3. Resume with the same scene code/config; only planned frames render.
4. Assemble; require `verified: true` before delivery.
5. If config legitimately changed, start a **new frames directory** —
   never force-mix. (There is deliberately no override flag.)
