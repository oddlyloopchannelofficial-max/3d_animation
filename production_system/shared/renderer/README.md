# Hybrid rasterizer comparison — 2026-12-15

## Yesterday (2026-12-14, ABS V4.0) — verified from source/logs
- Engine: custom ModernGL OpenGL, Mesa llvmpipe software, Xvfb headless (`projects/004.../src/engine.py`, 646 lines).
- Shading: GGX-ish specular + clearcoat lobe, hemisphere ambient, analytic env-gradient reflections (no HDRI), 1536px shadow map 2x2 PCF, fog, bloom, ACES, supersample 1.25, single albedo texture slot, no normal/roughness maps, no GI/AO/DOF, no GLB import, no skinning. Models procedural primitives/lofts — root cause of rejected quality.
- Output: 1080x1920, native 60fps, 3000 unique frames (config.json + ffprobe nb_frames=3000; render.py renders every frame index, no duplication/interpolation).
- Time: full_render.log 2778s total incl. x264 encode = **0.93 s/frame**.
- Why Cycles is 40-150x slower: path tracing (16-256 samples/pixel, GI bounces) vs single-pass rasterization (1 sample/pixel). Different algorithm class, not a settings issue.

## Upgraded rasterizer prototype (this folder)
Reused yesterday's engine (engine2.py: shadow 1024, backface culling, dynamic VAO for skinned meshes) + new glTF loader (`hybrid_render.py`: geometry, node transforms, PBR factors, base-color textures, clearcoat heuristic) + CPU skinning/animation (`skinning.py`: joints/weights/IBM, TRS keyframe sampling with slerp).
Note: parallel agents contended CPU during all measurements (load 4-19); times inflated vs uncontended.

| Benchmark | Res | Avg s/frame | Quality inspection |
|---|---|---:|---|
| Sedan GLB (138k tris, 94 items) | 1080x1920 | ~1.6-2.0 steady (4.68 first contended) | Professional geometry/interior/wheels; paint flat saturated blue, sky blown, glass washed, weak contact shadow. Below Cycles validation_01 (HDRI reflections, GI, DOF). |
| Dog walk skinned (12k verts, 49 joints) | 540x960 | 0.49-0.53 avg, 0.78 worst (incl skinning+encode) | Walk pose correct; texture artifacts on paw/belly (atlas regions), no fur. |
| Dog still | 1080x1920 | 1.01-1.30 steady | Same as above. |
| Human walk skinned (MPFB export, 41k verts) | 540x960 | 1.17-1.23 avg | **Skinning pose correct** (stride/arm swing) but **materials broken**: pink legs, white hair strands, suit fragment. MPFB node-graph materials don't export cleanly to glTF PBR; needs Blender material baking + proxy/hair cleanup before production. |
| Human still | 1080x1920 | 1.40-1.89 steady | Same material defect. |
| Brake GLB macro | 1080x1920 | 1.52-1.68 steady | Merged CC0 model, plain (same limitation as Cycles assessment). |
| World scene (sedan+dog+human+46 trees+8 houses+5 birds, 226 items, 250k tris, spidercam, slow-mo, highlight+label) | 540x960 | 1.54 avg, 2.92 worst, peak RSS 2.1GB | Living scene works; cone trees/box houses primitive, camera framing rough. Environment assets are the quality bottleneck, not renderer. |
| World still native | 1080x1920 | 1.78-2.49 | — |
| World still 720x1280 | 720x1280 | 0.86-1.44 | + lanczos upscale 2.09s PIL (ffmpeg scale would be ~0.05-0.2s; PIL number not production-representative). Crop comparison: hybrid_world_native_vs_upscale_crop.png — upscale visibly softer on edges/textures. Comparison only; user approval required. |

Anatomy benchmark: not rendered in rasterizer (Z-Anatomy heart export + material setup pending; technique identical to brake static GLB, expected ~1.5s/frame). Labelled untested.

## Comparison table
| Pipeline | s/frame 1080x1920 | GI | Reflections | Shadows | DOF | Skinning | Quality |
|---|---:|---|---|---|---|---|---|
| Yesterday engine, procedural models | 0.93 (incl encode) | No | Env gradient | PCF | No | No | Rejected primitive |
| Upgraded rasterizer, pro assets | ~1.3-2.0 contended; est ~0.9-1.3 uncontended | No | Env gradient | PCF | No | Yes (CPU) | Semi-realistic geometry, flat-ish lighting |
| Cycles optimized 4-8spp | 35-70 est | Yes | HDRI true | Soft raytraced | Yes | Yes (Blender) | Benchmark-level stills |
| Cycles 16spp | 139.6 | Yes | Yes | Yes | Yes | Yes | Benchmark |
| three.js SwiftShader | ~38-42 | No | IBL | Shadow map | No | Yes | Flat, below benchmark |

## Verdict — 120-min / ≤1.1s-per-frame target
- Render budget: 3000 frames x 1.1s = 55 min render, leaving ~65 min for prep/QA/encode/captions/SFX. Tight but arithmetically possible ONLY if uncontended rasterizer holds ≤1.1s/frame.
- Measured contended: 1.3-2.0s/frame full-res → 65-100 min render alone. Uncontended estimate ~0.9-1.3. **Target not yet proven**; needs uncontended benchmark + optimizations: merge sedan draw items (94→~20 by material), GPU skinning or buffer-update instead of VAO re-upload, HDRI env texture (quality + no cost), shadow map reuse for static env, fragment shader trim, texture downscale.
- Quality ceiling: rasterizer with pro assets = clean semi-realistic, clearly above yesterday, clearly below Cycles/Zack benchmark in lighting/reflections/GI/DOF/fur/skin. Human materials currently broken — make-or-break fix is Blender-side baking.
- Recommended production config (₹0): rasterizer primary at native 1080x1920 ss=1.0, shadow 1024, merged materials, baked human/animal materials, HDRI env; Cycles only for hero stills/thumbnails. 720p+upscale only with user approval. Time budget for 50s: prep/assets 25m, animation/camera 20m, render 55m (at target), QA fixes 10m, captions/SFX/encode 10m = 120m. Any re-render round breaks budget — preview QA at 540x960 mandatory before final.
- Engineering to productionize: material baking pipeline, draw-call merging, dynamic buffer skinning, HDRI env, annotation arrows/labels (label verified, arrow from yesterday engine), environment asset quality (licensed trees/houses), uncontended benchmark.
