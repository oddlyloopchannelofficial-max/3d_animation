# 3D Animation — Code-Based Educational Explainers

Professional stylized 3D educational explainer videos produced through a
reproducible code-to-video pipeline: procedural 3D modelling in Python,
deterministic keyframe/procedural animation, cinematic camera
choreography, soft cinematic lighting with contact shadows, frame-level
QA, and FFmpeg encoding.

This repository stores **source code and reproducibility materials only**.
Rendered MP4 files, frame sequences and caches are never committed
(see `.gitignore`); final videos are delivered separately.

## Layout

```text
3d_animation/
├── shared/
│   └── engine3d/            # reusable code-based 3D renderer
│       ├── geometry.py      #   chamfered boxes, lathes, extrusions, lofts
│       ├── materials.py     #   colour / specular / emissive / alpha
│       ├── renderer.py      #   perspective camera, Lambert+Blinn lighting,
│       │                    #   planar soft shadows, supersampled AA
│       └── animation.py     #   easing curves, exact-frame keyframe tracks
└── projects/
    ├── storm_truck_tornado/   # 60 s vertical, render_video.py + plan/script
    ├── underground_bunker/    # 60 s vertical, render_video.py + plan/script
    ├── 001_hydraulic_car_jack/
    │   ├── storyboard.json  # scene plan with exact frame ranges
    │   ├── config.json      # output + render configuration
    │   ├── requirements.txt
    │   ├── src/             # models, environment, animation, camera, render
    │   └── qa/report.md     # quality-assurance report
    └── 002_abs_braking_explainer
- `projects/003_abs_braking_premium_50s/` — 50 s premium regeneration with slow-motion mechanics, object-tracked arrows/labels (annotations.py) and rebuilt environment
- `projects/004_abs_braking_realistic_cinematic_50s/` — V4.0 sleeker car, larger labels, V4 timing, procedural SFX/
        ├── storyboard.json  # six scenes, exact frames, camera, captions
        ├── config.json      # output + renderer configuration
        ├── requirements.txt
        ├── src/             # OpenGL engine, models, animation, captions
        └── qa/report.md     # quality-assurance report
```

## Rendering engine note

The production VM does not have Blender installed, so no
Blender/Cycles/Eevee output is claimed. Earlier projects use the shared
`engine3d` software renderer (genuine 3D geometry, Lambert+Blinn
lighting, planar soft shadows, supersampled anti-aliasing). Project 002
uses a custom OpenGL pipeline (ModernGL + Mesa): PBR-style GGX materials,
PCF shadow mapping, HDR bloom, ACES tonemapping and clip-plane
cross-sections, with FFmpeg for H.264 encoding.

## Projects

| # | Project | Topic | Format |
|---|---------|-------|--------|
| — | `storm_truck_tornado` | Tornado Truck (storm-chaser upgrades) | 60 s, 720×1280, 24 fps, silent |
| — | `underground_bunker` | How Do Underground Bunkers Work? | 60 s, 1080×1920, 30 fps, silent |
| 001 | `001_hydraulic_car_jack` | How a Hydraulic Car Jack Lifts a Heavy Car | 25 s, 1920×1080, 30 fps, silent |
| 002 | `002_abs_braking_explainer
- `projects/003_abs_braking_premium_50s/` — 50 s premium regeneration with slow-motion mechanics, object-tracked arrows/labels (annotations.py) and rebuilt environment
- `projects/004_abs_braking_realistic_cinematic_50s/` — V4.0 sleeker car, larger labels, V4 timing, procedural SFX` | How a Car's ABS Prevents Wheel Locking | 30 s, 1080×1920, 60 fps, captions |
