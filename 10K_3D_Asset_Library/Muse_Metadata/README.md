# Muse metadata V42 — review-only catalog

Coverage: 2,450 counted, verified 3D assets in the acquisition snapshot `43ed7750e2250c94478865b6ac1b6955195bef2b`. Seven non-counted studies/alternate scans are referenced separately; they are not new assets. The acquisition branch, indexes, original binaries, checksums and licenses are unchanged.

## Canonical structure
Each permanent asset ID occurs once in `records/<category>/part-NNN.jsonl`, in groups of up to 200 machine-readable individual JSON records. `master_asset_metadata.jsonl` and CSV are compact derived indexes with exact shard/one-based line locators, not competing canonical records. `category_index.json`, `search_index.json`, and `asset_retrieval_index.json` cover every ID. `reference_only_catalog.json` preserves links to seven excluded catalog entries. The JSON schema validates the current canonical records and permits documented extension. `pending_metadata_review.json` points to the individual review queue.

## Evidence and limitations
- 2,450 records have existing acquisition/geometry measurement and license-registry consistency checks. Rights are preserved from the prior evidence; this is not a fresh legal/source audit.
- 1,040 originals were matched by SHA-256 and freshly parsed for glTF structure. Remaining records retain prior measured data; unavailable fields remain UNKNOWN or PENDING_VALIDATION. glTF convention is not physical-scale validation.
- Existing catalog descriptions are identified as such, not fresh visual inspection. Title tokens, synonyms, inferred subcategories, Tamil terms and scene suggestions are search aids, not provenance or functional claims. Material base-color factors are not rendered colors. 495 legacy Indian-focused records retain their provisional classification.
- All ten independent pinned remote sample retrievals passed byte length, package and original SHA-256 checks. This does not reverify every original on the network in V42; prior verified acquisition records remain authoritative.
- Full technical validation, animation behavior, visual review, scale, production selection and connected Muse runtime are pending. No asset is selectable for automatic production.
- 100% record coverage does not mean all fields known or all models technically verified.

## Usage
See MUSE_INTEGRATION_GUIDE.md and `python muse_metadata.py --help`. Existing `../Master_Control/muse.py` is retained. No credential is embedded. Do not use a Primary account. Metadata operations should use acquisition locks and expected-parent non-force commits.
