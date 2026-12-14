# 002 — How a Car's ABS Prevents Wheel Locking

Premium 30-second vertical (1080×1920, native 60 FPS, 1800 frames) stylized
3D educational explainer, generated entirely from reproducible source code.
Silent, with professional animated captions and a selective golden-yellow
(#FFD400) highlight system that marks only the component being explained.

## Story

Problem → internal cause → detection → mechanical solution → successful
demonstration → final comparison (see `storyboard.json` for the exact
frame ranges, camera plan and captions).

## Pipeline

Blender is not installed in the production VM, so rendering uses a custom
genuine-3D OpenGL pipeline (ModernGL + Mesa llvmpipe, OpenGL 4.5, headless
under Xvfb): procedural geometry, PBR-style GGX materials with environment
reflections, PCF shadow mapping, clip-plane cross-section, HDR bloom for
the yellow highlight, ACES tonemapping and 1.25× supersampling. Frames are
deterministic functions of frame index and are piped to FFmpeg
(libx264, yuv420p). Vehicle motion integrates a slip-ratio braking model
at 600 Hz; ABS pressure cycling modulates deceleration and slip at 6.5 Hz.

## Layout

```text
002_abs_braking_explainer/
├── storyboard.json     # six scenes, exact frames, camera, captions
├── config.json         # output + renderer configuration
├── requirements.txt
├── src/
│   ├── geometry.py     # procedural mesh builders (loft, lathe, tube, ...)
│   ├── engine.py       # OpenGL renderer: shadows, HDR, bloom, tonemap
│   ├── materials.py    # material library + procedural textures
│   ├── models.py       # six asset groups: car, wheel, brake, sensor,
│   │                   #   hydraulic control unit, road environment
│   ├── animation.py    # 30 s timeline, slip model, camera choreography
│   ├── captions.py     # animated caption overlay
│   ├── preview_assets.py  # Stage-2 asset quality-gate previews
│   └── render.py       # preview frames / full render entry point
└── qa/
    └── report.md       # verification numbers, inspection notes, rubric
```

## Reproduce

```bash
# needs: Python 3.12, moderngl, numpy, Pillow, ffmpeg, Xvfb, Noto Sans
xvfb-run -a python src/preview_assets.py            # asset previews
xvfb-run -a python src/render.py --preview 30,210,540,720,1050,1650
xvfb-run -a python src/render.py --full abs-braking-explainer-30s.mp4
```

The rendered MP4 is not committed (source-only repository); it is delivered
separately and regenerates byte-for-byte from this source on the same
environment.
