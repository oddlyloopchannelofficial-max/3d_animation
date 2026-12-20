from pathlib import Path
import json
D=Path(__file__).resolve().parent
def read(n):return json.loads((D/(n+'.json')).read_text())
R=read('REPOSITORY_REGISTRY')
def save(n,o):(D/(n+'.json')).write_text(json.dumps(o,indent=2)+'\n')
save('DUPLICATE_REGISTRY',dict(distinct_primary_hashes=380,distinct_normalized_vertex_sets=373,preview_pairs_screened=72010,judgment='12 nearest pairs inspected. No clear match. Single-view and orientation-sensitive checks cannot exclude visually equivalent content.'))
h=read('HISTORICAL_REFERENCE_REGISTRY');h['artistic_approximations']=[a['id'] for a in read('MASTER_ASSET_INDEX') if a['repo'].endswith('historical-humans')];save('HISTORICAL_REFERENCE_REGISTRY',h)
s='''# Muse V24 · Batch 004

**380 acquired candidates out of 12,500 (3.04%).** 12,120 remain. No surplus. 190 Indian-focused and 190 international. Scene use is provisional. Three Indian historical characters are artistic approximations. None is a documented period reconstruction.

Ten private repositories received the assets. Independent clones verified 975 files including 415 primary and dependency files. There are 370 Mint and 10 Poly Haven records licensed CC0. Four upper-body motion studies, 87 repair sets and a procedural wrap study are excluded from acquisition counts. Additional spending was ₹0.

**No professional or live Muse approvals.** The acquisition percentage does not measure overall production readiness. The review film was decoded successfully and measured 2,700 frames at 1080 × 1920, 60 fps, 45 seconds. It is silent and uses three portrait animations with camera studies of seven other subjects.

| Repository and verified revision | Count | Target | Deficit | Source MB | Tracked MB | Projected source GB |
|---|---:|---:|---:|---:|---:|---:|
'''
for key,r in R.items():
 sha=r['remote_commit']
 s+=f"| [{key[8:]}]({r['url']}) · [{sha[:8]}]({r['url']}/commit/{sha}) | {r['count']} | {r['target']} | {r['deficit']} | {r['bytes']/1e6:.2f} | {r['tracked_bytes']/1e6:.2f} | {r['forecast']/1e9:.2f} |\n"
s+='''
Tracked files sum to 1,080,558,238 bytes including 818,304,965 bytes of primary bundles. These are logical file sizes. GitHub reported zero KiB for the new repositories at polling time, so actual compressed history and billable usage remain unconfirmed. See [receipts](Verified) and [full SHAs](REPOSITORY_REGISTRY.json).

At the current category means, source payloads alone project to 27.38 GB. Architecture and environments exceed 4 GB each at target. Reassess at 3 GB per repository. The 40 GB aggregate is a planning ceiling. [GitHub limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits) do not establish a storage entitlement. No paid LFS or compute was enabled.

## A–Z audit

| Gate | Evidence and outstanding work |
|---|---|
| A Acquisition | 380 candidates. Original 750 excluded. |
| B Integrity | 415 source bundle files and all release files verified. |
| C Culture | No confirmed period reconstruction. No era assigned from dress alone. |
| D Duplicates | 380 distinct hashes, 373 distinct normalized vertex sets. 72,010 preview comparisons. Multi-view equivalence pending. |
| E Environments | 31 candidates. Scene-scale review pending. |
| F Organization | Ten private repositories verified. |
| G Geometry | 272 zero-area triangles removed in 87 separate copies. Blender reimport passed. Topology and silhouette QA pending. |
| H Anatomy | Portrait deformation tested. Full anatomy pending. |
| I Integration | 373 mesh records searched and loaded offline. No live Muse test. |
| J Joints | Four three-bone studies. No full-body approval. |
| K Keyframes | 241 frames per study. Zero measured foot drift. Highest relative edge strain 7.14%. |
| L Licensing | CC0 evidence retained. Other rights and source accuracy require review. |
| M Materials | 12 offline Studio renders. Image loading checked. Physical fidelity pending. |
| N Naming | Unique stable IDs preserved. |
| O Optimization | LOD and full storage optimization pending. |
| P Production | No approvals. |
| Q Quality evidence | Diagnostic previews, offline renders, motion checks and review reel. |
| R Remote | Fresh category clones, pinned commits and checksums. |
| S Scale | Bounding boxes checked. Physical measurements pending. |
| T Texture | Repaired three external glTF image path sets. Studio UV orientation corrected for diagnostic renders. |
| U Usability | Sampled private downloads and cache rechecks in all ten categories. |
| V Visual consistency | Additional scene lighting and multi-angle tests needed. |
| W Workflow | Recovery code and checkpoints saved. No unattended continuation active. |
| X Cross-repository | On-demand GitHub retrieval tested. Live scene assembly pending. |
| Y Yield | Review reel meets technical format. Final cinematic demonstrations incomplete. |
| Z Cost | ₹0 additional expenditure. |
'''
(D/'PROGRESS.md').write_text(s)
