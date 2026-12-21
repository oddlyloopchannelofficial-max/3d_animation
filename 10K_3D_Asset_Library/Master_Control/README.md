# Muse V25

Follow [current instructions](PROGRESS.md) for compressed delivery and the current targets. The following V24 notes document the previous workflow.

# Muse V24 · Central control

[Current audit](PROGRESS.md) · [Pinned catalog](MASTER_ASSET_INDEX.json) · [Resume](NEXT_ACTION.md) · [Storage](STORAGE_TRACKER.json)

All ten private category repositories contain review candidates. Category commits in the central index pin the primary files, external dependencies, previews, license records, available repairs and animation studies. Original pre-V24 designs are excluded. Retrieved files remain ineligible for automatic production selection.

## Search and retrieve

Run inside Master_Control. Python 3 and a GitHub CLI session with read access to the private categories are needed for downloads. The CLI resolves by Git blob ID, checks SHA-256 and caches locally. Use an exact ID for loading. Use --categories with a parent directory of verified checkouts for local use.

```sh
python muse.py "Indian farmer"
python muse.py --id V24-MINT-ASIATIC-LION --cache /tmp/v24
python muse.py --id V20-PH-ARMCHAIR_01 --review --cache /tmp/v24
python muse.py --id V21-MINT-INDIAN-MAHARAJA-KING --study --cache /tmp/v24
blender -b --python-exit-code 1 -P muse.py -- --id V24-MINT-RICE-PLANT --cache /tmp/v24 --load
```

The study option selects a portrait Blender file. Review selects a repaired bundle where available. Each is a derivative, never a separate count. Source licenses cover CC0 assets. Powered by Poly Haven for the ten Poly Haven records. Mint models are AI approximations. No verified historical reconstruction is claimed.

## Reproduction

Use Blender 4.3.2. The portrait script reads the old master payload, which remains present alongside Master_Control. The veshti takes waist, length in metres and pleat count. The separate wrap is a contemporary design study. The corrected Studio render pass compensates for the renderer's vertical texture inversion and lowers exposure.

```sh
blender -b --python-exit-code 1 -P veshti.py -- /tmp/veshti.glb 0.84 1.01 7
blender -b --python-exit-code 1 -P portrait.py -- "$PWD/.." /tmp/portraits
blender -b --python-exit-code 1 -P check_motion.py -- /tmp/portraits /tmp/motion.json
blender -b --python-exit-code 1 -P bake.py -- /tmp/portraits /tmp/v24/scratch/bake
```

For Studio testing, obtain asset_manager.py from studio_v14/asset_manager, glb_loader_v3.py from studio_v12/asset_import and renderer_v3.py from studio_v12/renderer in 3d_animation at 2497d9c6576c9e38886c062264936d3c5d14d70c. Place those modules on PYTHONPATH. studio_test.py checks their hashes. Use NumPy, Pillow, pygltflib 1.16.5, ModernGL 5.13.0, EGL and FFmpeg. Studio here means the repository's offline modules. A connected Muse AI service was unavailable.

```sh
python studio_test.py /tmp/v24/categories
python render_corrected.py /tmp/v24/categories
python reel.py /tmp/v24 --test
python reel.py /tmp/v24
```

The silent 45-second review is generated in /tmp/v24. The custom EGL shader uses the Studio loader, three Blender motion bakes and seven static subjects with camera orbits. No walking, wildlife animation or mechanical validation is implied. The stills in Studio are diagnostic. The original, wider falloff and selected motion tests appear in motion_before.json, motion_after.json and motion.json. Only the selected pass was used for the updated studies.

## Maintenance

Use verify.py for local file checks, remote_check.py for fresh primary payload checks and retrieval_test.py for on-demand samples. Verified contains release receipts. Run similar.py with the parent library path to rank preview pairs. clean_faces.py creates isolated derivative copies. Preserve original glTFs and source licenses. Scripts under legacy represent the superseded batch 003 workflow. Do not use them on current releases.

## Batch 005 and the visual catalog

The two shield studies use the original Met Open Access front and rear images through UV projection. Their documented diameters were verified after export. Projection retains lighting from the source photographs. Relief depth, rear fittings and physical material response are inferred and need further review. Both GLBs were generated twice with matching hashes in Blender 4.3.2 using one thread. No dedicated scans or professional approvals are claimed.

```sh
python museum_sources.py /tmp/refs
blender -b -t 1 --python-exit-code 1 -P shields.py -- /tmp/refs /tmp/studies
python catalog.py /tmp/v24/categories /tmp/V24-Catalog.html
```

Open the resulting HTML offline to filter all records and inspect retrieval commands. Studio render checks cover 12 models. The initial 373 loader checks are in studio_results.jsonl and the two additional checks are stored in their respective central index entries. The private repository downloads need a logged-in GitHub CLI. SHA-256 verification and cache checks passed for one sample per repository after retrying a transient HTTP 503.

## Batches 006 and 007

[Development evidence and commands](DEVELOPMENT_007.md) cover the full-body gesture, historical headwear and compact delivery. The offline catalog supports batch, region, category, file size sorting, face count sorting and checksum search. Pass --delivery with the extracted delivery folder to resolve compact copies. The resolver checks the source fingerprint and the derivative hash.

## Batch 008

[Architecture checks and batch automation](DEVELOPMENT_008.md) cover the additional six assets, measured tower orientation, storage and next staging commands.
