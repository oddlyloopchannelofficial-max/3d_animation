# Renderer V2 preserved baseline (recoverable)

Exact, unmodified copies of the Quality V2 validation-round sources, taken
2026-12-16 for the V12 studio audit. **Do not edit these copies** — V12 work
goes in new files; this folder is the rollback/reference point.

| File | Source | Source commit | SHA-256 (source == copy, verified `cmp` + `sha256sum`) |
|---|---|---|---|
| `renderer_v2.py` (734 lines) | `projects/005_yakhchal_ice/quality_v2/renderer_v2.py` | `b0f6cb2c` (branch `muse-yakhchal-005`) | `7b555e79a0fd98a7cfb76150518e1ea6d9cc7e877d13a6db4abfc0ed60113238` |
| `assets_v2.py` (729 lines) | `projects/005_yakhchal_ice/quality_v2/assets_v2.py` | `b0f6cb2c` (branch `muse-yakhchal-005`) | `df2a948a86875497feb6cecb27d0a51dc3543c3474e5721d201e977876ed0156` |

Notes:

- Originals were not modified.
- These files are **not standalone**: `renderer_v2.py` imports `geometry`
  (from `production_system_v6/hybrid/`, put on `sys.path` by `prod.py`), and
  `assets_v2.py` does `from prod import *` (shared_prod) plus `env_assets`
  and `skinning` from the hybrid folder. Recovering the baseline means
  restoring those dependencies too (see `../RENDERER_AUDIT.md` §1).
- The V11 project carries its own diverged copies
  (`projects/005_yakhchal_v11/renderer_v2.py` / `assets_v2.py`, different
  hashes: frustum-culling hook + stronger height haze in the renderer;
  texture/colour tweaks in assets). Those are **not** this baseline.
