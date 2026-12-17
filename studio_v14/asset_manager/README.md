# V14 Asset Manager + Import Pipeline (Workstream A)

Zero-cost, stdlib-first asset access/management/import for the 750-entry
library. Nothing in `studio_v12/` or the library was modified; all writes
are under `studio_v14/asset_manager/`, `studio_v14/importers/`,
`studio_v14/tests_asset/`.

Source of truth: `studio_v12/asset_import/asset_index_latest.json`
(repo `oddlyloopchannelofficial-max/3d_animation`, branch
`codex-v8-studio-01`, pinned commit
`ba902f3dacc5eeee704ff1f24d923262163a183d`, 383/700 revised, **zero HERO
approvals** — see `studio_v12/asset_import/V13_ASSET_SYNC.md`). The branch
tip moves live; re-pin + refresh the index snapshot before trusting
"up to date" for a final render.

## Files
- `asset_manager.py` — search/filter, script→required-assets,
  download-only-required (pinned-SHA raw route, SHA-256 verified, never
  re-downloads a verified cached file), cache registry + update detection,
  selection priority. CLI: `stats|search|script|download|registry|check-updates`.
- `cache/` — downloads land here (test: `MEC_021_Spring.glb`, 85,056 B).
- `cache_registry.json` — 34 cached files scanned across the three V12
  import dirs + `cache/`; 33 `up_to_date_at_pin`, 1
  `UPDATE_AVAILABLE_OR_MISMATCH` (`BLD_021_Workshop.glb` in
  `imported/` — its bytes do not match the pinned index; investigate
  before use, do not silently re-download over it).
- `../importers/import_asset.py` — 14-step import pipeline (see
  ASSET_IMPORT_GUIDE.md), manual-upload intake, missing-texture repair.
- `../importers/blender_inspect.py` — Blender 5.2.5 headless helper
  (inspect/convert/combine/transform/swap_material/retarget/render_still).
- `../tests_asset/run_tests.py` + `test_results.json` (also copied here) —
  reproducible capability tests with evidence; Q1–20 classifications.
  The 20 questions were defined by this workstream (asset access +
  modification) because no canonical Q1–20 list was supplied; each entry
  states the question it answers.

## Search / filter (verified)
Category, keyword (all-words), exact ID, kind (human/animal/clothing/
building/material/plant/terrain/mechanical/vehicle/furniture/object, from
path), gender (index records it: HUM_IND_031 = female — this corrects the
V13 sync note), host clothing compatibility, min bones, clip name,
material/texture counts, status, min version. Historical/modern is a
**keyword heuristic** (`era_of`) — the index has no era field; anything
unmatched is `neutral/unknown`, never guessed further.

Clothing: only garments authored for the requested host (or host-agnostic)
are returned. Other-host garments on the shared 20-joint skeleton are
**not** claimed compatible — the index itself says host-specific; that
needs a rendered fit check.

## Script → required assets
`script_to_assets(text, entries)` maps Yakhchāl-topic triggers (dome, ice,
desert/sand, mountains, water/pool/qanat, workers, Persian clothing,
camel, palms, village/windcatcher, vessels, mud-brick, tools, night sky,
food storage) to ranked candidates. Curated known IDs (V12/V13 evidence)
rank first, then selection priority. Gaps are flagged, not hidden: tools,
turban, true ice, domed yakhchāl, qanat geometry, sky/HDRI have **no**
library asset (procedural or manual request — see
MANUAL_ASSET_REQUEST_TEMPLATE.md).

## Selection priority (encoded in `selection_rank`)
1 HERO-approved → 2 manual upload → 3 upgraded (v≥9) → 4 improved (v2–v8)
→ 5 legal external (CC0/original licence, v1) → 6 procedural.
Tier 1 is empty in practice (zero hero approvals at the pin); this tool
never promotes an asset. Within a tier: approved-ish status, newer
version, more triangles.

## Honest limits
- Structural/byte verification ≠ visual quality, fit, deformation, or
  historical correctness. Every candidate still needs a rendered preview
  before any classification above background/midground.
- GLB bbox from accessors ignores node transforms (bind pose); Blender
  cross-check gives world bbox.
- Test-render hook = one 160×160 Cycles-CPU 4spp still (Workbench/EEVEE
  need libEGL, absent on this VM — verified failure, then Cycles used).
- Movement hook = clip/channel/target sanity; retarget proof is
  bone-head movement in Blender, not deformation quality.
