# Muse V24 master control

Start with [the audit](PROGRESS.md), [checkpoint](RESUME_CHECKPOINT.json), [next operation](NEXT_ACTION.md) and [batch sheet](Batch-003.jpg). All assets are restricted to review in this adapter. Copyright terms and quality gates are separate. The old V21 index remains intact.

## Search and load

Run from this folder with Python 3, curl, Git and Blender 4.3.2. Search ranks catalog words. An exact ID is required for loading. Check descriptions before use. No automatic period or costume inference is made.

```sh
python muse.py 'find an Indian farmer'
python muse.py --id V24-MINT-ANCIENT-ROMAN-WOMAN --cache /tmp/v24-cache
blender -b --python-exit-code 1 -P muse.py -- --id V20-PH-ARMCHAIR_01 --cache /tmp/v24-cache --load
```

Supply `--categories /path/to/categories` to prefer staged files. Without local payloads, the resolver downloads the first 200 records from a pinned GitHub revision and batch 003 from Mint. It checks each dependency before use. No cross-repository remote approval is implied.

## Regenerate studies

Use an empty output folder. These are artistic studies with no reconstruction or fitting claim. The animation files use the four original CC0 inputs from the parent library. The final argument list for the wrap is waist in metres, length in metres and pleat count.

```sh
blender -b --python-exit-code 1 -P veshti.py -- /tmp/veshti.glb 0.84 1.01 7
blender -b --python-exit-code 1 -P portrait.py -- "$PWD/.." /tmp/portraits
blender -b --python-exit-code 1 -P film.py -- /tmp/portraits /tmp/shots
ffmpeg -framerate 15 -i /tmp/shots/%04d.jpg -pix_fmt yuv420p -c:v libx264 -crf 18 -movflags faststart /tmp/Portrait-review.mp4
```

## Evidence and maintenance

`recovery.jsonl` retains three original image failures. `repairs.jsonl` supersedes them and `003.jsonl` covers the new files. `QUALITY_TRACKER.json` combines these results by ID. Run `verify.py` after extracting or copying the category archive. Run `remote_check.py` only after repository access is available. It performs fresh shallow clones and checksum comparisons. The reference for each asset is in SOURCE_REGISTRY.json. Powered by Poly Haven for the ten Poly Haven records.
