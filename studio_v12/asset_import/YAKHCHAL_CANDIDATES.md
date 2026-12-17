# Yakhchāl asset candidates — V12 acquisition (download/metadata only)

Date: 2026-12-16 evening IST. **No rendering done** (V11 render running).
All classifications below are **provisional, metadata-only — visual inspection
is pending a free render slot**. Byte identity is proven; visual quality is not.
Zero hero approvals exist anywhere in the library.

## Source state

- Repo `oddlyloopchannelofficial-max/3d_animation`, branch `codex-v8-studio-01`.
- Tip re-checked via GitHub connector `list_commits` + `git ls-remote`:
  **`e29eb98aa329f8b4e90234234b187e93502e6c44`** — "V9.3 batch 41 • BLD 011
  Station through BLD 015 Station (268/700)", 2026-12-16T17:05:24Z. Branch is
  advancing live (~1 batch/min at check time), so all downloads are pinned to
  this commit.
- Index refreshed (materially newer than batch-23 snapshot): saved as
  `asset_index_snapshot_e29eb98a.json` (750 entries). 88 entries changed SHA vs
  batch 23 (all 50 Vehicles, BLD_001–015, 23 Birds).
- Status counts at batch 41: **335 APPROVED_BACKGROUND / 56
  APPROVED_WITH_LIMITATIONS / 359 REQUIRES_VISUAL_REVIEW**. Note:
  APPROVED_WITH_LIMITATIONS now covers *only* Mechanical Components (50) and
  Marine fish (6) — nothing Yakhchāl-relevant carries that status anymore, so
  selection preference fell to APPROVED_BACKGROUND + V9-revised
  REQUIRES_VISUAL_REVIEW.
- V9-revised so far: 268/700 (Vehicles, Birds, both Human sets, Land-and-Water
  animals, Marine, BLD_001–015, 3 clothing). Historical Houses, Trees, Objects,
  Terrain, most Clothing and Materials are **not yet V9-revised** (generator
  "V8 Studio" in their GLBs) — re-fetch after their batches land if quality
  inspection fails them.

## Downloaded set (12 assets, 10,245,051 bytes = 10.25 MB)

Fetcher: `fetch_yakhchal.py` (same pattern as `fetch_assets.py`, new snapshot).
Files + full index entries + parse results: `imported_yakhchal/manifest.json`.
Every download: HTTP 200 from raw.githubusercontent.com pinned to `e29eb98a`,
**size_match and sha_match true for all 12**. GLB parse counts match index
exactly (meshes/materials/textures/skins/animations/tris/verts).

| # | Asset | Role in Yakhchāl film | Status | V9? | Size | Tris | Bones / clips | Provisional class |
|---|---|---|---|---|---:|---:|---|---|
| 1 | `HSE_HIST_009_Windcatcher` | Persian house w/ badgir windcatcher — village background around the yakhchāl | APPROVED_BACKGROUND | no | 397,328 | 2,976 | 0 / — | BACKGROUND |
| 2 | `ANM_018_Camel` | Camel (caravan / ice transport) | REQUIRES_VISUAL_REVIEW | yes | 998,300 | 17,368 | 16 / Look 3.6s, Walk 1.30s | MIDGROUND (hero only if inspection passes) |
| 3 | `PLT_005_Palm` | Date palm, oasis/village dressing | APPROVED_BACKGROUND | no | 457,036 | 10,400 | 0 / — | BACKGROUND (midground at distance) |
| 4 | `OBJ_036_Amphora` | Clay storage vessel prop | APPROVED_BACKGROUND | no | 581,912 | 22,944 | 0 / — | MIDGROUND prop |
| 5 | `OBJ_033_Water_matka` | Clay water vessel prop (carrying water to ice pits) | APPROVED_BACKGROUND | no | 508,196 | 19,872 | 0 / — | MIDGROUND prop |
| 6 | `CLO_039_Historical_Persian_robe` | Long Persian robe for worker/merchant | REQUIRES_VISUAL_REVIEW | no | 980,404 | 20,616 | 20 / Observe 4.0s, Walk 1.2s | REQUIRES_IMPROVEMENT (pending fit check) |
| 7 | `CLO_040_Historical_Persian_tunic` | Shorter Persian tunic for labourer | REQUIRES_VISUAL_REVIEW | no | 997,772 | 20,616 | 20 / Observe 4.0s, Walk 1.2s | REQUIRES_IMPROVEMENT (pending fit check) |
| 8 | `HUM_IND_001` | Human host A (1.74 m) — dress in Persian robe | REQUIRES_VISUAL_REVIEW | yes | 2,261,692 | 50,444 | 20 / Observe, Walk, Greet, Inspect, Bend | MIDGROUND (hero candidate, unproven) |
| 9 | `HUM_IND_002` | Human host B (1.61 m) — dress in Persian tunic | REQUIRES_VISUAL_REVIEW | yes | 1,752,512 | 38,064 | 20 / Observe, Walk, Greet, Inspect, Bend | MIDGROUND (hero candidate, unproven) |
| 10 | `TER_016_Dunes` | Desert terrain heightfield 150×150 m, h≈9.6 m | APPROVED_BACKGROUND | no | 481,220 | 12,800 | 0 / — | BACKGROUND |
| 11 | `MAT_018` Adobe (zip) | Mud-brick/adobe surface for procedural yakhchāl dome + walls | REQUIRES_VISUAL_REVIEW | n/a | 568,796 | — | — | REQUIRES_IMPROVEMENT (runtime review pending) |
| 12 | `MAT_026` Water (zip) | Water surface (qanat channel / meltwater / ice-pit water) | REQUIRES_VISUAL_REVIEW | n/a | 259,883 | — | — | REQUIRES_IMPROVEMENT (runtime review pending) |

