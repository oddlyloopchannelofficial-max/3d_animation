# studio_v12/asset_import

## Purpose
Import external/library assets (GLB etc.) into V12 pipeline without overwriting concurrent library work.

## Current baseline source
GitHub library branch codex-v8-studio-01, 700 GLB + 50 packs in '3d designs'.
Binary download UNBLOCKED 2026-12-16 (see BINARY_ACCESS_REPORT.md): repo is
publicly readable; raw.githubusercontent pinned to commit + size/SHA-256
verification works, connector get_file_contents returns base64 binary, sparse
clone works. Four verified candidates in imported/ (manifest.json there).
Local procedural assets in projects/005_yakhchal_ice/quality_v2/assets_v2.py.

Reference only — do not copy/overwrite validated code yet.

## Status
DOWNLOAD VERIFIED (pinned 3e1715f2, batch 23/180-700; branch advancing live,
batch 25/190-700 at last check). Render preview still pending (queue busy).
Zero hero approvals in library; visual review still required per asset.

## Next action
Render/import preview of imported/ candidates when render slot frees; fetch
further assets on demand with fetch_assets.py. Do not overwrite library; use
isolated files/branch. No bulk download (~0.5 GB library).
