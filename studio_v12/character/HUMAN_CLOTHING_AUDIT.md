# V12 Human / Clothing / Animation Audit

Audited 2026-12-16 by reading code + GLB headers (no rendering).
Companion: `../renderer/RENDERER_AUDIT.md`. Line refs: `assets_v2.py` =
preserved baseline `../renderer/baseline_v2/assets_v2.py`.

## 1. How the human is built today (two different systems!)

### 1a. Quality V2 tests — `HumanV2` (assets_v2.py:521-714)
- Base: `prod.Human` (prod.py:161-181) loads a baked MPFB2 walk GLB
  (`production_system_v6/human_fixed/human_{male_young|female_middleage}_walk.glb`,
  12 MB each, CC0) via `SkinnedGLB`; materials via `materials_from_glb`.
  Measured from GLB headers: 173 nodes, 9 meshes, 12 materials,
  1 animation (`Human.rigAction`, 489 channels), ~61k verts / **~94k tris**
  per human. Full finger/toe bones exist (`finger1-1.L` … `metacarpal*`,
  `wrist.L/R`, `upperarm01/02`, `lowerarm01/02`, `upperleg01/02`,
  `lowerleg01/02`, `foot`, `spine05`, `neck01`, `head`).
- `HumanV2.__init__` (:523-556) copies GLB materials, retunes skin
  (roughness 0.52, bump 0.12, translucency 0.18), and **replaces materials
  by hard-coded index**: 6=eyes, 7=suit→robe fabric, 8=shoes→leather,
  9=hair. Teeth/tongue (10/11) hidden via `HIDE_MATS` (:519).
- Pose: `pose()` (:558-599) samples the walk clip (CPU LBS, float64
  einsum), optionally slerp-blends per-bone quaternion overrides, returns
  skinned prims + joint **positions** (orientations discarded — root of
  several defects below). `items()` (:693-714) caches 60 pose buckets,
  applies `T(pos) @ RY(rot) @ RX(pitch) @ S(scale)` (male scale 1.16,
  female 1.02), returns items + wrist/head world positions.
- Carry: `carry_overrides()` (:716-729) — fixed tuned quaternions for
  upper/lower arms + wrist blend 0.85; wrists land at (±0.25, 0.98, 0.36)
  local. Block parented to wrist midpoint + `h/2 − 0.055`
  (tests_v2.py:286-292).
- Clothing (`dress_items` :631-691, all procedural, in GLB local space):
  fold-displaced tunic lathe-profile mesh (:606-629, hem y=0.58 → neck
  1.295, 9+17-lobe sinusoidal folds, follows pelvis x/z ×0.55 only);
  sash lathe ring + knot box + 2 hanging boxes at fixed y≈0.94–1.0;
  sleeves = uncapped tubes shoulder→elbow (r 0.082) + elbow sphere +
  elbow→62% forearm (r 0.070); trousers = tube hip→knee (r 0.098) + knee
  sphere (r 0.090) + tube knee→ankle (r 0.078); turban = 3 tilted lathe
  rings (r 0.121–0.125) + squashed sphere cap (r 0.095) + back tail box,
  centred at head joint +0.132; scarf = sphere r 0.155 + back box;
  beard = 2 squashed spheres. Fabrics are procedural weave/fold/trim
  textures (fabric_v2 :108-122). Underneath, the MPFB suit prim is still
  rendered (retextured as robe) — double-layer clothing.

### 1b. V11 production scene — `person()` (scene.py:722-757)
**Does not use HumanV2 at all.** Uses `prod.Human` walk GLB + a shared
lathe robe cone (`_robe_mesh`, scene.py:686-688) + sash lathe + sphere/cyl
turban/cap/scarf placed at estimated head height (1.56/1.52 m) with bob.
No carry pose: props float at `held(pos, rot, fwd, y)` (scene.py:774-776)
in front of a normally arm-swinging walker. Optional `DEC=1` decimation.
This is the weaker of the two systems and the one that shipped in V11 —
V12 must converge on one character system (HumanV2 lineage, fixed).

## 2. Critical bug found: female material indices are wrong

Hard-coded indices (:547-551) match the **male** GLB only. Measured
material order:

| Index | Male GLB | Female GLB | HumanV2 assumes |
|---|---|---|---|
| 4 | eyebrow001 | **bob02 (hair)** | — |
| 5 | eyelashes01 | eyebrow001 | — |
| 6 | low-poly (eyes) | **eyelashes01** | eyes → dark |
| 7 | male_casualsuit01 | female_casualsuit02 | suit → robe ✓ |
| 8 | shoes01 | **low-poly (eyes)** | shoes → leather |
| 9 | short01 (hair) | **shoes02** | hair → near-black |
| 10/11 | teeth/tongue | teeth/tongue | hidden ✓ |

