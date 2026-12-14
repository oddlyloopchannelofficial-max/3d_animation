# 001 — How a Hydraulic Car Jack Lifts a Heavy Car

25-second silent stylized 3D educational explainer. Visual storytelling
only: no voiceover, music, subtitles, text overlays, logos or watermarks,
so narration and sound design can be added later.

**Format:** exactly 25.0 s · 1920×1080 (16:9) · 30 fps · 750 frames ·
MP4 H.264 yuv420p · no audio stream.

## Story (exact frame ranges)

| Scene | Frames | Time | Beat |
|-------|--------|------|------|
| 1 Problem | 0–119 | 0–4 s | Car in garage; a small upward force strains and fails to lift it |
| 2 Solution | 120–239 | 4–8 s | Hydraulic floor jack rolls in under the lifting point |
| 3 Exploded view | 240–389 | 8–13 s | Handle, saddle, arm, pistons, reservoir, valves, plates, wheels separate and reassemble |
| 4 Cross-section | 390–539 | 13–18 s | Handle pumps small piston; amber fluid flows through check valves; large piston rises with greater force (Pascal's principle) |
| 5 Practical lift | 540–689 | 18–23 s | Repeated pumping lifts one side of the car; suspension extends, wheel droops |
| 6 Final reveal | 690–749 | 23–25 s | Raised car and jack, wide hero shot |

8-frame cross-dissolves sit on scene boundaries. See `storyboard.json`
for camera, lighting and educational purpose per scene.

## How it is made

- `src/models.py` — reusable car, floor jack and cross-section mechanism
  (same model code in every scene: object lock).
- `src/environment.py` — garage and technical backdrop (environment lock).
- `src/materials.py` — locked palette and colour meaning
  (teal = car, red = jack, amber = fluid/input force, green = output force).
- `src/animation.py` — exact-frame choreography: force indicator,
  roll-in, staggered exploded view, pump cycles with fluid flow and
  check-valve balls, stepwise lift with exact saddle-to-sill contact.
- `src/camera.py` — slow orbit/dolly/low-tracking keyframe tracks.
- `src/render.py` — supersampled (1.5×) rendering, multiprocessing,
  FFmpeg H.264 encode.
- `../../shared/engine3d/` — the code-based 3D renderer (perspective
  projection, per-face Lambert + Blinn specular, planar soft shadows).

Blender is not installed in the production VM; per the brief's fallback
clause this genuine code-based 3D renderer is used instead. No
Blender/Cycles/Eevee claim is made.

## Reproduce

```bash
pip install -r requirements.txt   # numpy, Pillow; ffmpeg on PATH
python3 src/main.py preview       # preview stills into qa/preview/
python3 src/main.py render        # full 750-frame MP4 beside this README
```

The rendered MP4 and QA images are git-ignored; only source, storyboard,
config and `qa/report.md` are committed.
