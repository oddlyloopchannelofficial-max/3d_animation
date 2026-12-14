# QA Report — 003 ABS Braking Premium 50s (V3.0 regeneration)

## Output verification (ffprobe, `-count_frames`)

| Property | Target | Measured |
|----------|--------|----------|
| Duration | exactly 50.0 s | 50.000000 s |
| Frames | 3000 | 3000 (`nb_read_frames`) |
| Resolution | 1080×1920 (9:16) | 1080×1920 |
| Frame rate | native 60 FPS | 60/1, every frame rendered individually |
| Codec / pixel format | H.264 yuv420p | h264 (High) / yuv420p |
| Bitrate | 20–30 Mbps | 22.87 Mbps |
| Audio | none | no audio stream |
| Duplicate frames | none | 0 duplicate framemd5 hashes (master) |
| Black segments | none | `blackdetect` found none (master) |

The render master was encoded at CRF 11 (19.80 Mbps, just under target)
and re-encoded at CRF 10 to land at 22.87 Mbps; `src/render.py` now
encodes CRF 10 directly from raw frames.

## What changed vs 002 (30 s)

- 50 s / 7 scenes with slower educational pacing; selective slow motion
  in brake squeeze, sensor approach-to-lock and valve phases.
- New reusable annotation system (`src/annotations.py`): object-tracked
  golden arrows with animated draw-on, glowing endpoints and name
  labels — LOCKED WHEEL, BRAKE ROTOR, BRAKE CALIPER, BRAKE PADS,
  WHEEL SPEED SENSOR, ENCODER RING, ABS CONTROLLER - ECU,
  HYDRAULIC CONTROL UNIT, SOLENOID VALVE, BRAKE FLUID,
  HYDRAULIC PRESSURE. Max 2 labels at once, each held ~2–3.5 s.
- Hydraulic scene expanded to 10 s with three distinct phases
  (HOLD / REDUCE / RESTORE PRESSURE), slow valve cycling and flow dots
  that stop during HOLD and reverse during RESTORE.
- Environment rebuilt: branched trees with irregular multi-lobe
  leaf-textured canopies (6 variants), irregular bushes, roadside
  rocks; no repetitive spherical trees.
- Highlight softened: material preserved, fresnel-rim emphasis instead
  of solid yellow fill.
- Final comparison adds golden steering-path arrows (curved ABS path vs
  straight locked path).

## Inspection performed

- Six asset-group previews inspected (car 3/4/side/front, wheel,
  exploded brake, sensor, HCU + cross-section, environment).
- Scene previews at 23 representative frames across all 7 scenes,
  iterated: fixed overlapping SOLENOID/HCU labels, encoder-ring label
  placement, ECU arrow anchor, final pull-back cropping.
- Final MP4 contact sheet (every 150th frame, 20 tiles) inspected:
  problem → exploded brake with labels → sensor/encoder → ECU signal →
  HCU phases → ABS steering → comparison with path arrows; captions
  and labels readable, no overlap with captions, spelling verified.
- Accuracy: matched comparison conditions; no claim that ABS always
  shortens stopping distance or guarantees collision avoidance.

## Honest tool disclosure

Blender / Blender MCP unavailable in this VM (no Blender binary, GPU or
display); custom genuine-3D OpenGL pipeline (ModernGL + Mesa llvmpipe)
used instead. Manim 0.22.1, Librosa 0.11.0 and Rapier are installed and
verified but were not forced in (no charts/audio; deterministic
slip-ratio model). No native text-to-video generation.

## Known limitations

- Stylized rather than photorealistic foliage/sky/interior; glass is
  tinted transparency without refraction.
- Motion smoothness verified from sampled frames and deterministic
  curves, not full-speed viewing.
- QA images kept locally (git-ignored); only this report is committed.
