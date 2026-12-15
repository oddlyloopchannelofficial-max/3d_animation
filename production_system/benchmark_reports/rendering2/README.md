# Zero-Cost Rendering Optimization Round 2 — 2026-12-15

VM: 1.5 shared CPU cores, ~6 GB RAM, no GPU. Blender 5.2.5 headless Cycles.
Budget ₹0 permanent: no paid services, no personal hardware, no GitHub
Actions production rendering, no free-tier abuse.
Scripts: `bench2.py`, `resume_test.py`, `resume.sh`. PNGs in `results/`.

**Contention:** sibling agents rendered in parallel (load spikes to ~11).
Uncontended anchors: V5 16 spp 1080×1920 = 139.6 s, 540×960 = 37.8 s;
round-2 opt8 540×960 = 26.8 s (load ~0.5). Other round-2 wall times are
contended and labelled; 1080 estimates use pixel scaling from anchors.

## 1. Hybrid / baked lighting

- Baked combined lighting into ground/verge texture (1024², 16 spp):
  bake 168 s contended; subsequent frames 58–66 s at 540×960 contended —
  no measurable gain vs unbaked. Reason: ground is cheap diffuse; the hero
  car's glossy/glass path tracing dominates frame cost. Baking the
  environment does not rescue Cycles frame time. It remains useful only
  for a rasterizer route (already rejected on software GL).
  Status: VERIFIED WORKING, NOT USEFUL here.
- 720×1280 render + ffmpeg lanczos upscale + unsharp: upscale itself
  ~1.6 s CPU/frame. Crop inspection (`crop_native.png` vs
  `crop_upscaled.png`): upscaled frame is close — slightly softer wheel
  spokes/asphalt texture, glass noise similar. 720p = 44% of pixels →
  ~2.25× render saving (est. opt8 ~48 s/frame vs ~107 s native).
  Real-ESRGAN CPU: no torch installed; CPU inference at 1080×1920 is
  minutes/frame class — would erase the saving. NOT AVAILABLE/useful.
  Upscale route changes effective resolution — requires user approval,
  never silent.

## 2. Scene complexity management (540×960, 8 spp optimized)

| Config | s/frame | Note |
|---|---:|---|
| opt8 (8 spp+OIDN+paths+FastGI) | 26.8 | uncontended anchor |
| + texture cap 1K, clamp indirect 5, simplify, camera culling | 26.7 | no gain — scene already lean |
| threads FIXED 2 / 4 | 60.3 / 78.3 | contended + worse; keep AUTO |

Complexity tools help heavy scenes (vegetation/particles), not this one.
Instancing already used for vegetation in environment v2.

## 3. Frame economics (optimized config, single machine, estimates)

Per-frame anchors: opt8 native 1080 ≈ 107 s (26.8×4 pixel scale);
opt4 ≈ 70 s (round-1 ratio); opt8 720p ≈ 48 s. Wall time:

| Video | 60 fps | 30 fps | 24 fps |
|---|---:|---:|---:|
| 30 s @ opt4 1080 | 35 h | 17.5 h | 14 h |
| 50 s @ opt4 1080 | 58 h | 29 h | 23 h |
| 60 s @ opt4 1080 | 70 h | 35 h | 28 h |
| 50 s @ opt8 1080 | 89 h | 45 h | 36 h |
| 50 s @ opt8 720→upscale | 40 h | 20 h | 16 h |

Checkpointed/resumable PNG sequence VERIFIED: rendered frame 1, killed
mid-frame-2, `resume.sh` skipped existing frame, completed sequence,
ffmpeg assembled MP4 (ffprobe-verified). Production must run as
resumable chunks across sessions/days; no frame is ever lost to a crash.

## 4. Free compute research (no accounts created)

- Embree: bundled with Blender (`libembree4.so`), already accelerating
  Cycles CPU ray tracing. Nothing to enable.
- OIDN standalone binary: not installed; integrated denoiser already used.
- Sheep It: CONFIRMED REJECTED — paid in contributed machine time
  (points: earn 38/min, spend 10/min CPU), scenes sent to anonymous
  volunteers, negative balance pauses project. Conflicts with
  no-personal-hardware rule. (sheepit-renderfarm.com/faq)
- Kaggle free GPU: no card, ~30 h/week T4 — but terms limit to personal
  non-commercial use → REJECTED for monetized channel.
- Google Colab free: no card, T4 when available, unpublished quota, idle
  timeouts, intended for ML notebooks; requires user's Google account and
  manual session management — not autonomous, terms fit for commercial
  rendering unclear. NOT a production route; do not abuse.
- Modal/HF ZeroGPU: card required / 5 min/day Spaces-only. Big-cloud
  trials: card required. All REJECTED under ₹0/no-card policy.
- Conclusion: no legitimate free external compute for autonomous
  commercial production. The VM is the render farm.

## 5. Recommended zero-cost production workflow

- Previews/look-keys: 540×960 opt4–8 (13–27 s/frame class), stills first.
- Finals per scene: bright exterior/studio opt4–8 + OIDN + reduced paths
  + Fast GI + persistent data; macro/glass/interior/anatomy 8–16 spp.
- Render as checkpointed PNG sequences (`resume.sh` pattern), chunked by
  scene, assembled with ffmpeg; labels/captions as overlays (zero 3D cost).
- Realistic turnaround at benchmark quality, native 1080×1920:
  30 s/30 fps ≈ 17.5 h; 50 s/30 fps ≈ 29 h; 50 s/60 fps ≈ 58 h
  (opt4). Same-day full-length 60 fps is NOT achievable at ₹0 on this VM.
  Levers needing user approval: 30/24 fps, shorter duration, 720p+upscale
  (~2.25×), or accepting multi-day turnaround. Quality safeguards:
  never primitive heroes, inspect contact sheets per chunk, ffprobe specs,
  no frame duplication/interpolation passed off as native fps.

## Verdict

Zero-cost ceiling is measured, not assumed: optimization gives ~2× over
16 spp baseline (139.6 → ~70 s/frame opt4 class); baking/complexity/
threads/upscale-AI add nothing further except 720p+upscale (approval).
Best genuinely-free workflow = optimized Cycles + resumable chunked
rendering over 1–3 days per video depending on length/fps. Speed beyond
that cannot be achieved under ₹0 + no-personal-hardware + terms limits.
