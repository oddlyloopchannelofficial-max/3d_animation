# V13 asset sync — library at 383/700 (download + classify only, NO rendering)

Date: 2026-12-17 IST. Fetcher: `fetch_v13.py`; output `imported_v13/` +
`imported_v13/manifest.json` (17 new downloads, 12.27 MB; 12 V12 assets
reused after re-verification). Structural classification only — **no asset
is HERO_APPROVED, and none can be from this pass**: the library itself has
zero hero approvals, and byte/structural checks say nothing about how an
asset looks in our renderer. Promote/demote only after rendered previews.

## Source state (verified, not assumed)

- Repo `oddlyloopchannelofficial-max/3d_animation`, branch
  `codex-v8-studio-01`, pinned commit
  **`ba902f3dacc5eeee704ff1f24d923262163a183d`** — "V11 resume batch 64",
  2026-12-17T08:30:50Z (full SHA confirmed via GitHub `list_commits`).
  ⚠️ The branch is still advancing live: at sync time `list_commits` already
  showed batch 65 (`d207b699…`, 08:31:36Z) and batch 66 (`70d42112…`,
  08:32:09Z) above the pin. All downloads/index checks stay on the
  `ba902f3d` pin + `asset_index_latest.json` snapshot; do not chase the tip
  mid-correction.
- **383/700 evidence**: `PROGRESS_latest.md` ends "V10 batch 64 …
  383/700 initial. Next OBJ_031_Terracotta_planter." Independently, the
  index (750 entries) contains exactly **383 GLBs at version ≥9**
  (338 v9 GLBs + 45 v10; the other 50 v9 entries are the material ZIPs).
  Version counts: v9=388, v10=45, v1=307, v2=8, v3=2.
  Status counts: REQUIRES_VISUAL_REVIEW 429, APPROVED_BACKGROUND 220,
  APPROVED_WITH_LIMITATIONS 56, VISUAL_REVIEW_PENDING 45. **Zero entries
  carry any HERO status.**
- What the revision wave has reached: Vehicles, Birds, both Human sets,
  Animals, Buildings, Furniture (35 v9 + 15 v10), Everyday Objects
  OBJ_001–030 (v10), all 50 material packs (v9), 3 clothing items.
  **Still unrevised v1: all Historical Houses, Trees/Plants,
  Mountains/Terrain, Mechanical Components, Modern Houses, OBJ_031–050,
  and almost all Clothing** — i.e. precisely the Persian robe/tunic,
  windcatcher houses, palms, dunes/mountains and matka/amphora we depend
  on. Their batches have not landed yet; expect replacement files later
  and re-verify before any final render.

## What changed vs V12 imports — nothing in our set

All 12 `imported_yakhchal/` assets were compared against the latest index:
**identical version and identical SHA-256 for every one** (humans/camel/
Adobe/Water v9; robe/tunic/palm/dunes/windcatcher/amphora/matka v1), and
each local file re-verified size+SHA-256 against the latest index
(`reused_unchanged` in the manifest). Per instruction they were **not
re-downloaded**. Batches 42–64 (Buildings, Furniture, OBJ_001–030) contain
no Yakhchāl-relevant upgrades except the v10 vessels below. So the V13
correction cannot lean on newer library geometry for its known defects
(face/turban/beard, camel texture/muzzle/feet, cone mountains, cartoon
palm, adobe scale) — those remain our procedural/renderer fixes, exactly
as the V12 gate verdict implied.

## New downloads (17) — all size+SHA-256 verified at the pin

