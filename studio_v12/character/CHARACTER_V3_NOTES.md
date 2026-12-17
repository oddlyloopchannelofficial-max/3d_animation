# Character V3 notes (V12 studio)

Written 2026-12-16 while the V11 render was running — **code + unit checks
only, no rendering**. Visual quality is therefore UNVERIFIED; every number
below is measured from geometry/joint math, not from pixels.

Files:
- `character/character_v3.py` — unified character builder (both rigs)
- `clothing/clothing_v3.py` — garment retarget, procedural tunic/sleeves/
  trousers/sash, headwear, beard, fabric/hair textures
- `character/test_character_v3_unit.py` — 62 checks, all passing
  (`~/workspace/tools/renderer-venv/bin/python test_character_v3_unit.py`,
  ~15–20 s; safe beside a production render)

## 1. Skeleton inspection (measured, the key question)

| Pair | Joints | Name match | Hierarchy | Rest rotation diff | Bone-length ratio (garment/host) |
|---|---|---|---|---|---|
| CLO_039 robe → HUM_IND_001 | 20/20 | 100% | identical | 0.00° | 0.898–0.988, mean 0.944 |
| CLO_040 tunic → HUM_IND_001 | 20/20 | 100% | identical | 0.00° | same template |
| CLO_039/040 → HUM_IND_002 | 20/20 | 100% | identical | 0.00° | 0.778–1.406, mean 1.085 |
| CLO_039 → MPFB2 male | 20 vs 163 | 10% (root/head) | no | up to 82° | n/a |

