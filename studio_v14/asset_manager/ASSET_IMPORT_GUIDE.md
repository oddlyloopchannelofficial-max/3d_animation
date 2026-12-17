# Asset Import Guide (V14)

## Quick start
```bash
cd ~/workspace/3d_animation/studio_v14
python3 asset_manager/asset_manager.py stats
python3 asset_manager/asset_manager.py search --keyword "persian robe"
python3 asset_manager/asset_manager.py search --kind animal --clip Walk --min-bones 16
python3 asset_manager/asset_manager.py search --clothing-for HUM_IND_013
python3 asset_manager/asset_manager.py script --text "workers harvest ice beside the domed yakhchal, a camel carries jars"
python3 asset_manager/asset_manager.py download ANM_018_Camel   # cached+verified => no re-download
python3 asset_manager/asset_manager.py registry && python3 asset_manager/asset_manager.py check-updates
python3 importers/import_asset.py path/to/asset.glb --target-height 0.45 --still
python3 importers/import_asset.py path/to/manual.zip --intake-dir tests_asset/work/intake
python3 tests_asset/run_tests.py   # full capability evidence -> test_results.json
```

## 14-step import pipeline (`importers/import_asset.py`)
1 validate (exists, size, magic, SHA-256) · 2 geometry inspect ·
3 texture inspect (embedded/external, pixel dims) · 4 material inspect
(PBR factors, alpha mode) · 5 rig inspect (skins, joint names) ·
6 animation inspect (clips, channels, duration, target nodes) ·
7 scale-normalize (bbox height, uniform factor to target height, unit
suspicion flag) · 8 orientation (up-axis assumption, longest axis, ground
offset; forward axis cannot be proven from bbox) · 9 bbox ·
10 texture refs (missing external texture/buffer detection) ·
11 test-render hook (optional 160px Cycles-CPU still) ·
12 movement-test hook (clip targets ⊆ skin joints) ·
13 save config JSON (`importers/configs/<name>.import.json`) ·
14 register (`importers/import_registry.json`).
Unrun/unsupported steps record that explicitly — never fake success.

## Format support (all genuinely round-trip tested, tiny Blender scene)
| Format | Route | Result (export→re-import) |
|---|---|---|
| GLB | native parse + glb_loader_v3 + Blender | PASS: 195,648 B, 2 meshes, armature+2 bones, action, textured PBR material survive |
| GLTF | native parse (+external refs) + Blender | PASS: 5,860 B + .bin/texture, same survival |
| FBX | Blender | PASS w/ limits: 59,084 B, armature+action survive, bone count 2→3 |
| OBJ | native parse + Blender | PASS w/ limits: 63,681 B, geometry/material/texture survive, **no rig/animation (format limit)** |
| .blend | Blender | PASS: 107,932 B, everything survives |
| USD | Blender wm.usd_* | PASS w/ limits: 40,676 B, geometry/material/armature survive, **action lost** |
| USDZ | Blender wm.usd_* | PASS w/ limits: 162,033 B, same action loss |
| ZIP package | native extract (zip-slip guarded) + intake | PASS: GLB+texture package imported per-file |
| PNG/JPG | native dims | PASS: 512×512 both |
| PBR ZIP | native | PASS: MAT_022 BaseColor/Normal/ORM 512² + surface.json |
| HDR/EXR | native header/magic + Blender load | PASS w/ limits: created+loaded in Blender (16×8), not yet used as scene lighting |

Renderer loading: `renderer_loader_check()` runs studio_v12
`glb_loader_v3.load_glb_v3` in renderer-venv — HUM_IND_031: 5 clips,
9 materials, pose at t=0.1 → 24 prims, 21 joints, no warnings.

## Modification (tested)
- Scale/orientation: matka ×2.5 via Blender → exported GLB node scale
  [2.5,2.5,2.5], effective height 0.2815×2.5=0.7038 m (accessor bounds
  alone ignore node scale — check both).
- Material/texture swap: matka → `SwappedSandPBR` with MAT_022 sand
  texture, verified in re-imported GLB. Whole-material swap only.
- Combine: matka+amphora → one GLB, 42,816 tris = exact sum, 2 meshes.
- Missing texture: broken GLTF detected (`textures/definitely_missing.png`),
  repaired to same-basename file if found else generated 4×4 placeholder
  **flagged for artist**; re-import clean.
- Rig/retarget: HUM_IND_031 and HUM_IND_001 share all 20 joint names;
  assigning 001's Walk action to 031 in Blender (action-slot assignment
  required in Blender 5) moved 18/20 bone heads >1 cm frame1→15
  (ankles ~0.46–0.48 m); exported GLB re-imports with 20 joints + Walk.
  Limits: same-skeleton only, no IK/foot-lock/proportion retarget,
  deformation quality unproven without rendered preview. Camel
  (16 joints, different names: Chest/Neck/Head/Tail/Limb0…) cannot take
  human clips.
- Not tested / not supported here: mesh editing (sculpt/retopo/decimate),
  cloth sim, morph targets, Draco GLB (glb_loader_v3 raises), texture
  painting. Do not claim them.

## Manual uploads
Drop file or ZIP (model + textures, relative paths preserved) and run
intake; every importable file gets the 14-step record + config + registry
entry. Simulated in tests with a copied GLB and a ZIP package — a real
user-upload path has not been exercised.
