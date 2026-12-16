# 005_yakhchal_ice — How Ancient People Made Ice in Deserts

45 s, 1080×1920, native 60 fps (2700 frames) educational 3D explainer about
the Persian yakhchāl ice-making/storage system. Tamil captions + SFX + SRT;
voiceover to be added in CapCut from `05_narration_script_tamil.txt`.

## Reproduce
Requires the shared production pipeline in `../shared_prod/prod.py`
(ModernGL engine2, MPFB2 human GLBs, env_assets) and the renderer venv:
```
xvfb-run -a ~/workspace/tools/renderer-venv/bin/python scene.py          # full render
xvfb-run -a ~/workspace/tools/renderer-venv/bin/python scene.py preview 2 8 16 24 32 41
xvfb-run -a ~/workspace/tools/renderer-venv/bin/python scene.py clay 8 32
```
Render is checkpointed in `render/seg_*.mp4` (450 frames each); existing
segments are skipped on resume. Final MP4 is written to
`~/workspace/your_files/05_How_Ancient_People_Made_Ice_In_Deserts.mp4`,
then re-encoded CRF22 + loudnorm for chat playability (<30 MB).

## Reusable assets in scene.py
- `yakhchal_sectors()` — domed ice house in 12 angular sectors (cutaway-ready)
- `chamber_items()` — underground pit, strata section, stacked ice + straw
- `shade_wall_items()`, `basin_items()`, `channel_items()`
- `ice_block()` — layered translucent ice with frost texture + bright edges
- `person()` — GLB human + historical robe/sash/turban/cap/scarf
- `pick_tool()`, `vessel()`, `colored_arrow()` (thermal visualization)
- Procedural textures: mud-brick, frost, strata, sand, earth, stone, wood, water
- Season/lighting interpolation (`ENV_KEYS`, `apply_env`), Spidercam spline

Licenses: all geometry/textures original procedural code; human models are
the project's MPFB2 CC0-based validated assets; mountain displacement from
project env_assets. No paid assets. Budget ₹0.
