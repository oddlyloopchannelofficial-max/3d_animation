# 003 — ABS Braking Premium 50s Explainer (V3.0)

Regeneration of `002_abs_braking_explainer` as a 50-second cinematic
educational animation: slower pacing, selective slow motion, rebuilt
environment (branched trees, irregular bushes/rocks, leaf-textured
foliage), softer material-preserving yellow highlights, and a reusable
object-tracked annotation system (animated golden arrows + component
name labels).

## Specs
1080x1920 (9:16), native 60 FPS, 3000 frames, exactly 50 s, H.264
yuv420p, 20-30 Mbps target, animated captions, no voiceover/music,
no watermark/logo/intro/outro.

## Structure
- `src/geometry.py` — procedural mesh builders
- `src/engine.py` — OpenGL renderer (PBR-style GGX, PCF shadows, HDR
  bloom, ACES, clip-plane cross-section, selective #FFD400 highlight)
- `src/materials.py` — procedural textures + material library
- `src/models.py` — six asset groups (car, wheel, disc brake, sensor,
  hydraulic unit/ECU, road environment)
- `src/animation.py` — 7-scene deterministic timeline, slip-ratio
  braking model, camera choreography, annotation schedule
- `src/annotations.py` — reusable object-tracked arrow/label system
- `src/captions.py` — animated educational captions
- `src/render.py` — preview frames / full render to FFmpeg
- `src/preview_assets.py` — Stage-1 asset quality-gate previews
- `storyboard.json`, `config.json`, `qa/report.md`

## Reproduce
```bash
xvfb-run -a -s "-screen 0 1280x1024x24" \
  ~/workspace/tools/manim-venv/bin/python src/render.py \
  --full abs-braking-premium-50s.mp4
# previews:
xvfb-run -a ~/workspace/tools/manim-venv/bin/python src/render.py \
  --preview 60,450,780,1260,1800,2220,2820
```

## Honest tool disclosure
Blender / Blender MCP are unavailable in the production VM (no Blender
binary, GPU or display), so rendering uses the custom genuine-3D OpenGL
pipeline above. Manim, Librosa and Rapier are installed and verified but
not forced into this project (no charts, no audio; deterministic
slip-ratio model gives clearer mechanical control). No native
text-to-video generation was used.
