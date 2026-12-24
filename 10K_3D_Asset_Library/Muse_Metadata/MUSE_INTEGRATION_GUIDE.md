# Offline integration guide

This index supplements the existing Muse V24/V25 scene adapter contract and Master_Control manifests without modifying them. No connected Muse runtime has been observed. Review-only selection is mandatory.

## Search and identify

```sh
python muse_metadata.py "Indian bronze statue" --region Indian
python muse_metadata.py "wooden dining table" --category objects
python muse_metadata.py "animated human character" --category "modern humans"
python muse_metadata.py --id V36-KHR-RIGGEDFIGURE
python muse_metadata.py --approved
```

The last command returns an empty list. Search rankings are token-based and inferred; inspect actual source evidence, candidate metadata and original model. Every result locates its canonical record using category shard and line; every record has source and license data. Check the existing review and validation statuses; no production approval may be inferred.

## Verify and retrieve

```sh
python muse_metadata.py --id V36-KHR-RIGGEDFIGURE --retrieve --cache /tmp/muse-review
```

The utility requires GitHub CLI read access with login `oddlyloopchannelofficial-max` only, or explicit local category checkouts via `--local-categories`. It validates per-file Git blob SHA metadata, part byte count and SHA-256, ordered multipart package checksum, gzip decompression, original size and SHA-256, and preserves dependency paths. It writes required attribution next to the primary file. It never changes an original or marks it approved. Pinned revision and content hashes come from the existing manifest. Do not expose tokens or use the Primary account. A local source that fails verification must never be loaded.

For tool or runtime acceptance, independently test the target Muse build for scale/orientation, texture and material decoding, rig/bind pose, animation clip playback, contact, deformation, scene persistence and rendered output. Preserve review-only status until actual tests pass.

## Future acquisition maintenance

After each successful acquisition batch, read the current pinned master, recheck IDs and acquisition locks, preserve existing files and history, and regenerate/extend these records from the latest verified index, license and quality registries plus available SHA-matched originals. The supplied builder can be run with --base, --workspace, --source-commit, --out, --date and --sample-readbacks. Record a fresh verification date and independently rerun representative retrieval, search and schema checks; never copy old readback results as new evidence. Preserve unknown fields and source context. Do not create competing canonical systems. Regenerate central JSONL/CSV locators, category/search/retrieval indexes, progress and review queue, verify canonical coverage and publish non-force on the acquisition branch only after mandatory review. Metadata never counts as a new asset. The current builder includes snapshot-specific defaults; explicitly pass the latest acquisition snapshot and evidence paths for new runs. Update schema/test reports for new batches using the same record contract. Preserve category repositories and original binaries.


## V48 licensing gate
Master JSONL and CSV include source license permissions and evidence references. A source grant does not imply complete rights clearance or technical readiness. Only records with commercial eligibility approved and a separate production clearance can be selected for commercial production. Pending and restricted assets are excluded.
