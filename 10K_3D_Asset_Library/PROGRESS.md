# V25 · Batch 011

624 distinct download records out of 10,000 (6.24%). 9,376 remain. The 311 Indian-focused and 313 international labels describe proposed scenes. They leave 6,689 and 2,687 respectively, subject to context review. Two generated shield studies remain searchable but are excluded. The original 750 designs are outside this inventory.

The V24 central checkpoint a2e4346bba927b96b56e5d88337b019bbb1e8560 contained 586 downloads and two generated studies. Batch 009 was recovered from the environments repository at a19bb93e5395f2e3c5c7ce55ee1dbbdbfa263d6a. All 20 GLBs were retrieved and rechecked. Batches 010 and 011 added 8 crop and garden candidates and 10 international plants and fungi. Two further downloads were excluded for detached fruit and near-zero faces.

| Check | Result |
|---|---|
| Candidate acquisition and remote storage | 624/10,000 each (6.24%) |
| Source license | 614 Mint catalog matches and 10 Poly Haven records, CC0 |
| Basic checks | 624/624 including prior reports |
| Full validation, production approval, live Muse | 0 confirmed each |
| Integrity | 659 primary and dependency files. 643 manifest matches including two studies, plus 18 packed originals |
| Source payload excluding studies | 1,327,363,157 bytes |
| Spend | ₹0 |

All 38 recovered and new GLBs have distinct normalized geometry against the saved set. One-view review cannot exclude all visual duplicates. 119 acquired originals have small faces. Keep repairs separate. Physical scale, cultivar, regional accuracy and suitability for production remain open. Mint models are AI approximations. Powered by Poly Haven.

## Retrieval and storage

Use Master_Control/muse.py with the master index. Run from Master_Control with authenticated read access to the private repositories.

```sh
python3 muse.py "wheat"
blender -b --factory-startup --python-exit-code 1 -P muse.py -- --id V25-MINT-WHEAT-BUNDLE --cache /tmp/muse25 --load
python3 test_packages.py /path/to/category-checkouts /tmp/muse25-test
```

The root index lists logical paths and pinned file URLs. For packed files use files[].package.retrieval_url. The importer checks the archive and original hashes and bounds expansion. The pilot at 35538d913dd76bcfb796f284c32b4eacaec39c78 reproduced the original water lily exactly. New GLBs shrank from 41,203,472 to 34,853,879 bytes with gzip. The downloaded archives passed two local retrievals, a negative corruption test and Blender 4.3.2 reimport. Readback used authenticated GitHub access and local checkout mode. The live Muse service was unavailable.

The existing private category repositories support this incremental project workload. Use on-demand caching. Avoid bulk distribution or quota splitting. The former 1 GB stop was a recommendation. [GitHub limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits) recommend 10 GB on disk and enforce 2 GB per push and 100 MB per object. [Acceptable use](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies) still applies. No guaranteed free capacity or bandwidth was established. A 21,271,845,465 byte raw projection exceeds an unused [Free LFS allowance](https://docs.github.com/en/billing/concepts/product-billing/git-lfs) by 10,534,427,225 bytes and [R2 Standard](https://developers.cloudflare.com/r2/pricing/) by 11,271,845,465 bytes over a full month. LFS includes 10 GiB bandwidth and 10 GiB storage on Free. R2 offers 10 GB-month, 1 million Class A and 10 million Class B requests with free direct egress. Overage charges are possible. Neither service was activated. Actual account headroom and future sizes are unknown.

## Resume

Batch 012 should prioritize documented Indian subjects. Check resume_checkpoint.json and Master_Control/V25_VERIFICATION.json before writing. The central index supersedes the V24 category listings for packed assets. Older tools, catalog views and capacity reports reflect earlier releases. Compare current remote heads against the checkpoint. Never treat the water lily delivery test as another asset.

## Review after Batch 011

Verified the 48 published index, report, tool and preview blob identifiers at a618ffd83ef4757997d3d25d1c31e9198a2666e2. All ten private heads matched the registry. Blender loaded the wheat bundle through muse.py with a fresh cache. Five existing Batch 009 review copies reimported without the 14 near-zero faces found across their originals. Production review remains open.

Batch 012 is open. Two wildlife candidates passed basic Blender checks. The side view shows a tail-like projection on the slow loris. Check mongoose body and tail proportions against field references. Neither model is counted or stored in a category. See Master_Control/Review_012 in the library root. Four V25 exclusions overall include the lime and apple trees.
