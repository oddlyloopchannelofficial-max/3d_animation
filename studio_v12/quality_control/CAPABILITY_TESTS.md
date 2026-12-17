# V12 Capability Tests 01–10 — plan + pass criteria (Sec37)

Status: **scene builder written, dry-run verified, NOT rendered** (2026-12-16
night; V11 render owned the slot). No test has passed or failed yet — every
asset below is still provisional with **zero hero approvals**
(`asset_import/YAKHCHAL_CANDIDATES.md`). These tests are the visual-inspection
pass that promotes/demotes them. Do not invent scores; record PASS / FAIL /
BLOCKED per criterion with the preview still that proves it.

Code: `quality_control/capability_tests.py` (builders `build_test_01..10`,
`TEST_SPECS`, runner CLI). Stack: `renderer_v3` + `glb_loader_v3` + imported
Yakhchāl assets; `character_v3` is used automatically if it appears in
`character/` (defensive adapter, documented protocol in the module docstring),
otherwise the imported human GLBs are posed directly. Baseline
`assets_v2` textures/geometry are opt-in (`--assets-v2`) because importing it
pulls `prod.py` and its 1024px texture generators are CPU-heavy; lightweight
procedural equivalents are the default. The yakhchāl dome is procedural
(quality_v2 profile — no domed building exists in the library) with the
MAT_018 adobe PBR zip; water uses MAT_026. ORM packs feed both AO (R) and
metallic-roughness (G/B) slots.

## How to run (when the render slot is free)

```bash
cd ~/workspace/3d_animation/studio_v12/quality_control
PY=~/workspace/tools/renderer-venv/bin/python
$PY capability_tests.py --mode list
$PY capability_tests.py --test all --mode dry-run --json /tmp/dry.json  # no GL
xvfb-run -a $PY capability_tests.py --test 1 --mode preview   # stills + sheet
xvfb-run -a $PY capability_tests.py --test 1 --mode clip      # resumable -> mp4
xvfb-run -a $PY capability_tests.py --test 8 --mode bench     # profile_sync
```

- All clips: **1080×1920, native 60 fps**, 2–4 s (2220 frames total for 01–10).
- Preview mode renders each test's preview still times (Test 08: all 6
  variants on one locked frame) + `contact_sheet.png` + `preview_stats.json`.
- Clip mode renders in 60-frame segments (`--segment-frames`), frame JPGs +
  per-segment manifest JSON with per-frame build/render timings and renderer
  pass timings/stats; existing frames are skipped, so an interrupted run
  resumes. Encodes `capability_test_NN.mp4` (x264 CRF18) if ffmpeg exists.
- Bench mode: `profile_sync=True`, mean/median/p95 + 3600-frame extrapolation
  labelled ESTIMATE.
- Rendering refuses to start while `studio_v12/RENDER_LOCK` exists
  (`--ignore-render-lock` overrides — do not use during a production render).
- Output: `quality_control/capability_output/test_NN/`.

Recommended order (cheapest information first, sequential — never parallel
heavy renders): **08 preview** (lighting defaults) → **01 preview** (human
hero/midground verdict) → **04 preview** (camel hump/gait) → **03** (garment
fit) → **05/06** (architecture/environment distances) → **07** (ice macro) →
**02/09/10 clips** (motion/camera/educational) → bench the heaviest (09) →
only then commit the 60 s Yakhchāl render settings. Fix-and-repreview per
test before moving on (preview-inspect-correct-reinspect).

## Dry-run evidence (2026-12-16, no GL context created)

Scene construction at every preview time, counts only. Wall time was inflated
by V11 CPU contention; build itself is light.

| Test | Clip | Items | Instances | Triangles |
|---|---|---:|---:|---:|
| 01 Portrait | 3 s / 180 f | 53 | 53 | 133,968 |
| 02 Walk/turn/lift/carry | 4 s / 240 f | 245 | 270 | 254,920 |
| 03 Clothing bend/walk | 4 s / 240 f | 196 | 196 | 144,840 |
| 04 Camel walk | 4 s / 240 f | 66 | 71 | 141,614 |
| 05 Architecture | 4 s / 240 f | 217 | 242 | 200,582 |
| 06 Environment | 4 s / 240 f | 162 | 202 | 138,614 |
| 07 Ice/water macro | 3 s / 180 f | 73 | 73 | 33,398 |
| 08 Lighting/AO/shadow | 3 s / 180 f | 199 | 204 | 114,816 |
| 09 Spidercam + DOF | 4 s / 240 f | 264 | 289 | 257,580 |
| 10 Educational/cutaway | 4 s / 240 f | 355–357 | 360–362 | ~133,400 |