No asset is classified HERO: nothing in the library is hero-approved, and
metadata alone cannot promote one. Nothing is REJECTED yet either — rejection
needs the visual pass.

## Per-asset detail, limitations, flags

1. **HSE_HIST_009_Windcatcher** — best of 10 windcatcher houses by tris
   (2,976; others 1,020–2,472). Bounds 11.1 × 9.1 × 16.0 m, 1 mesh/6 prims,
   8 materials (Wall, Timber, Frame, Recess, Cover, Hardware, Plinth, Brick),
   16 textures — but all **96×96 px**. Limitation: "Representative
   reconstruction only. Cosmetic fenestration, exterior shell."
   ⚠️ **Primitive-risk flag: 2,976 tris for a 9 m building is very low** —
   background village silhouettes only; will not survive a close Spidercam
   pass. The yakhchāl dome itself must stay procedural (no domed building
   exists in the library — see Gaps).
2. **ANM_018_Camel** — only camel in library. V9-revised ("tangent
   microrelief and PBR tuning"), 1 mesh/23 prims, 8 materials, 8 textures
   (2× 256², 6× 128²), 16 joints (Chest/Neck/Head/Tail + 4× Limb/Shank/Foot —
   no toe/knee detail beyond shank), bounds 0.81 × 2.65 × 2.90 m (height to
   head 2.65 m is tall; check hump height vs head). Clips: Look (3.6 s,
   3 channels), Walk (1.30 s, 15 channels). Limitation: "Study only. Check
   silhouettes, deformation, species details, ground contact and performance
   before scene use." ⚠️ One-hump vs two-hump unknown from metadata — critical
   for Persian dromedary correctness; check first at inspection.
3. **PLT_005_Palm** — tallest/most detailed of 5 palms (11.6 m, 10,400 tris).
   7 materials (Cambium + Foliage 1–6), textures **64×64 px** — fronds will be
   soft up close. Limitation: "Static landscape silhouettes. No wind rig. Leaf
   webs use reverse faces for Muse." Instance with rotation/scale variety;
   keep out of macro shots.
4. **OBJ_036_Amphora** — 0.34 m tall, 22,944 tris (dense turned profile),
   2 materials (Thrown glaze, Slip), 1 texture 192². Limitation: "Turned
   studio collection. Open seam and separate handle shells. Visual meshes
   only." Scale up ×2–3 for storage-jar use; glaze may read too glossy/modern
   for mud-brick storage — material tweak likely.
5. **OBJ_033_Water_matka** — 0.28 m, 19,872 tris, same pottery set/limits as
   amphora. Round clay water pot — good for water-carrying beats; scale to
   ~0.45 m. (Alternative: `OBJ_037_Storage_jar`, 19,872 tris, not downloaded.)
6/7. **CLO_039 robe / CLO_040 tunic** — ⚠️ **identical template**: same
   20,616 tris, 11,067 verts, 14 prims, 4 materials (Tailored weave, Woven
   edging, Piping, Lining), 2× 256² textures, same 20-joint skeleton with
   **joint names identical to the human hosts** (root/pelvis/spine-3/…), same
   Observe/Walk clips. Only difference is hem height (robe bounds y 0.113–1.422,
   tunic y 0.615–1.422). So robe-vs-tunic variety is length only; colour/pattern
   variation must come from our material work. Limitation: "Host specific.
   Hide covered body and default clothes. Cloth simulation and intersections
   require review." Which host they were tailored on is not recorded — fit on
   HUM_IND_001/002 must be verified visually; no headwear/turban included.
8/9. **HUM_IND_001 / HUM_IND_002** — highest-detail humans in the library
   (50,444 / 38,064 tris vs ~25k for the 96 role variants), V9-revised (iris
   fibres, microrelief, Greet/Inspect/Bend added). Clips: Observe 4.0 s,
   Walk 1.2 s, Greet/Inspect/Bend 4.2 s each. Materials: 001 has Cotton, Twill,
   Complexion, Hair, Sclera, Iris, Pupil, **Veshti, Woven border** (default
   clothing is Indian — must hide under Persian garments); 002 same minus
   veshti set. Textures only **96–128 px** — faces will not hold macro
   close-ups. Limitation: "Inspect hair, neck, cuffs and joint weighting
   before use." ⚠️ **Gender is not recorded in metadata** for any of the 100
   humans; 001 (1.74 m) / 002 (1.61 m) are presumed a male/female base pair
   but that is unverified — confirm at inspection before casting
   male+female roles. No historical/Persian human exists; these are modern
   Indian base bodies to be re-dressed. License: "CC0 inputs, original
   additions".
10. **TER_016_Dunes** — 150×150 m open heightfield, 12,800 tris (81×81 grid),
    1 material, 1 texture 321². Limitation: "Open heightfield. Water and
    foliage are surface cues only. Use at landscape scale." Flat-ish desert
    backdrop/far ground; near-ground detail (ice pits, channels) stays
    procedural. Mountain alternative not downloaded: `TER_041–045_Mesa`
    (h≈49–51 m) or `TER_001–005_Alpine` (h≈60–69 m) for Persian-plateau
    backdrop — fetch on demand if the storyboard needs it.
11. **MAT_018 Adobe** — PBR zip (BaseColor 195 KB, Normal 284 KB, ORM 89 KB,
    surface.json: tile 1.0 m, fallback roughness 0.88). This is the mud-brick
    surface for the procedural dome/walls. Status REQUIRES_VISUAL_REVIEW,
    `material_approval` pending runtime review per index conventions.
    Alternatives: `MAT_017` Brick, `MAT_025` Terracotta (already in
    `imported/`), `MAT_043` Sandstone, `MAT_022` Sand (ground).
12. **MAT_026 Water** — PBR zip (tile 2.5 m, fallback roughness 0.12).
    "No transmission" per limitations — surface cue only, not volumetric
    water/ice. ⚠️ **No ice material exists in the library**; nearest is
    `MAT_027` FrostedGlass (not downloaded) as a possible ice-surface base.

## Gaps — requested types with no library asset

- **Domed / mud-brick building**: none. No dome/arch/vault/tower in 750
  entries. Yakhchāl dome + ice house remain procedural (Adobe/Brick materials
  above). Windcatcher houses are the only Persian architecture.
- **Wooden tool** (axe/shovel/pick/ladder/rope/basket/cart): none in the
  library at all. Ice-cutting tools stay procedural.
- **Ice**: no ice/snow/glacier asset or material (only FrostedGlass pack).
  Ice blocks/sheets stay procedural.
- **Historical human**: none — all 100 humans are modern Indian/American role
  variants; Persian identity must come from CLO_039/040 + headwear we add.
- **Headwear/turban**: none (only `CLO_050_Straw_hat`).

## Quality-risk summary (metadata red flags)

- Texture resolutions are tiny across the board (64–256 px; terrain 321 px).
  Expect soft surfaces in any close-up; hero macro shots should keep using
  procedural/layered materials, with library assets at mid/background range
  until inspection proves otherwise.
- Building/house tris (1–3k) are silhouette-grade, not hero-grade.
- Template repetition: robe=tunic geometry; all 50 objects share 19,872/
  21,408/22,944-tri turned profiles; all terrain is the same 12,800-tri grid.
  Variety must be manufactured (scale, material, colour) to avoid a
  copy-paste look.
- Everything except camel + humans is pre-V9 ("V8 Studio" generator). Their
  V9 batches will replace these files later — re-fetch and re-verify before
  final render if batches land in time; do not silently swap mid-production.

## Next step (when render slot frees)

Visual inspection pass, in priority order: camel silhouette/hump + Walk gait →
human faces/hair + robe/tunic fit on both hosts (and gender confirmation) →
windcatcher house at village distance → palm fronds → amphora/matka glaze →
Adobe/Water material tiling on a test dome/wall. Promote/demote classifications
only after that pass.
