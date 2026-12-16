# Project 005 Yakhchāl — Visual Quality Correction V2: validation tests

Full 45 s video was **not** re-rendered, per instruction. Three validation
clips were produced after 3 preview/inspect/fix rounds (r1–r3 sheets in
`previews/`) plus a final obstruction fix re-render of Tests B and C.

## Deliverables
| Test | File | Spec (ffprobe) | Size |
|---|---|---|---|
| A Human carrying ice | `~/workspace/your_files/TEST_A_Human_Carrying_Ice.mp4` | 4.000 s, 1080×1920, 60 fps, 240 frames | 3.61 MB |
| B Yakhchāl environment | `~/workspace/your_files/TEST_B_Yakhchal_Environment.mp4` | 5.000 s, 1080×1920, 60 fps, 300 frames | ~10.8 MB |
| C Ice + water macro | `~/workspace/your_files/TEST_C_Ice_Water_Macro.mp4` | 4.000 s, 1080×1920, 60 fps, 240 frames | ~3.8 MB |

Preview frames: `previews/final_{A,B,C}_*.png` (extracted from final MP4s),
`contact_sheet_tests.png`, `comparison_before_after.png`.

## GitHub assets (Step 1)
- Branch `codex-v8-studio-01` tip re-checked: `01ed4f0e` (V9 revise 130/700,
  2026-12-16) — unchanged, concurrent work untouched.
- `3d designs/asset_index.json`: 700 GLB + 50 packs, explicitly no hero approval.
- GLB download retry: `git ls-remote` to github.com timed out with no output
  (egress blocked); the GitHub connector is text-only. **No library GLB could be
  imported; no reuse is claimed for them.**
- Reused locally (verified in frames): MPFB2 male/female walk GLBs, env_assets
  displaced mountains + mountain texture, prod.py geometry/SFX/human loader,
  engine2 as base for the new `renderer_v2.py` (prod.py untouched).
- New/improved (14+): renderer V2 shading, procedural texture set (brick ×3,
  sand, earth, stone, fabric, ice, frost, palm leaf alpha, trunk, wood, clay ×2),
  palm leaflet-card system, displaced terrain, chamfered/jittered ice blocks,
  articulated carry pose, historical dress system, arch voussoirs, detailed
  basin/shade wall/houses, dust particles, blob contact shadows.

## Weakness-by-weakness evidence
1. **Humans** — Real MPFB2 face/eyes/brows/hands with fingers (suit prim
   retextured as robe, broken hair/suit textures replaced); fold-displaced
   tunic with woven trim, sash + knot + hanging ends, joint-following sleeves
   and baggy trousers, wrapped turban/scarf, beard. Carry pose solved
   numerically: bone overrides put wrists at (±0.25, 0.98, 0.36) local,
   stable across the 1 s walk cycle; block parented to wrist midpoint, hands
   grip lower sides, torso pitch, stride-matched speed (1.3 m/s vs 1.6 m/s
   cycle) to limit foot sliding. Evidence: Test A frames.
2. **Ice** — Chamfered subdivided block, internal fracture/bubble texture,
   frosted cap, fresnel rim, translucency wrap + backlight, clearcoat specular.
   No longer opaque blue plastic; still stylized, core faintly visible.
3. **Water/freezing** — Animated world-space ripple normals, sky reflection,
   irregular multi-strip ice sheet growing across the basin, crystal spikes at
   the freezing edge, melt puddle + droplets + drips on hero block (Test C).
4. **Palms/terrain/env** — 19 drooping fronds of alpha leaflet cards, ringed
   curved trunk, date clusters, dead-frond skirt; displaced ground, sand
   ripples/pebbles, rocks, grass tufts, clay vessels with painted bands,
   per-brick colour variation + mortar + bump, arched doors/windows with
   lattice, roof beams, buttresses, vents.
5. **Lighting** — Shadow map 1024/2×2 PCF → 1536 (2048 previews)/3×3 PCF +
   normal offset; blob contact shadows; hemisphere ambient + env reflection;
   GGX specular with per-material roughness/spec-boost; texture-luminance bump
   (cotangent frame); ACES retained. No true SSAO (no depth texture) — disclosed.
6. **Atmosphere** — Distance + height haze with sun inscatter, hazier
   mountains, dust particles, stronger sun glow/bloom.
7. **Grade** — Split tone (warm highlights / cool teal shadows), saturation
   lift reduced 1.10 → 1.04, gentle S-curve, vignette; brick/sand desaturated
   after r1 inspection.
8. **Camera** — A: medium close-up tracking, worker large, settlement behind.
   B: east-side arc, dome + basin + houses + palms, wall shadow side visible.
   C: low glide to hero block. Obstructions found in final frames (palm fronds
   in B mid-shot, vessel in C end-shot) were fixed and B/C re-rendered.
9. **Ten stages** — Shapes: detailed dome/arch/palm/human geometry (frames).
   Clay: neutral previews in round 1 (human probe + r1 sheets) drove fixes.
   Sun: warm directional + PCF shadows + contact blobs. Color: new PBR-ish
   texture set. People: articulated carry/walk. Air: haze + dust. Camera:
   continuous tracking/arc/glide, no building blocking hero action after fix.
   Effects: fresnel/translucency/ripple shaders. Audio: procedural wind/birds/
   steps/water/ice ticks, loudness-normalized. QA: 3 preview rounds + final
   frame extraction + ffprobe on every clip.
10. **GitHub reuse** — see Step 1 above; blocked download stated plainly.

## Performance (measured, this VM, some CPU contention)
- Bench before optimization (ss1.15, shadow2048/frame): A 2.37, B 2.75, C 2.56 s/frame.
- Bench after (ss1.0, shadow1536 every 2nd frame, signature-merged static
  214→fewer items, basin cache, vectorized dust): A 1.80, B 1.70, C 1.96 s/frame.
- Clip render averages (incl. scene build, label overlay, x264 pipe, first-cycle
  human skinning): A 2.57 (incl. 27.7 s first-frame static build; steady ≈2.3),
  B 1.91, C 2.10 s/frame. Scene triangles: A/B ≈385k (3 humans ≈278k), C ≈121k.
- **45 s extrapolation: 2700 frames × ~1.9 s ≈ 86 min render alone**
  (bench basis ~81 min). Previous video: 0.814 s/frame at lower quality.
  A full re-render inside the 120 min total budget is **not yet proven**;
  it needs pose-cache precompute across scenes, background-human decimation,
  cheaper label overlay, and shadow reuse. Quality vs. time decision required
  before committing to the full re-render.

## Honest limitations / self-assessment
- Still stylized semi-realistic, **not Zack-level photorealism**. Self-assessed
  ≈72–76/100 (up from ~62): humans, palms, brick, ice and grade visibly
  improved; remaining gaps: turban slightly oversized, face texture has a
  cheek mark, hands grip sides rather than palms-up underneath, trouser tubes
  segment at knees, water still fairly saturated/flat at grazing angles, ice
  sheet edge stylized, sky pale, mountains conical under haze, no DOF/SSAO,
  ground path rectangles faintly visible.
- Recommendation: tests justify a full re-render **only if** the ~86 min
  render (or an optimization pass first) is accepted; otherwise apply V2
  selectively to hero shots. Awaiting user verdict before re-rendering 45 s.