Measured bounds while building (dry-run, identity pose): human1
0.82×1.73×0.49 m, human2 0.72×1.60×0.42 m, robe hem y=0.11 m, camel
0.81×2.67×2.87 m (length axis = local Z; builder rotates it to walk +X),
windcatcher 11.09×9.10×15.95 m with footprint centre offset +2.43 m in local
Z (re-centred in code), palm 6.19×11.65×5.58 m (crown offset re-centred),
dunes 150×9.64×150 m. Facing axes (human front, camel head end, house front)
remain **unverified** — first preview of 01/04/05 must confirm and adjust
`ASSET_YAW` in the builder if reversed.

Unit checks done without GL: `py_compile`; `--list`; dry-run all 10;
label/arrow overlay + contact sheet on a synthetic frame; Test-08 variant
application (AO/blob) without mutating the base scene; spec sanity
(durations, preview times, criteria present). **Not done:** any render,
preview still, clip, bench, or visual judgement.

## The ten tests

Each entry: purpose → clip/previews → pass criteria → defect-inspection
points. The same data lives in `TEST_SPECS` so reports can be generated.

### 01 Human portrait close-up — 3 s, previews 0.2/1.5/2.8 s
HUM_IND_001 + robe (Observe), HUM_IND_002 + tunic soft behind, DOF f/≈10px,
slow arc/push at head height. Decides hero vs midground (face textures are
only 96–128 px).
- PASS: eyes read as eyes by material name (no leather/hair-eye bug class);
  brows/lashes present, teeth/tongue hidden; skin without cheek-mark relief
  or plastic spec; hair silhouette clean; robe collar clear of jaw; hero
  sharp / background soft without DOF halo; facing axis + presentation
  recorded.
- INSPECT: eye materials, face softness at 1080 wide, neck seam, hair/scalp
  gap, skin bump relief.

### 02 Walk / turn / lift / carry — 4 s, previews 0.5/1.4/2.3/3.5 s
Walk in → turn → Bend-lift ice → carry out (tunic). Ice `cast_shadow=True`
on BLEND material.
- PASS: feet plant, no visible slide; turn shows weight shift; block leaves
  ground only when hands arrive; palms contact block (record any gap
  honestly — GLB fallback has no IK); torso counter-leans; no joint collapse.
- INSPECT: stride-vs-ground speed (Walk cycle 1.2 s), hand–block contact,
  hem-vs-shin in Bend, block float/sink.

### 03 Clothing bend / walk — 4 s, previews 0.6/1.8/2.8/3.8 s
Robe on human1 vs tunic on human2, Bend then Walk toward camera. Same
20,616-tri template; hem height is the only difference.
- PASS: garments track hosts with no lag/offset; default clothing
  (veshti/cotton/twill) fully hidden; Bend deforms without tearing/clipping;
  hem clears feet each stride; cloth materials read as cloth; robe/tunic
  length difference readable.
- INSPECT: which host garments were tailored on, torso z-fighting,
  sleeve/arm intersection, template repetition (needs colour variation).

### 04 Camel walk (ANM_018) — 4 s, previews 0.3/1.3/2.6/3.7 s
Walk 1.30 s loop at assumed 1.35 m/s, handler for scale, matka load, foot dust.
- PASS: **one hump** (two = FAIL for Persia); pacing gait; feet contact
  without float/sink/slide; 2.65 m head reads right vs 1.74 m handler; neck/
  tail deformation smooth; load clear of hump; head-end axis confirmed.
- INSPECT: hump count first, knee direction (Limb/Shank/Foot only),
  128–256 px textures at tracking distance, missing ear/toe detail.

### 05 Architecture — 4 s, previews 0.2/1.6/2.8/3.8 s
Procedural dome hero (adobe MAT_018) + 2× windcatcher houses + palms/props,
rising arc. House is 2,976 tris / 96 px textures — silhouette grade.
- PASS: dome/buttresses/arch door read at hero distance; adobe tiles without
  obvious repeat/stretch; windcatcher readable; **record the closest camera
  distance at which the house still holds**; shadows ground both buildings;
  prop glaze not glossy-modern.