- Garment skeleton = library-host skeleton with shorter bones (tailored
  for a ~1.62 m host; HUM_IND_001 head joint sits 0.116 m above the
  garment's). Walk rotations of garment vs host agree within 2.45°.
  **Conclusion: shared-pose skinning is the correct fit** — garment verts
  skinned with host posed joint matrices × garment inverse-bind matrices
  (`clothing_v3.skin_prims(mode="shared")`). The garment stretches onto
  host proportions; posing it with its own Walk clip would leave it ~6 cm
  low/small on HUM_IND_001. Bounds proxy at walk+carry: robe x
  [−0.312, 0.333] vs body [−0.292, 0.315] — clears body by ~2 cm at the
  extremes; hem y 0.118, collar top y 1.495 (HUM_IND_001, scale 1.0).
  HUM_IND_002 fit is less uniform (neck/shoulder ratios 1.28–1.41): the
  shared-pose stretch still applies, but collar/shoulder fit there is a
  visual-inspection risk.
- MPFB2 is a different rig entirely (163 joints, fingers, rotated bone
  frames). Persian garments do **not** retarget cleanly: the implemented
  delta-retarget (`garment_mode="delta"`, canonical bone map) produces
  bounds x ±0.46 / z ±0.56 on MPFB male carry — sleeves swing wide.
  Default behaviour is therefore **procedural fold tunic V3 fallback**
  with a recorded warning; delta is available only when forced.
- MPFB2 male body prim has **no legs** (y ≥ 0.771; the casualsuit prim
  is torso+legs). Hiding the suit under the tunic would leave gaps, so
  on MPFB the suit is kept retextured as an under-layer
  (`hide_suit_under_tunic=True` overrides). Female body prim includes
  legs (y ≥ 0.162). Library bodies are complete (y 0–1.72), so their
  Cotton/Twill/Veshti/Woven-border default clothes are always hidden
  when dressed — no more double-layer poke-through there.
- **MPFB2 walk clip appears time-reversed vs facing**: its low-foot
  phase moves forward (+Z) and the high-foot phase backward — the
  opposite of a forward walk. Library Walk is clean (toe planted at
  y 0.010, travelling backward). If MPFB humans walk in a scene, play
  `t` decreasing or verify visually first; `walk_info()` flags this as
  `clip_reversed_vs_facing`.

## 2. Implemented

**Builder** (`CharacterV3(CharacterSpec(...))`, sources `library_001/002`,
`mpfb_male/female`, or any GLB path; rig auto-detected):
materials by name/role (loader classifier + library extensions
Complexion/Cotton/Twill/Veshti/Sclera/Iris/Pupil; female index-bug
regression-tested), teeth/tongue always hidden, skin retune
(roughness 0.55, bump ≤0.03, translucency 0.12 — audit §4), eyes/hair/
shoes retuned per role, asset + pose caching (cached `items()` ≈0.4 ms;
first pose includes GLB load).

**Carry IK** (`carry=CarrySpec(block_w/h/d, bottom_y, forward, inset…)`):
analytic two-bone IK per arm to palm targets under the block (inset from
sides, not gripping them), pole down/out, forearm roll split 55/45
forearm/wrist, wrist pitch to fingers-forward, MPFB finger curl,
spine load-lean + head counter-pitch. Palm axes are calibrated per rig
(MPFB: finger-joint anatomy; library: PCA of hand-weighted verts).
Measured across walk phases: palm normal·up ≥0.93 library / ≥0.99 MPFB,
wrist target error 0.0000 m, extension ~0.87 (comfortable bend),
contact gap constant 0.030 m across bob (targets + block follow pelvis
height; `info["carry"]["block_matrix"]` places the ice block exactly).
Palm separation follows block width (0.36 m block → 0.13 m palms;
0.64 m → 0.46 m).

**Presets** (`preset="lift|bend|pour|drinking|idle"`, blendable
`preset_amount`): rig-independent world-space bone deltas; drinking/pour
use IK hand targets (drinking hand 0.19 m from head joint; pour hand
raised front). Library Greet/Inspect/Bend/Observe clips pass through
(`clip="greet"` etc.). Arbitrary overrides: absolute local quat,
delta-local, world-delta, translation — canonical or raw joint names.

**Clothing**: shared-pose Persian robe/tunic with colour-tinted weave/
edging/piping/lining + 4 mm normal inflate anti-poke; procedural tunic
V3 (spine-following fold rings, collar roll, pelvis-frame sash + knot +
hanging ends, continuous capped bent-tube sleeves/trousers with joint
bulge rings ≥ neighbours and inward-folded hems — knee/elbow pinch and
uncapped-tube defects fixed by construction, radius continuity
unit-tested).

**Headwear/beard**: sized from measured head bounds (head-weighted body
verts; HUM_IND_001 head 0.171×0.208×0.219 m → turban outer width
0.22 m, vs V2's ~0.29 m), elliptical wrap rings + dome + knot + tail
(turban), shell + drapes (scarf), dome + band (cap), jaw-hugging beard
(full/short/long). All oriented by head-joint matrix delta from rest —
pitch/yaw/roll followed (unit-tested).

**Face texture hook**: `detect_cheek_mark()` / `repair_skin_texture()`
on the skin albedo array — dark-blotch detection vs blurred base,
masked-normalised-convolution inpaint + feathered dilation (a plain
blur patch stays dark; measured). Synthetic test: mark 606 px → 49 px
after repair, clean texture untouched. `CharacterSpec(face_correction=
True, face_region=(u0,v0,u1,v1))` applies it to a copy of the body
texture. **Default off**: the correct face UV region on the MPFB bake
is not yet known (a guessed region flagged 2,891 px incl. features) —
set the region only after visual inspection of the texture.

**Walk metrics**: stride measured from clip (`walk_info()`): library
speed 0.96 m/s, stride 0.57 m, cadence 1.67 steps/s, pelvis bob 0.024 m;
MPFB male 1.47 m/s (range-fallback estimate, reversed clip — see §1).
`phase_for_distance()`, `ground_contact()`, `foot_slide_estimate()`
(slide = scene speed − stride speed; use stride speed for translation).

**Variation**: height (MPFB male native 1.455 m → default target
1.70 m, scale 1.168; female 1.68 m; library native), width scale, skin
tone presets/multiplier, robe/sash/trouser/headwear colours, hair/beard
colour+style, seed. `variant_presets()` gives 6 crowd starting points.

Tri counts per character (carry pose, incl. garment+headwear+beard):
library ≈52.5k, MPFB ≈74k (+suit under-layer). No LOD yet.

## 3. How Test01–03 will use it

```python
from character_v3 import CharacterV3, CharacterSpec, CarrySpec
hero = CharacterV3(CharacterSpec(source="library_001",
                                 clothing="persian_robe", headwear="turban",
                                 beard="full", skin_tone="brown"))
wi = hero.walk_info()                      # stride-matched speed
t = hero.phase_for_distance(distance_m)     # walk phase for travel
items, info = hero.items(pos=(x, 0, z), rot_y=heading, clip="walk", t=t,
                         carry=CarrySpec(block_w=0.52, block_h=0.36,
                                         block_d=0.40))
ice_item.matrix = info["carry"]["block_matrix"]   # exact palm contact
```
- **Test01 (hero carry close-up)**: library_001 + robe as above; check
  palms-up, finger position on block underside, turban fit, beard,
  collar. MPFB variant: `source="mpfb_male", clothing="procedural"` for
  finger curl + 1024² face texture (library faces are 128 px — macro
  close-ups will be soft, per YAKHCHAL_CANDIDATES).
- **Test02 (environment / multi-character)**: `variant_presets()` crowd,
  mixed robe/tunic/scarf/cap, stride-matched translation, `preset=
  "bend"/"lift"` for pit workers, `clip="greet"/"inspect"` for beats.
- **Test03 (ice/water macro with hands)**: MPFB carry (finger curl),
  `info["carry"]["arms"][side]["palm_center_world"]` for focus/contact
  shadow placement; enable `face_correction` only with a verified
  `face_region`.

## 4. Deferred / risks

- **No visual verification yet** (V11 render running): garment
  poke-through at extreme bends, turban/beard proportions, procedural
  tunic silhouette, library hand shape under block, MPFB suit
  under-layer z-fighting — all need the Test01 render pass.
- Foot planting is approximation only (stride-matched speed + contact
  check); no stance-foot IK lock or pelvis weight-shift beyond the
  clip. Library clip is clean enough that slide should be small at
  stride speed; MPFB clip reversal (§1) must be resolved visually.
- Library humans have no finger joints — carry grip is palm-plane only,
  fingers keep authored shape. No facial expression (no morphs in
  either rig as loaded; loader ignores morph targets).
- Garment colour tint is a multiplier over the authored 256² weave —
  robe/tunic variety is colour/hem-length only (same template mesh).
- Headwear/beard are smooth procedural shells with fabric/hair
  textures; no strand geometry. Hair prim hidden under turban/scarf by
  default (side hair decision made deliberately, spec-overridable).
- LOD/decimation for background crowd, cloth simulation, and
  rebaked character variants (23 MPFB skins) remain future work.
- Pose cache key rounds preset/carry params; per-frame unique overrides
  (e.g. look-at) will miss cache and re-skin (~27k–61k verts) — budget
  accordingly or quantise.

## 5. V13 hero correction (V4 code, 2026-12-17)

Code + unit checks only, **no rendering** (coordinator owns renders);
visual verdict pending. Files: `character/hero_human_v4.py` (new),
`clothing/fabric_v4.py` (new), edits to `character_v3.py`,
`clothing_v3.py`, tests now **112 checks** (62 legacy + 50 V4), all
passing. Adapter API unchanged (capability_tests human_items protocol
regression-tested verbatim); new spec fields all have defaults.

- **Turban** (chef-stack fix): skull-cap shell + 3 diagonal elliptical
  torus wraps (centreline rises/falls around head, flattened band
  section, fold displacement, offset phases) + low gathered crown +
  front twist + thick twisted tail. Measured library_001: width
  0.230 m, top 0.136 above head centre (hh=0.104, i.e. skull+32 mm;
  V3 stacked rings+dome reached ~brow+0.16). Scarf/cap tops also
  lowered to skull+~25 mm; scarf side drapes now run front-back
  (width 0.29→0.237 m) with real cloth thickness (thick_ribbon:
  front/back faces + edge strips; also sash ends, turban tail).
- **Beard** (mask fix): jaw-following shell, angular span ±118° (never
  wraps neck: zmin −0.045 vs head back −0.110), top edge rises to
  sideburns / dips below lip, cheek tuck-in, bulk grows to chin,
  strand grooves+clumps, under-jaw closure; moustache = two swept
  wings with philtrum gap. Strand albedo+normal maps (fabric_v4).
- **Skin/face**: `face_correction` now default ON. Without a
  `face_region` it runs global low-frequency blotch/seam compression
  (`clean_skin_texture`, strength 0.55; 0.45× on <256 px tiled
  textures) on body/lips/ears copies — MPFB bake low-freq luminance
  std 14.55→6.55, detail band kept, alpha preserved. With a region,
  old targeted inpaint. Pore normal map (strength 0.35) replaces
  luminance bump (bump=0: shader skips bump when normal map present);
  wrap translucency stays at audit cap 0.12. **Bug found+fixed:**
  hiding hair material under turban erased library brow strips (same
  material) — now per-prim filter (`skin_prims(prim_filter=...)`)
  hides scalp prims, keeps brow strips. Face landmarks measured from
  prim bounds (eyes/brows/lips/ears/nose tip); eyelid crescents on
  measured eye bounds, brow/lip overlays only where prims absent
  (library lips). Sclera whitened (was tan), iris/pupil/lips/nails
  clearcoat gloss, ears translucency 0.18.
- **Hands/carry**: per-finger/per-segment curl profile (pinky>index>
  thumb), spread, metacarpal arch, thumb opposition; curl amount
  scaled by fingertip reach vs block front edge; contact points
  (heel/palm/fingertips/thumb) in info, world versions in items().
  Library rig still has no finger joints (palm-plane only).
- **Animation**: leg two-bone IK (`_solve_leg_ik`, pole forward, foot
  pitch) + procedural gait (`hero_human_v4.gait_cycle`): stance foot
  backward travel = root speed at `gait_speed()` → zero slide by
  construction; duty walk 0.62/run 0.36 (flight phase), pelvis
  bob/sway-to-stance/roll/yaw, shoulder counter-rotation, arm swing,
  head stabilisation, heel-toe pitch. Presets added: `walk_cycle`,
  `run_cycle` (t in seconds, translate root at
  `info["preset"]["root_speed_m_s"]`; step length from measured leg
  length — fixed 0.68 m step over-extended and floated the foot;
  gait crouch included; max leg-IK error ≤6 mm over cycle),
  `walk_enhance` (weight-transfer overlay on authored Walk), `stand`,
  `sit` (seat height, hands on thighs), `turn` (amount=progress,
  pivot planted/stepping arc), `gesture`. bend/lift now plant feet
  via leg IK and reach arms by IK (hang / to load). Procedural
  presets fall back to rest pose when the clip is absent (MPFB has
  no Observe). Pose cache now buckets absolute t (gait/gesture on
  rest clip previously collided).
- **Clothing**: weave albedo matched to tangent-space normal maps on
  all cloth (robe/sash/trouser/headwear/garment weave/suit/twill;
  bump zeroed as dead parameter), tunic per-station fold amps now
  actually applied (hem≫collar; scalar mean was used before),
  front/back asymmetry, hem band, crossed sash knot, trouser
  anatomical profile (thigh→knee bulge ≥ neighbours→calf→ankle) +
  cuff bands, bent-tube bend wrinkles (curvature-scaled folds +
  compression ripple, denser stations). Shared-pose garment route
  unchanged (knee form there is the authored mesh; only normal
  detail + inflate apply).
- Cost: library carry pose ~60.9k tris (was ~52.5k), pose build
  ~0.1 s, character construction ~0.4–1.1 s first time (texture
  generation, cached by seed/colour after).

Honest limits: no visual verification yet — eyelid/lip overlay
placement, turban wrap proportions, beard bulk, skin-cleanup strength
and gait crouch/arm adduction all need coordinator renders. Library
faces remain 128 px texture; no strand geometry, no facial morphs,
no cloth simulation; garment knee segmentation on the shared-pose
robe cannot be fixed from this layer.
