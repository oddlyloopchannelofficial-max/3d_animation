# Binary GLB access report — V12 Phase 2

Date: 2026-12-16 evening IST. Repo `oddlyloopchannelofficial-max/3d_animation`,
branch `codex-v8-studio-01`, directory `3d designs`.
No rendering done (render queue busy); network/metadata + stdlib parsing only.

## Verdict: UNBLOCKED — binary download works, three independent routes proven

The prior finding ("no authorized binary download route, git egress timed out")
no longer holds. The repository is **publicly readable**: unauthenticated
`raw.githubusercontent.com` and `git ls-remote`/clone succeed from this VM with
no credentials sent. Four candidate assets (human, building, animal, material
pack) were downloaded pinned to a commit SHA and **every one matched the
index size and SHA-256 exactly**. Files are in `imported/` with
`imported/manifest.json`; reusable fetcher is `fetch_assets.py`.

Privacy note for the user: because raw unauthenticated download works, anyone
with the repo URL can download the whole 700-GLB library. If that is not
intended, the repo visibility should be changed on GitHub (that would break
route (b)/(a) unauthenticated, but connector route (c) would still work).

## 1. Branch state (live-advancing during investigation)

Concurrent library work was committing roughly one batch per minute:

| Time (UTC) | Tip | Message |
|---|---|---|
| prior finding | `01ed4f0e` | V9 batch 13 (130/700) |
| 2026-12-16T16:52:14Z | `52472ff45b27cc85e51acbcdd0fd87d27ca037b3` | V9.3 batch 22 • Owl through Flamingo (175/700) |
| 2026-12-16T16:52:53Z | `3e1715f272f8ebc1d9a43cbdf068b632835882dc` | V9.3 batch 23 • Woodpecker through Robin (180/700) |
| 2026-12-16T16:54:54Z | `3ab2ac7c8950f6f90fe63263c7187cbc42f34ed0` | V9.3 batch 24 • BlueJay through Albatross (185/700) |
| 2026-12-16T16:55:55Z | `cb95ce4fc524ae3454c6bac3c3d2dba16251508b` | V9.3 batch 25 • Toucan through Heron (190/700) |

Downloads below are pinned to `3e1715f2` (batch 23). Batches 23–25 are birds
only, so the four candidates are unaffected; the building hash was identical
at batch 23, 24 (sparse clone) and via connector.

`PROGRESS.md` (snapshot saved as `PROGRESS_snapshot.md`, ends at batch 22):
750/750 inventoried = 700 GLB + 50 surface packs, categories of 50 (Humans
100), **zero hero approvals**, Blender/SHA/rig checks are technical only.
`Quality Reports/Review.json`: 350 APPROVED_BACKGROUND / 112
APPROVED_WITH_LIMITATIONS / 288 REQUIRES_VISUAL_REVIEW, 8 blocked studies.
`Quality Reports/V9_replacements.json` exists (34,917 bytes; `search_code`
returned 0 with `incomplete_results:true` — directory listing found it):
180 replaced assets, batches 1–23, each with old/new SHA-256 and
`blender_actions`. Quality reports present include `V9_baseline.json`
(406,078 B), `V92_14.md`, `V93_15.md`…`V93_23.md` + motion JSONs,
`Review.json`, `Blender.json`, Cast/Contact reports. V93_22/V93_23 confirm:
Cycles proof sheets, skin/normal/weight checks, 17 sampled poses/clip,
"Movement needs full-cycle review. No hero or Muse sign-off."

Index snapshot (`asset_index_snapshot_3e1715f2.json`, 680,516 B, 750 entries):
status counts now **350 APPROVED_BACKGROUND / 106 APPROVED_WITH_LIMITATIONS /
294 REQUIRES_VISUAL_REVIEW** — 6 entries moved limitations→review vs
PROGRESS/Review during V9 revision. No HERO status anywhere;
`default_selection` is false/absent for all. Total library size
524,041,392 bytes (GLBs 493,568,292) — bulk download is ~0.5 GB, so
fetch-on-demand per production is the right pattern.

