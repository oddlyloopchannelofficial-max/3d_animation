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

## Non-destructive review copies

The category archive contains original meshes with the three repaired glTF references. Generate separate filtered copies in a new folder with Python and NumPy. The review files preserve the original records. Do not add them to the acquisition count.

```sh
python clean_faces.py /workspace/categories /tmp/v24-review
blender -b --python-exit-code 1 -P audit.py -- /tmp/v24-review /tmp/v24-review/edits.json /tmp/v24-review/reimport.jsonl
python verify_clean.py /tmp/v24-review
python similar.py ..
blender -b --python-exit-code 1 -P check_motion.py -- /tmp/portraits /tmp/v24-motion.json
```

All 234 flagged triangles were exactly zero area at source. The 71 reimports retained bounds at five decimal places, UV presence, material counts and image dimensions. School Desk lost a distinct unused point in Blender after filtering. Its bounds did not change. Comparison of all 39,060 preview pairs ranked visually unrelated subjects together in some cases. The 12 nearest pairs in Similarity.jpg showed no clear duplicate. Do not treat this single-view test as proof of uniqueness.

The motion files record maximum fractional edge length change on rest edges longer than 0.0001 scene units. motion_before.json is the first pass, motion_after.json the wider weight transition trial, and motion.json the selected result. Widening the transition helped three figures but worsened the farmer. The farmer uses the original transition and smaller head angles to limit distortion around the tool. The bottom tenth of each mesh stayed fixed through all frames. This is a standing upper-body test. No walking, cloth or facial approval follows from it.