So the woman in tests gets: lashes replaced by eye material, **eyes
replaced by wood-textured leather**, shoes replaced by hair material, and
her bob hair keeps its original material under the scarf. Fix: resolve
materials **by name** (`Human.body`, `*.low-poly`, `*casualsuit*`,
`*shoes*`, hair/brow/lash names) at load; assert expected set; never index.

## 3. Known defects — root causes

1. **Turban slightly large.** Rings r≈0.121–0.125 → diameter ≈0.25 local,
   ×1.16 character scale ≈ **0.29 m**, vs head width ≈0.17–0.19 m; centre
   at head joint +0.132 with cap sphere on top adds height. It is sized by
   eye, not from head bounds, and oriented by fixed tilts — `dress_items`
   receives joint positions only, so the turban does not follow head
   pitch/yaw at all (same for beard/scarf).
2. **Cheek mark in face texture.** Skin albedo is a 1024² bake
   (diffuse×tint×AO, human_fixed/README.md) of the MPFB skin; any blemish/
   AO blotch in the source is baked in, then amplified by skin
   `bump_strength=0.12` (luminance bump turns a colour mark into a relief
   mark) + translucency/spec at close range. No face-specific texture
   correction step exists.
3. **Hands grip sides, not palms-up.** By construction: wrist separation
   0.50 local ×1.16 ≈ 0.58 m vs carried block width 0.52 m
   (tests_v2.py:286) → wrists are outside the block silhouette; block
   bottom sits at wrist height −0.055 (sunk between hands). No forearm
   roll (pronation/supination via `lowerarm02`/`wrist`) to turn palms up,
   no finger curl overrides (fingers keep walk-cycle pose), no palm
   contact constraint. Fixed quaternions cannot adapt to block size.
4. **Trouser knee segmentation.** Three primitives (thigh tube r0.098,
   knee sphere r0.090 — *smaller* than the thigh tube — shin tube r0.078),
   straight uncapped cylinders meeting at an angle; silhouette pinches at
   the knee and the joint opens on the inside of the bend. Sleeves have
   the same construction (elbow sphere r0.076 vs tubes 0.082/0.070).
5. **Tunic/sash don't follow the body.** Tunic profile y is fixed, only
   pelvis x/z ×0.55 offsets it; spine bend, breathing, carry lean do not
   deform it. Sash fixed at y 0.935. Whole-body `pitch` rotates about the
   feet origin (`T@RY@RX@S`), so leaning also translates the head/hips
   unnaturally and feet leave the ground plane rotation centre.
6. **Foot sliding / no weight transfer.** In-place walk clip + linear
   scene translation at hand-chosen rates (walk_t ×0.8–0.92, path speeds
   unmatched to stride length × character scale 1.16). No stance-foot
   locking, no pelvis lateral weight shift beyond the clip, no IK.
   Report claims stride-matched 1.3 vs 1.6 m/s — still ~19% slide.
7. **Double clothing / poke-through.** Suit prim (retextured) + tunic +
   sleeve/trouser tubes: three layers with independent deformation;
   suit arms/legs can poke through tubes at bends; z-fighting where
   tunic meets suit torso.
8. **Scarf/beard primitives.** Scarf sphere r0.155 (≈0.32 m at female
   scale 1.02… plus hair prim underneath) swallows head shape; beard is
   two smooth spheres with no hair texture/bump direction.

## 4. Fix design (V12 character system)

**Foundation first:** one character class; materials by name; `pose()`
returns joint world **matrices**; attachments (turban, beard, sash ends)
oriented from head/spine matrices; animation tracks pre-extracted once
(see renderer audit §2.2); character scale/stride measured from the clip
(foot-contact detection on baked foot trajectories) and scene speed derived
from it, not hand-tuned.

- **Face texture correction:** extract baked body albedo from GLB, inspect
  face UV region, clone/inpaint the cheek mark (or rebake from a clean
  system skin, §5, with AO strength reduced on face). Reduce skin bump to
  ≤0.03, add roughness variation map (T-zone), keep translucency ≤0.12.
  Acceptance: face close-up preview at hero distance, both sexes.
