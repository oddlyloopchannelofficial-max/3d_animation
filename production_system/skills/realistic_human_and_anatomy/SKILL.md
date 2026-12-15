# Realistic Human and Anatomy (V6.0, validated 2026-12-15)

Specialized skill under the universal master skill
(stylized_3d_explainer_video). Evidence:
`~/workspace/3d_animation/production_system_v6/human/` and `anatomy/`.

## Human generation — MPFB2 (VERIFIED WORKING)

- MPFB2 2.0.18, code GPL-3.0-or-later (tool only), bundled + system assets
  CC0 1.0: characters usable commercially, no attribution required.
  https://github.com/makehumancommunity/mpfb2 ·
  https://static.makehumancommunity.org/about/license.html
- Install: extensions.blender.org 403s this VM. Zip `src/mpfb/` from the
  official GitHub source with manifest at root, then
  `blender --command extension install-file -r user_default -e mpfb.zip`.
  Installed at `~/.config/blender/5.2/extensions/user_default/mpfb/`.
- System assets pack (CC0, 280 MB, 20 clothes / 10 hair / 23 skins / eyes /
  brows / lashes / teeth / tongue):
  https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
  (needs browser UA + referer from this VM) → `~/workspace/tools/mpfb_assets/`.
  Community packs mix CC0/CC-BY — check per pack. Extra packs (shirts01,
  pants01, hair01/02) download on demand per script.
- Parametric control: gender/age/muscle/weight/height/race macro targets.
  Default height ~1.55 m — scale up for adult scenes.

## Build order (critical, verified defect)

1. Create human, apply macro targets.
2. `HumanService.add_builtin_rig()` FIRST (default FK rig ~160 bones incl.
   fingers/toes; rigify/mixamo/game_engine definitions also shipped).
3. THEN `add_mhclo_asset()` for skin/eyes/hair/clothes/shoes — assets added
   before the rig get no armature modifier/vertex groups and will not deform.
4. Dedupe skin/hair textures by image name when tinting.
5. Render subdiv level 1 max on this VM (L2 OOM-killed in 6 GB cell).

Scripts: `build_character.py`, `render_test_a.py` (studio 3-point, blue
backdrop; preview 540×960/16 spp, final 1080×1920/32 spp+denoise, AgX),
`animate_walk.py`.

## Movement (walk VERIFIED as preview; rest AVAILABLE BUT UNTESTED)

- Procedural FK walk cycle validated: 24-frame cycle @24 fps, treadmill,
  foot-slide measured. No IK foot planting yet — check contact frames.
- Rig sign conventions (measured, MPFB default, character faces −Y):
  upperarm01.L Z negative = arm down (R positive); arm X positive = swing
  forward; upperleg01 X negative = leg forward; lowerleg01 X positive =
  knee bend.
- Mixamo: royalty-free commercial incl. video, but Adobe-ID account-gated,
  no API, raw files must not be redistributed → REQUIRES MANUAL UPLOAD.
  Retarget via MPFB mixamo rig definition.
- Facial: MPFB expression units + Rigify face available, UNTESTED. Do not
  promise expressions/lip-sync until validated. No lip-sync unless asked.
- Known gaps: mesh-cap hair (cap-like in close-up), smooth youthful face,
  slightly waxy skin (ENHANCED_SSS untested), limited clothing variety.
  Quaternius humans are CC0 but low-poly — below the semi-realistic bar.
- asu37/Rigger (GPL-3.0, human/quadruped/bird + face + retargeting):
  AVAILABLE BUT UNTESTED, GUI workflow. MPFB MCP: early beta, not needed;
  direct bpy scripting is the verified route.

## Anatomy data — license decision (read before every anatomy video)

Option A (recommended for monetized production): BodyParts3D 4.0,
**CC BY 4.0** — commercial use + attribution, no ShareAlike.
https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html
(isa_BP3D_4.0_obj_99.zip 136 MB OBJ; partof 62 MB.) Attribution:
"BodyParts3D, © The Database Center for Life Science licensed under CC
Attribution 4.0 International". Trade-off: raw organ OBJs, no Blender
organization/materials; adult male reference. Not yet downloaded/organized.

Option B: Z-Anatomy atlas, **CC BY-SA 4.0** — far better organized
(7,184 objects, systems: skeletal/muscular/cardiovascular/nervous/visceral),
but adaptations must be shared under CC BY-SA 4.0 with attribution:
"Z-Anatomy – The libre 3D atlas of anatomy – CC BY-SA 4.0" +
"BodyParts3D – The Database Center for Life Science – CC-BY-SA 2.1 Japan".
- Inner-ear model is CC BY-NC-SA 4.0 (Univ. of Dundee): EXCLUDE from
  monetized videos. Kidney carries a component exception — verify first.
- Never commit Z-Anatomy meshes to the public GitHub repo. Local only:
  `production_system_v6/anatomy/assets_local/` (zip SHA-256 in manifest).
- Male only, no skin surface mesh (use MPFB2 body as skin shell).

## Anatomy pipeline (VERIFIED WORKING, Test C)

- Never open the full 307 MB Startup.blend for production (60–110 s load,
  deleting thousands of objects is very slow). Append only needed objects
  with `bpy.data.libraries.load` (~8–72 s), clear hide_render, then bake
  evaluated meshes (`new_from_object` on depsgraph-evaluated object +
  matrix_world) — required because ribs/cartilage use mirror modifiers and
  parent transforms; raw data overlaps left/right ribs.
- Heart = 4 chamber meshes + pulmonary trunk (no single heart mesh, no
  pericardium/coronaries in extracted set); lungs = 5 lobe meshes. Atlas
  materials are viewport-grade — assign own Principled materials.
- Validated reveal: ghosted ribcage (bone alpha 0.34) + translucent lung
  lobes + solid heart, fresnel-rim #FFD400 outline shells (material
  preserved), 3D arrow, "HEART" label plate. Clean, non-graphic.
- Untested systems present in atlas: brain, nerves, vessels, muscles,
  digestive. Validate per script before promising. Coronary/aorta-arch/
  vena-cava meshes need deeper extraction or BodyParts3D.
- Accuracy rule: label simplified educational representation as such;
  verify organ relationships against medical references before production.

## Round 2 validation (2026-12-15)
- Face packs CC0 (files.makehumancommunity.org/functional/): faceunits01 (52 ARKit), visemes01/02 (15 Meta visemes); install to MPFB user data. FaceService.load_targets adds 67 shape keys; expressions smile/surprise VERIFIED at 1080x1920. Child meshes (teeth/tongue) don't follow jaw.
- Blink+gaze VERIFIED preview (eyeBlink keys + eye bone Z rotation). Reset face keys at script start (saved-blend contamination bug).
- Lip sync: viseme control VERIFIED; audio-driven UNTESTED. Route: Rhubarb Lip Sync (MIT) WAV→cues A-H/X mapped to visemes; English recognizer, Tamil accuracy unknown. Blender Lip Sync addon not Blender 5.x compatible.
- Hand grip VERIFIED with caveats: finger curl local X+, cup bone-parented to wrist, FK only, wrist tilt spills liquids, per-object curl tuning needed.
- Identity: save macro dict + asset paths JSON per character; regenerates identical character. Variant (middle-age female) VERIFIED.
- Rasterizer human: skinning pose correct but materials broken on glTF export — Blender material baking required (see rendering_optimization).
