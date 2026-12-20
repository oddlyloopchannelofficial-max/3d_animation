# Batch 008 architecture review

Six additional CC0 candidates passed source, hash, geometry, Blender import and offline loader checks. Each carries visual review notes. The Ashoka pillar, Mumbai terminus and Mughal-style mosque have no verified historical grade. Four isolated repair copies remove twelve degenerate triangles. Original files are unchanged.

The Pisa candidate appears upright. Fitting a line through trimmed horizontal section centers gave an inclination of 0.016–0.069° from vertical in three height intervals. See [axis evidence](axis_check.json). Check the reference date and model orientation before adjusting the shaft. All six need dimensional review.

The delivery set now contains 83 architecture and 28 environment GLBs. The 326,370,700 original bytes become 175,636,896 delivery bytes, saving 46.18%. These versions use original geometry, including any unresolved topology issues. No material approval is implied. See [delivery checks](DELIVERY.json) and [motion and costume studies](DEVELOPMENT_007.md).

## Continuing the workflow

Use the workspace layout with master, categories, control, scratch, intake and review folders. The control folder is a working copy of Master_Control. Use the pinned Studio modules in scratch and Python dependencies in scratch/deps as described in README. After selecting licensed candidates, list them in control/009.txt using the numbered repository order, region, intended context and unique source slugs. The intake estimates disk needs and checks the license and source URLs. Staging and publication are separate to allow preview review.

```sh
bash control/stage.sh "$PWD" 009
```

Inspect the preview sheet, Blender evidence, license records and repairs. Record any fidelity concerns in intake/009-qualified.json. Compare available disk with the verification clone and Git pack estimate before pushing. Only after review use the following commands.

```sh
python control/ship.py . 009
bash control/checkpoint.sh "$PWD" 009
```

Refresh the compact profile and catalog regression counts when their coverage changes. Preserve the verified profile until the new copies are tested. The current catalog regression uses Node, Playwright and Chromium. The live Muse session remains unavailable. No process is scheduled.