## 2. Candidates selected (smallest suitable per type)

| Type | ID | Repo path | Size | Status | SHA-256 |
|---|---|---|---:|---|---|
| Rigged human | `HUM_IND_030` "Cycling courier 030 (Indian)" | `3d designs/Humans/Indian/HUM_IND_030.glb` | 1,353,528 | REQUIRES_VISUAL_REVIEW | `afffee1eb1669e5dae99e00cb15b488bf41963261cebb0d4ecdb01d257d58cc7` |
| Building | `BLD_021_Workshop` | `3d designs/Buildings/BLD_021_Workshop.glb` | 236,368 | APPROVED_BACKGROUND | `1934bf6bf0f0af4056ca848a4c7fa48951216076d373509f2d245afd1910fffd` |
| Animal | `ANM_043_Snake` | `3d designs/Animals/Land and Water/ANM_043_Snake.glb` | 648,952 | REQUIRES_VISUAL_REVIEW | `95bad98b5b6110c0d87f85a692497c77160f2ea3f19b4db55d869bc0bcdce593` |
| Material pack | `MAT_025` Terracotta | `3d designs/Materials and Textures/MAT_025_Terracotta.zip` | 206,644 | REQUIRES_VISUAL_REVIEW | `0bdfa00ea9800153b647db948ad2deb1c6268c5cabf16f3c0b12f34c2a33e014` |

Limitations from index: human — "Adult crowd study. Review wrist and hem
intersections, headwear fit and facial detail. Clothing is illustrative."
(20 bones, clips Observe/Walk/Greet/Inspect/Bend, V9 batch 9 replacement,
license "CC0 inputs, original additions"). Building — "Street exteriors,
fixed doors and opaque glass. No working interiors." (static, not yet
V9-revised). Snake — "Study. Motion, close-up and Muse checks pending final
sign-off." (15 bones, Slither, V9.3 batch 18). Terracotta —
`material_approval: PENDING_RUNTIME_REVIEW`, tiling surface, scalar fallback.

## 3. Routes tried (evidence)

### (a) git — WORKS now (previously timed out)
```
$ timeout 45 git ls-remote https://github.com/oddlyloopchannelofficial-max/3d_animation.git refs/heads/codex-v8-studio-01
3e1715f272f8ebc1d9a43cbdf068b632835882dc  refs/heads/codex-v8-studio-01   exit:0
$ git clone --depth 1 --branch codex-v8-studio-01 --filter=blob:none --sparse <url> sparse_test
clone_exit:0; git sparse-checkout set "3d designs/Buildings" → sparse_exit:0
BLD_021_Workshop.glb 236368 bytes, sha256 matches index. Clone dir 25 MB, ~40 s total.
```
Works, but heavier than raw per-file. Useful if many files from one folder
are needed. (Test clone deleted after verification.)

### (b) raw.githubusercontent.com — WORKS, recommended
```
$ curl -sS -L -o raw_bld.glb 'https://raw.githubusercontent.com/oddlyloopchannelofficial-max/3d_animation/codex-v8-studio-01/3d%20designs/Buildings/BLD_021_Workshop.glb'
http:200 size:236368 time:1.08s exit:0   sha256 == index
```
All four candidates then fetched pinned to commit `3e1715f2…` (URL-encoded
paths): HTTP 200 each, 0.77–1.90 s, **size_match and sha_match true for all
four**. No credentials/headers sent.