- **Turban scale:** measure head bounding box from skinned verts weighted
  to `head` (or head→headtop joint span); turban inner radius = head
  half-width + 0.015–0.025 m wrap thickness, elliptical (longer front-back),
  centre lowered to brow line, asymmetric wrap rings with fabric normal
  detail + knot; hide or keep side hair deliberately. Same measured-fit
  approach for scarf/cap. Target outer diameter ≈0.21–0.23 m at scale 1.16
  (verify against head bounds, don't hard-code).
- **Palms-up carry (IK, not fixed quats):** analytic two-bone IK per arm:
  palm targets under block bottom, inset 0.06–0.09 m from sides, palm
  normal up, fingers forward; pole vectors down/out for natural elbows;
  wrist orientation from palm frame (forearm roll included); finger curl
  overrides (metacarpal/finger1-3) gripping the near edge; block rests on
  palm planes (bottom = palm y + 0.01), slight block pitch from wrist
  height difference; contact blob/SSAO under palms. Shoulder girdle:
  clavicle protraction + spine05 pitch for load lean instead of whole-body
  pitch. Validate numerically: palm normal · up > 0.9, no interpenetration
  >5 mm, stable across walk cycle.
- **Knee/elbow deformation:** replace tube+sphere with a **skinned garment
  mesh**: trouser leg generated in rest pose as tapered ring tube
  (radius profile: thigh 0.105 → knee 0.088 → calf 0.082 → ankle 0.062,
  with fold displacement), vertex weights blended upperleg/lowerleg by
  distance to bones, CPU-skinned with the body. Same for sleeves
  (upperarm/lowerarm). Fallback if skinning garments slips: multi-ring
  tube along quadratic Bézier hip–knee–ankle with radius bulge at knee —
  still one continuous mesh, capped, no sphere.
- **Tunic:** rings interpolated along spine05→neck01 matrices (position +
  orientation), hem ring follows pelvis with lag/sway secondary motion;
  remove suit prim under tunic (hide suit torso, keep arms/legs only if
  needed) to kill poke-through; sash parented to pelvis matrix.
- **Foot planting / weight:** stance detection from foot height+velocity in
  clip; during stance, IK-lock foot to ground contact point (two-bone leg
  IK, pelvis height adjusts); root speed = measured stride × frequency ×
  scale; pelvis lateral shift toward stance foot + carry counter-lean;
  head stabilisation (counter-pitch) for hero shots. Idle/standing
  variants: weight shift + breathing + look-at, since several scenes park
  characters with walk_t creeping (tests scene B worker2 walk_t×0.10 —
  slow-motion walk reads as sliding; use idle pose instead).
- **LOD:** hero 94k tris only within ~6 m; background decimated
  15–25k (Blender decimate with UV preservation, offline), far
  silhouette-only. Same for garment meshes.

## 5. MPFB2 assets available locally (verified on disk)

| Location | Contents |
|---|---|
| `production_system_v6/human_fixed/` | `human_male_young_walk.glb`, `human_female_middleage_walk.glb` (12 MB ea., baked, walk anim), `bake_export_human.py`, README with material-fix history |
| `3d designs/Humans/human_male_young/`, `.../human_female_middleage/` | Library cards only: `asset_card.json`, identity JSON, `bake_export_human.py` (+`build_character.py` male), preview.jpg. **No GLB in library** (binaries local-only, regenerate via pipeline) |
| `~/workspace/tools/mpfb_assets/system_assets/` (286 MB, CC0) | skins ×23 (young/middleage/old × caucasian/african/asian × m/f + special_suit + toon01; diffuse PNG + .mhmat), clothes ×20 (casual suits m×6/f×2, elegant, worksuit, sportsuit, shoes01–06, fedora ×2 — each .obj/.mhclo/.mhmat + diffuse/normal/AO PNGs), hair ×10 (afro, bob×2, braid, long, ponytail, short×4), eyebrows ×12, eyelashes ×4, eyes (high/low-poly + materials), teeth ×6, tongue, proxymeshes ×7 |
| `~/workspace/tools/mpfb_assets/face_packs/` | `faceunits01.zip`, `visemes01/02.zip` (facial shape keys — not in baked GLBs) |
| `~/workspace/tools/mpfb_assets/makehuman_system_assets_cc0.zip` | 268 MB source archive of the above |
| Blender | `~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender` for rebake/decimate/garment work |

Gaps: only **two** baked characters (young male, middle-age female) — crowd
variety needs rebakes from the 23 skins + identity variation; no historical
clothing in MPFB set (suits/shoes/fedoras only) — robes/turbans stay
procedural or Blender-modelled; no carry/idle/lift animation clips — walk
only, everything else is bone overrides/IK (design above); facial
expression shape keys not exported in current GLBs.

## 6. Priority order
1. Material-by-name fix + joint matrices + track pre-extraction (correctness).
2. Palms-up IK carry + finger curl (hero defect, every carry shot).
3. Skinned trouser/sleeve garments (knee/elbow segmentation).
4. Measured turban/scarf fit + head-following orientation.
5. Face albedo correction + skin material retune.
6. Foot-lock IK + stride-derived speed + idle pose.
7. Background LOD + 2–4 additional baked character variants.
