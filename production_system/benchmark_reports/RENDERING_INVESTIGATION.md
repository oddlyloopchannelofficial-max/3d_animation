# Rendering Performance Investigation — V6.0

Date: 2026-12-15. VM: Ubuntu 24.04, AMD EPYC, 1.5 shared CPU cores effective,
~6 GB RAM, **no GPU**. Blender 5.2.5 LTS
(`~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender`).

**Contention warning:** parallel validation agents were rendering on the same
cell during these tests (load average spikes 5–18). Absolute times below are
inflated vs the uncontended V5 baseline (Cycles 1080×1920 16 spp = 139.6 s,
540×960 16 spp = 37.8 s). Use ratios/order-of-magnitude, not exact seconds.
Scripts: `cycles_opt_bench.py`, `run_cycles_opt.sh`, `persistent_test.py`,
`three-test/` (three.js 0.187 + chrome-headless-shell SwiftShader).
Raw logs + PNGs in `results/`.

## 1. Cycles optimization (validation-01 sedan scene, 540×960, OIDN)

| Config | Render s (contended) | Start load | Quality vs 16 spp |
|---|---:|---:|---|
| base16 (16 spp, thr 0.01, bounces 8) | 138.9 | 18.7 | baseline |
| spp8 | 118.4 | 2.5 | clean |
| spp8 + reduced paths (max4/diff2/gloss2/trans2) | 114.2 | 0.3 | clean, visually ≈ baseline |
| **spp4 + reduced paths + Fast GI (REPLACE)** | **81.6** | 15.9 | clean at 540p; slight glass noise |
| spp16 adaptive thr 0.05 | 183.6 | 6.8 | clean (time = contention noise) |
| spp8 + paths + DOF off | 99.0 | 0.3 | clean, loses cinematic DOF |

Findings:
- 4–8 spp + OIDN + reduced light paths + Fast GI is visually clean for this
  bright exterior scene (inspected PNGs). Estimated uncontended 1080×1920:
  ~35–70 s/frame vs 139.6 s baseline (**~2–4× saving**, estimate, not
  measured cleanly). Interior/macro/glass-heavy scenes will need more spp.
- Adaptive threshold 0.05: no reliable benefit measurable under contention;
  V5 already showed adaptive ≈ neutral at 32 spp.
- Tiles: auto-tile 2048 default; not a lever on CPU.
- Persistent data (3-frame 540×960 spp8+paths animation): OFF 411.6 s vs
  ON 345.5 s total (**~16% saving**, contended, directional). Keep ON for
  animation; does not change order of magnitude.
- Even at an optimistic 40 s/frame: 3000 frames = 33 h; 1500 = 17 h.
  **Optimization alone does not make 50 s/60 fps same-day local.**

## 2. Real-time rasterizer: three.js headless (measured)

three.js 0.187, chrome-headless-shell, ANGLE/Vulkan **SwiftShader** (software),
sedan GLB (278k triangles), PBR + RoomEnvironment IBL, directional shadow
2048, ACES, antialias.

- 1080×1920 steady frame: **~38–42 s/frame** (warmup frames 76.5/42.7/38.6 s;
  first frame includes shader compile). 540×960: 32–46 s/frame
  (vertex/shadow bound, resolution barely matters).
- Quality (`results/three_sedan_540x960.png`): flat paint, weak contact
  shadow, no GI/DOF/reflection detail, visible aliasing — **below benchmark**.
  Would need baked lighting/AO + post chain to approach Cycles look, and
  per-scene bake time.
- Verdict: **NOT a production route on this VM.** Only ~3–4× faster than
  Cycles 16 spp at much lower quality; 3000 frames ≈ 32 h. On a real GPU it
  would be real-time — but there is no GPU here. Same conclusion as Eevee
  software (595.6 s). Babylon.js NullEngine does no rendering; headless-gl
  needs native GL — neither changes the software-rasterizer reality.
- Google Filament: no Vulkan ICD/lavapipe installed (`/usr/share/vulkan/icd.d`
  absent), prebuilt tools target GPU/display. Research-only verdict: Filament
  is an excellent PBR rasterizer **on GPU**; on CPU software Vulkan it would
  face the same vertex/fragment cost as SwiftShader. Not installed — no
  measurable benefit expected in-environment. Status: INCOMPATIBLE (no GPU).

## 3. LuxCore (research)

BlendLuxCore 2.11 supports Blender 5.2 LTS; OIDN integrated. No credible
modern CPU head-to-head vs Cycles; expected ~0.7–1.5× Cycles speed
(unverified), strengths in caustics. Material conversion cost, weaker
Geometry Nodes/hair parity. **Not a performance rescue.** Test only for
caustics-heavy shots. Status: AVAILABLE BUT UNTESTED.

## 4. Cloud rendering (research, no purchases/accounts)

Full provider table in final report. Summary for 3000 frames @16 spp-equiv:
- **DIY RTX 4090 rental: ~$1–5 compute** (RunPod Community $0.34/h,
  vast.ai ~$0.47/h; min deposits $10/$5). Est. 3.3–5.8 GPU-h at 4–7 s/frame
  (modelled 20–30× speedup; per-frame overhead dominates at 16 spp).
- Managed farms: ~$5–30 (GarageFarm/Fox/RebusFarm; $25 trials may cover
  tests or the whole job — trial terms for monetised output unverified).
  RenderStreet One $59.97/mo unlimited CPU wins only at volume/high spp.
- AWS/GCP L4 spot ~$3–7 but GPU quota request required first.
- Sheep It: not viable (paid in contributed machine time; personal hardware
  forbidden; files to anonymous volunteers).
- At 64 spp: DIY ~$5–15, farm ~$25–60 per 50 s/60 fps video.
- **All figures modelled, not measured.** A paid 10–60 frame test on the
  chosen provider is required before committing. Paid services need user
  approval. Blender 5.2.5 support must be confirmed at Fox/RebusFarm.

## 5. Hybrid strategy

| Scene type | Route |
|---|---|
| Hero exterior, character, anatomy, macro cutaway | Cycles (quality) — cloud GPU for final, local for previews/stills |
| Diagram/labels/arrows/captions | Compositor/FFmpeg overlay on Cycles frames (no extra 3D cost) |
| Simple studio/product turntable | Cycles 4–8 spp + Fast GI local feasible for short clips |
| Real-time rasterizer (three.js/Eevee/Filament) | Only if a GPU environment is rented — then Eevee/three.js could preview; final still Cycles for benchmark quality |
| Baked lighting | Useful for static environments in rasterizer route; irrelevant while Cycles-on-cloud is cheap |

Production math (50 s): local optimized Cycles ~33–58 h @60 fps (no);
cloud 4090 ~3–6 h wall single-GPU, parallel chunks faster, ~$1–5 @16 spp.
30 fps halves both.

## Verdict

The performance problem is **not solvable in-environment** at benchmark
quality: Cycles optimization gives ~2–4×, software rasterizers are slow and
lower quality, LuxCore is parity-class. It **is** solvable legitimately with
paid cloud GPU at surprisingly low cost (~$1–5/video at 16 spp DIY, plus
minimum deposit), pending user approval and a small paid validation test.
Spec change (30 fps) halves cost/time but is not required if cloud is approved.
