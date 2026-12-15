# Human Character Capability (V6.0 Test A/B)

Semi-realistic human generation + rigging + walk animation in Blender 5.2.5 LTS
headless, Cycles CPU. Validated 2026-12-15.

## Stack
- **MPFB2 2.0.18** (MakeHuman Plugin For Blender) — code GPL-3.0-or-later,
  bundled assets CC0 1.0. Source: https://github.com/makehumancommunity/mpfb2
  (extensions.blender.org download 403s from this VM; installed from official
  GitHub source zip: `src/mpfb/` zipped with manifest at root, then
  `blender --command extension install-file -r user_default -e mpfb.zip`).
  Install path: `~/.config/blender/5.2/extensions/user_default/mpfb/`
- **MakeHuman system assets pack (CC0)**, 280 MB:
  https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
  (needs browser UA + referer header from this VM).
  Unpacked: `~/workspace/tools/mpfb_assets/system_assets/`
  (20 clothes, 10 hair, 23 skins, eyes, eyebrows, eyelashes, teeth, tongue).
- **Rigify**: bundled in Blender 5.2.5 (`addons_core/rigify`); MPFB ships
  rigify + standard + mixamo + game_engine rig definitions. This test used
  MPFB "default" FK rig (full finger/toe bones, ~160 bones).

## Critical build order
Add rig BEFORE mhclo assets. Assets added before the rig get no armature
modifier/vertex groups and will not deform (verified defect, fixed).
`HumanService.add_builtin_rig()` first, then `add_mhclo_asset()` skins each
asset (clothes 46 groups, shoes 34, hair 12 in this build).

## Scripts
- `build_character.py` — parametric human (gender/age/muscle/weight/height/
  race macro targets), skin, eyes/brows/lashes/teeth/tongue, hair, clothes,
  shoes, rig → `character.blend`.
- `render_test_a.py` — studio 3-point lighting, blue backdrop, pose arms-down.
  `preview` = 540x960/16spp, `final` = 1080x1920/32spp+denoise, AgX.
  Includes skin/hair texture tinting (dedupe by image name!).
- `animate_walk.py` — procedural FK walk cycle, 24f cycle @24fps, treadmill,
  foot-slide measurement → `walk_frames/`, `walk_foot_samples.json`.

## Rig bone sign conventions (measured, MPFB default rig)
- Character faces -Y. `upperarm01.L` rotation Z negative = arm down
  (R positive). Arm X positive = swing forward.
- `upperleg01` X negative = leg forward. `lowerleg01` X positive = knee bend.

## Outputs
- `test_a_human_studio.png` — 1080x1920, 32spp+denoise (subdiv render L1,
  tile 256 — subdiv L2 OOM-killed in 6 GB cell).
- `test_b_walk_preview.mp4` — 540x960, 24fps, 2 s (24f cycle looped x2), 8spp.

## Licenses (commercial YouTube use)
- MPFB code GPL-3.0 (tool only, not redistributed); core assets + system
  asset pack CC0 — characters usable commercially, no attribution required.
  https://static.makehumancommunity.org/about/license.html
- Community asset packs mix CC0/CC-BY — check per pack before use.
- Mixamo: free with Adobe ID (account-gated, no API), royalty-free commercial
  use incl. video; raw files must not be redistributed. Manual download only.
- Quaternius: mostly CC0 but low-poly stylized — below semi-realistic bar.
- asu37/Rigger: GPL-3.0, Blender 4.2+ (tested 5.2 per README), human/quadruped/
  bird templates + face module + retargeting. Not installed (MPFB rig suffices
  for humans; candidate for animals/facial later).
- MPFB MCP: GPL-3.0, early beta, needs MCP client + bridge addon; direct bpy
  scripting verified instead — MCP not required.

## Known gaps
- Hair is mesh cap (short01), not strand hair; reads cap-like in close-up.
- Face youthful/smooth; no facial rig/expressions tested yet (MPFB expression
  units + Rigify face are available but untested).
- Skin slightly waxy; ENHANCED_SSS material type untested.
- Character height ~1.55 m at default scale — scale up for adult scenes.
- Clothing variety limited to system pack suits; more CC0/CC-BY packs exist
  (shirts01, pants01, hair01/02) — download on demand per script.
- Walk is procedural FK (no IK foot planting); Mixamo retargeting would raise
  motion quality but needs manual Adobe-account downloads.
