

## Batches 159 and 160 · Six-action hip comparison and optical solids

Parent ac963801d637fbc084eb7298ed4af9fb3b4c68ce. Resolve published checkpoint with git log -1 --format=%H -- "3d designs/Quality Reports/V16/review160.md".

750 unique indexed IDs and paths. Initial upgrades 700/700. APPROVED_HERO 0/700. APPROVED_MATERIAL 0/50. Production 0/750. Muse 0/750. No runtime executable or connected Muse test service available. No final film.

Recovered damaged Batch 157 trial to its recorded hash. Active human and both material ZIPs unchanged. Trial 159 improves Walk and SitStand compression but Inspect remains below baseline. Solid transmission reimports passed in Blender. See 3d designs/Quality Reports/V16/review160.md.

Next batch 161. HUM_AME_001 — resolve Inspect compression with seam-aware weights, check waist in rear and side views and retest all six clips. Keep production GLB unchanged. Validate optical reference materials in Muse when available.

### Reproduction and limits

Original, rebuilt 157 and candidate 159 occupy successive rows of fit159.jpg. Columns show Observe, Walk, Greet, Inspect, Bend and SitStand. Each JSON tuple gives key count, min/max edge length relative to rest, and zero-based displayed key. 630 authored samples per file. Trouser edges over 2 mm above 690 mm. Selected frames show the hand raise and stance but insufficient detail to clear waist folds. Inspect minimum 0.685 vs original 0.719. Seat probe minimum 0.157 mm. No continuous collision clearance inferred. Blender 4.3.2 imported all six candidate actions.

Compile Tools/proof.cpp with g++ -shared -fPIC -O3 and set PROOF_SO to the absolute output path. In scratch copy Humans/American/HUM_AME_001.glb to original.glb and Quality Reports/V16/HUM_AME_001.glb to rebuilt.glb. Run python /path/to/Tools/fit159.py. The prior trial contained 786446 of 1838820 declared bytes. Rebuilt using adjust factor 1.55, smooth one pass at 0.45 and relax from v16_local.py. Verify SHA-256 in fit159.json.

For optical tests copy the two indexed ZIPs to MAT_026.zip and MAT_027.zip in an empty scratch directory. Run blender -b -t 3 --python-exit-code 1 -P /path/to/Tools/solid160.py. Archive results with _solid160 suffix. Closed sphere and 180 mm bevelled slab passed welded manifold and positive volume checks after export and reimport. Water shows a strong blue tint and distinct checker. Frosted glass diffuses the checker but grain remains visible at 96 samples. Physical volume absorption, close-ups and runtime shader fidelity remain unverified. These GLBs are test fixtures only.