- INSPECT: house up close, adobe seams on lathe UVs, dome apex pinching,
  house facing axis.

### 06 Environment — 4 s, previews 0.2/1.5/2.7/3.8 s
TER_016 dunes backdrop, 9 instanced PLT_005 palms, procedural mountains,
fog 0.0085 + dust.
- PASS: FG/MG/BG separate by haze without washout; fronds alpha-test clean
  and cast frond shadows; instancing = 1 draw/prim with variety hiding
  repeats; dunes blend to ground with no horizon seam; mountains not cones;
  dust subtle.
- INSPECT: 64 px palm textures / reverse-face leaf webs, dune texture
  stretch, fog-vs-sky colour, palm bases on displaced ground.

### 07 Ice / water macro — 3 s, previews 0.2/1.2/2.2/2.8 s
Layered ice block, MAT_026 water, growing sheet (15%→75%), crystal spikes,
droplets, DOF focus pull. Successor to Quality-V2 Test C.
- PASS: ice translucent/frosted with internal structure, not blue plastic;
  water sky-reflecting with moving ripple, not flat saturated blue; sheet
  edge irregular; droplets catch specular; focus pull smooth; block shadow
  grounds it.
- INSPECT: inner-core box visibility, water/sheet alpha sorting, ripple
  scale, bloom on frost.

### 08 Lighting / shadow / AO comparison — 3 s, locked frame t=1.5 s
Six variants: AO off/on × shadow 1024/1536/2048, AO-on-no-blob, AO-on-low-sun.
Preview mode renders the grid; clip mode slices variants over time.
- PASS: depth AO (honestly not SSAO) darkens contacts without halo/over-
  darkening; shadow size chosen from measured ms/frame + edge quality; blob
  shadows kept only if AO alone floats the feet; no acne/peter-panning;
  one exposure holds skin+brick+ice.
- INSPECT: AO halo at depth discontinuities, shadow swimming on dolly
  (texel snapping), AO+blob double-darkening, low-sun shadow-radius clipping.
- Output decides production defaults: AO on/off+strength, shadow size,
  blob policy. Record numbers, not impressions.

### 09 Camera Spidercam + DOF focus pull — 4 s, previews 0.2/1.2/2.2/3.2/3.9 s
High wide → dive to carrying worker → orbit → rise reveal of dome; focus
30 m → 4.6 m → 17 m, aperture 12 px. One continuous move, no cuts.
- PASS: eased path, no keyframe jerk; hero framed throughout; **nothing
  blocks worker/dome at any preview time**; focus lands on dome for reveal;
  parallax layers sell depth; near/far tight, no distant z-fighting.
- INSPECT: frond/vessel obstruction (the Quality-V2 B/C defect class), DOF
  foreground bleed in the dive, target lead/lag.

### 10 Integrated educational — 4 s, previews 0.4/1.6/2.8/3.8 s
#FFD400 inverted-hull outline on carried ice, ≤3 labels + arrows at once
(3D arrows + overlay leader lines), dome cutaway sweeping x=+7→−0.5 m to
reveal pit/stacked ice/straw.
- PASS: constant-width yellow hull, material preserved inside (no tube fake,
  no whole-object tint); labels legible, leaders touch the right parts,
  never cover hero action; arrows follow airflow/load path; cutaway edge
  clean, interior readable; shot works without labels.
- INSPECT: outline width at hero distance, clip plane vs buttresses/vents,
  interior darkness, label anchor drift during camera move.

## Gate rules

- A test PASSes only when every criterion is evidenced by a preview still or
  clip frame; otherwise FAIL (fix + re-preview) or BLOCKED (name the blocker).
- Asset promotion: HERO only after 01/03/04-style close inspection passes;
  background assets get a recorded max camera distance (05/06).
- Performance: bench numbers (profile_sync) decide shadow size / AO / DOF /
  supersample for the 3600-frame production render; never silently cut
  resolution, fps, geometry, texture or lighting to hit a time target.
- Known honest limits going in: library textures 64–321 px, house/palm
  silhouette-grade, robe=tunic template, no IK in GLB carry fallback, depth
  AO ≠ SSAO, no ice material in library (procedural layered ice), facing
  axes unverified. Quality-V2 baseline was self-assessed ~72–76/100 and V10
  user-judged ~62/100; neither is the professional standard — these tests
  exist to measure the gap, not to declare it closed.
