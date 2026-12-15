# Rendering Optimization and Engine Selection (V6.0, measured 2026-12-15)

Specialized skill under the universal master skill
(stylized_3d_explainer_video). Evidence:
`production_system_v5/validation/BENCHMARKS.md`,
`production_system_v6/rendering/README.md` (+ scripts/results).

## Machine reality

Ubuntu 24.04, AMD EPYC, ~1.5 shared CPU cores effective, ~6 GB RAM,
NO GPU. Blender 5.2.5 LTS headless, Cycles CPU, AgX, OpenImageDenoise.
Memory is not the constraint (~2.4 GB peak at 1080×1920); CPU is.
Parallel jobs contend heavily (load spikes 5–18) — benchmark uncontended
or label numbers contended. User hardware is forbidden for rendering.

## Measured baselines (sedan scene, uncontended, 1080×1920)

- Cycles 16 spp + OIDN: 139.6 s/frame, 2366 MB peak. Already clean for
  bright exteriors.
- Cycles 32 spp + OIDN: 256.2 s/frame (glass/shadow detail slightly better).
- Cycles 540×960 16 spp: 37.8 s/frame (preview scale).
- Adaptive sampling: no benefit at threshold 0.01 (256 vs 248 s off).
  Do not budget savings from it.
- Eevee (software Mesa rasterizer, enum BLENDER_EEVEE): 595.6 s/frame —
  REJECTED here. Quality near Cycles but 4.3× slower than 16 spp Cycles.
- three.js 0.187 headless SwiftShader: ~38–42 s/frame at 1080×1920,
  flat paint, weak shadows, aliasing — below benchmark, REJECTED here.
- Filament: INCOMPATIBLE (no GPU/Vulkan ICD). Babylon NullEngine renders
  nothing; headless-gl needs native GL. LuxCore: parity-class expected,
  AVAILABLE BUT UNTESTED, material-conversion cost — not a rescue.

## Optimized Cycles config (validated direction)

4–8 spp + OIDN + reduced light paths (max 4 / diffuse 2 / glossy 2 /
transmission 2) + Fast GI REPLACE + persistent data ON:
visually clean for bright exteriors (inspected), est. ~35–70 s/frame at
1080×1920 (~2–4× saving vs 16 spp baseline; estimate under contention,
re-benchmark per scene). Persistent data alone ~16% saving on animation.
Interior/macro/glass-heavy scenes need more samples — benchmark the real
scene, inspect PNGs, then commit. DOF off saves time but loses cinematic
depth; keep DOF for hero shots. Tiles are not a CPU lever. Volumetrics
are prohibitively slow — avoid.

## Production math (50 s reference; scale by script duration)

- Local optimized Cycles: 60 fps (3000 f) ≈ 33–58 h; 30 fps halves it.
  Same-day local full-length at benchmark quality: NOT feasible.
- Never duplicate/interpolate frames and call it native fps. Never
  silently downgrade spec; present measured alternatives for approval.

## Cloud GPU fallback (approval required before any purchase)

Modelled, not measured — small paid test (10–60 frames) required first;
confirm Blender 5.2.5 support per provider.
- DIY RTX 4090 rental: RunPod Community ~$0.34/h, vast.ai ~$0.47/h;
  est. 3.3–5.8 GPU-h and ~$1–5 compute per 50 s/60 fps video at 16 spp
  (min deposits $10/$5). At 64 spp ~$5–15.
- Managed farms (GarageFarm/Fox/RebusFarm): ~$5–30 at 16 spp, ~$25–60 at
  64 spp; trial credits may cover tests (monetized-output trial terms
  unverified). RenderStreet One $59.97/mo unlimited CPU only wins at volume.
- AWS/GCP L4 spot ~$3–7 but GPU quota request required first.
- Sheep It: not viable (contributed machine time; files to volunteers).
- Workflow when approved: package .blend + assets (license-checked),
  chunk frame ranges, PNG sequence return, ffmpeg assembly locally.

## GitHub Actions — do not use as render farm

Terms review 2026-12-15: chunked production rendering on GitHub-hosted
runners implicates excessive-usage / unrelated-activity /
disproportionate-burden clauses — gray area leaning prohibited; risk is
Actions restriction up to account suspension. Small single-job benchmark
workflows (few frames, timeout, standard runner) are defensible; sustained
production rendering is not. Never risk the user's account for compute.

## Hybrid routing per scene

- Hero exterior/character/anatomy/macro cutaway: Cycles quality; cloud GPU
  for finals when approved, local for previews/stills/look keys.
- Diagrams/labels/arrows/captions: compositor/ffmpeg overlay on Cycles
  frames (no extra 3D cost). Annotation glow: emissive geometry + PIL
  bloom post (Blender compositor exits headless without libEGL/GPU).
- Simple studio turntable: optimized Cycles local feasible for short clips.
- Manim inserts for exact math/data; Rapier for true physics; both cheap.
- Rasterizers (Eevee/three.js/Filament) only if a GPU is rented, and even
  then Cycles for final benchmark quality.

## Render discipline

PNG sequences with frame-range resume (`-s/-e/-j`), checkpoint per chunk,
preview at 540×960 before finals, contact-sheet inspection, ffprobe every
reported number, state s/frame + total estimate before starting, report
contention when numbers are inflated.