| Asset | Ver / index status | Tris / bones / clips | Textures | Classification | Use in tests 01–10 |
|---|---|---|---|---|---|
| `HUM_IND_031` (1.75 m) | v9 / REQUIRES_VISUAL_REVIEW | 29,138 / 20 / Observe 4.0s, Walk 1.2s, Greet/Inspect/Bend 4.2s | 10 (96–384px) | REQUIRES_VISUAL_REVIEW | 01,02,03,09,10 alt/crowd host (highest-tri crowd male-sized) |
| `HUM_IND_043` (1.58 m) | v9 / REQUIRES_VISUAL_REVIEW | 29,170 / 20 / same 5 clips | 10 (96–384px) | REQUIRES_VISUAL_REVIEW | 01,03,09,10 alt/crowd host (highest-tri crowd female-sized) |
| `CLO_042_Historical_merchant_clothing` | v1 / REQUIRES_VISUAL_REVIEW | 24,636 / 20 / Observe, Walk | 2×256² | REQUIRES_VISUAL_REVIEW | 03 merchant variant; same template family as robe/tunic |
| `CLO_015_Traditional_shawl` | **v3** / REQUIRES_VISUAL_REVIEW | 18,016 / 20 / Observe, Walk | 2×256² | REQUIRES_VISUAL_REVIEW | 03 shawl/headscarf proxy only — not a turban |
| `CLO_014_Salwar_kameez` | v1 / REQUIRES_VISUAL_REVIEW | 18,396 / 20 / Observe, Walk | 2×256² | REQUIRES_VISUAL_REVIEW | 03 female garment candidate |
| `PLT_003_Palm` (10.6 m) | v1 / APPROVED_BACKGROUND | 9,104 / 0 / — | 7×64² | BACKGROUND | 06,09 palm variety at distance only |
| `TER_003_Alpine` (150×150 m, h 69.4) | v1 / APPROVED_BACKGROUND | 12,800 / 0 / — | 1×321² | BACKGROUND | 06 far backdrop only |
| `TER_045_Mesa` (h 51.5) | v1 / APPROVED_BACKGROUND | 12,800 / 0 / — | 1×321² | BACKGROUND | 06 far plateau backdrop, haze required |
| `MAT_017` Brick (zip) | v9 / REQUIRES_VISUAL_REVIEW | — | 3×512², tile 1.04 m | REQUIRES_VISUAL_REVIEW | 05,08,10 mud-brick wall/dome alt to Adobe |
| `MAT_022` Sand (zip) | v9 / REQUIRES_VISUAL_REVIEW | — | 3×512², tile 1.0 m | REQUIRES_VISUAL_REVIEW | 06,09 sand ground |
| `MAT_027` FrostedGlass (zip) | v9 / REQUIRES_VISUAL_REVIEW | — | 3×512², tile 1.0 m, rough 0.39 | REQUIRES_VISUAL_REVIEW | 07 ice-surface **proxy**; no true ice pack exists |
| `MAT_043` Sandstone (zip) | v9 / REQUIRES_VISUAL_REVIEW | — | 3×512², tile 1.0 m | REQUIRES_VISUAL_REVIEW | 05,10 wall/buttress alt |
| `OBJ_023_Moon_flask` (0.23 m) | **v10** / VISUAL_REVIEW_PENDING | 32,832 / 0 / — | 1×384² | REQUIRES_VISUAL_REVIEW | 02,04,07 vessel; check glaze/scale |
| `OBJ_025_Gourd_vase` (0.25 m) | **v10** / VISUAL_REVIEW_PENDING | 26,688 / 0 / — | 1×384² | REQUIRES_VISUAL_REVIEW | 02,04,07 vessel; check glaze/scale |
| `OBJ_037_Storage_jar` (0.19 m) | v1 / APPROVED_BACKGROUND | 19,872 / 0 / — | 1×192² | MIDGROUND | 04,05,10 storage prop (scale up) |
| `HSE_HIST_007_Windcatcher` (9.9 m) | v1 / APPROVED_BACKGROUND | 2,472 / 0 / — | 16×96² | BACKGROUND | 05,06,09 village variety ≥15 m |
| `HSE_HIST_030_Terrace` (26.9 m wide) | v1 / APPROVED_BACKGROUND | 6,878 / 0 / — | 16×96² | BACKGROUND | 05,06,09 village massing; not Persian-specific |

Notes: human gender is **not recorded anywhere in the index** — 031/043 are
"male-sized/female-sized" by height only; confirm visually before casting.
New humans share the 20-joint skeleton and 5-clip set with HUM_IND_001/002
(Walk 1.2 s, 20 channels), so existing character/clothing code should apply
unchanged; garment clips are Observe/Walk only (no Bend/Greet/Inspect —
bend poses must come from the host skeleton, as in V12). V10 vessels are
denser (26–33k tris, 384² texture vs 192²) but their GLB generator string
still reads "V8 Studio" and the index status is VISUAL_REVIEW_PENDING —
treat as unproven until rendered.

## Reused V12 set (unchanged, local files re-verified)

| Asset | Ver | Classification (V12 visual evidence) | Tests |
|---|---|---|---|
| `HUM_IND_001` / `HUM_IND_002` | v9 | MIDGROUND (test01 PASS_WITH_LIMITS; not hero close-up) | 01,02,03,09,10 |
| `CLO_039` robe / `CLO_040` tunic | v1 | REQUIRES_IMPROVEMENT (identical template, tint/fit limits) | 03 |
| `ANM_018_Camel` | v9 | MIDGROUND (test04: one hump + gait ok; texture/muzzle/feet limit) | 04 |
| `PLT_005_Palm` | v1 | BACKGROUND (test06 cartoonish) | 06,09 |
| `TER_016_Dunes` | v1 | BACKGROUND (test06 dark arches up close) | 06,09 |
| `HSE_HIST_009_Windcatcher` | v1 | BACKGROUND (test05 primitive <15 m) | 05,06,09 |
| `OBJ_036_Amphora` / `OBJ_033_Water_matka` | v1 | MIDGROUND props (scale ×2–3 / to ~0.45 m) | 02,04,05 |
| `MAT_018` Adobe / `MAT_026` Water | v9 | REQUIRES_IMPROVEMENT (block scale; water = surface cue, no transmission) | 05,07,08,09,10 |

## Gaps — still no library asset (unchanged from V12)

- **Harvesting/ice tools**: no shovel/pick/axe/hammer/saw/basket/bucket/
  ladder/rope/cart anywhere in the 750 (keyword search; only false hits
  like Pickup/stool). Procedural.
- **Turban/headscarf**: none. Only `CLO_050_Straw_hat` (not downloaded —
  wrong culture/look) and the shawl proxy above. Procedural turban stays.
- **Ice material/model**: none; `MAT_027` FrostedGlass is the nearest proxy.
- **Historical/Persian human**: none; modern Indian hosts re-dressed.
- **Domed mud-brick building / yakhchāl**: none; dome stays procedural.
- **Camel**: exactly one in the library (`ANM_018`, unchanged).

## Honest limits of this pass

Downloads prove byte identity at the pin; GLB/ZIP parsing proves structure
(meshes/prims/materials/textures+pixel sizes/skins/joints/clips/bounds —
full detail in `imported_v13/manifest.json`). Neither proves visual
quality, fit, deformation, or historical correctness. Every new asset
above needs a rendered preview in tests 01–10 before any classification
above BACKGROUND/MIDGROUND is even discussed, and the known V12 defects
will not be fixed by this sync — the relevant library batches
(Clothing/Historical Houses/Trees/Terrain/OBJ_031–050) have not landed yet.
Re-run `fetch_v13.py` (after updating the pin + index snapshot) when they do.