### (c) GitHub connector — WORKS for binary download (no blob tool needed)
`list-tools`: 46 tools, no blob-specific tool. But `get_file_contents` on a
GLB returns base64 binary:
```
call-read-tool get_file_contents path="3d designs/Buildings/BLD_021_Workshop.glb" ref=refs/heads/codex-v8-studio-01
→ exit:0, 315,572-byte response, "successfully downloaded binary file (SHA: 61605d20…)"
  resource: {blob: <base64>, mimeType: application/octet-stream, uri: repo://…/sha/3ab2ac7c…/contents/…}
  decoded: 236,368 bytes, magic glTF, sha256 == index
```
So the connector is text-only for **push** (per BINARY_UPLOAD_STATUS.md) but
binary-capable for **download**. ~33% base64 overhead; best fallback if raw
egress is ever blocked again, and the only route that survives the repo
going private.

### (d) codeload archive — reachable but NOT usable per-file
HEAD: HTTP 200, `content-type: application/zip`, no content-length.
Range request `curl -r 0-1023` was **ignored**: server streamed the archive,
95,595,700 bytes received in 40 s before timeout (curl exit 28; partial file
deleted). Whole-branch zip would be >0.5 GB. Do not use for single assets.
Unauthenticated `api.github.com` HEAD returned `403 rate limit exceeded` —
not a viable route either.

### (e) Local caches — candidates NOT present locally
`~/workspace/3d_animation/3d designs` is the old 21-entry local library:
8 GLBs, 0 ZIPs, no `asset_index.json`. Zero pre-existing copies of any of
the four candidate filenames anywhere under `~/workspace`. The 700-GLB
library existed only on GitHub until this import.

## 4. Verification of downloaded files (python3 stdlib only)

GLB header magic `glTF`, version 2, declared length == file size, one BIN
chunk each. Parsed counts match the index exactly:

| File | Meshes/prims | Materials | Textures/images | Skins/joints | Animations | Vertices | Triangles |
|---|---|---|---|---|---|---:|---:|
| HUM_IND_030.glb | 1 / 13 | 9 | 10/10 | 1 / 20 | 5: Observe, Walk, Greet, Inspect, Bend | 12,579 | 24,680 |
| BLD_021_Workshop.glb | 1 / 8 | 9 | 9/9 | 0 | 0 | 3,658 | 1,828 |
| ANM_043_Snake.glb | 1 / 9 | 10 | 3/3 | 1 / 15 | 1: Slither | 4,221 | 7,736 |

No glTF extensions used/required. Generators: "V9 surface and motion
revision" (human), "V8 Studio" (building, snake).
`MAT_025_Terracotta.zip`: `zipfile.testzip()` → None (OK); entries
BaseColor.png 109,182 / Normal.png 50,372 / ORM.png 46,496 / surface.json 184.

Saved to `studio_v12/asset_import/imported/` (+ `manifest.json` with index
entry, download record and parse results per asset). **Not rendered yet** —
per instruction, render/import preview waits for a free render slot.
Download verification proves byte identity with the library, not visual
quality: human/animal/material remain REQUIRES_VISUAL_REVIEW, zero hero
approvals in the whole library.

## 5. Recommended workflow going forward

1. Per production, pick IDs from the index (respect status/limitations;
   nothing is hero-approved, close-up inspection still required).
2. `python3 studio_v12/asset_import/fetch_assets.py <ID> [<ID>…] --ref <tip-sha>`
   — downloads pinned to a commit, verifies size+SHA-256, refuses mismatches.
3. Refresh the index snapshot via connector `get_file_contents`
   (`3d designs/asset_index.json`) whenever the branch advances materially;
   record the pinned commit in the production manifest.
4. Never bulk-download all 750 (~0.5 GB) or use codeload; sparse clone only
   for whole-folder needs. Do not write back to the library branch.

## 6. Fallback: user-upload ZIP workflow (only if routes above break)

Not needed now, but supported: user zips the wanted files keeping the
`3d designs/…` folder structure (e.g. `Humans/Indian/HUM_IND_030.glb`,
plus `asset_index.json` if newer), uploads the ZIP in chat; we unzip into
`studio_v12/asset_import/imported/`, verify each file's size+SHA-256 against
`asset_index.json`, parse GLB headers/counts, and record a manifest entry —
same verification as §4 before any render use.
