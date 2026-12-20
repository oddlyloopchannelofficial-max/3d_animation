from pathlib import Path
import json
D=Path(__file__).resolve().parent
def read(n):return json.loads((D/(n+'.json')).read_text())
R=read('REPOSITORY_REGISTRY')
def save(n,o):(D/(n+'.json')).write_text(json.dumps(o,indent=2)+'\n')
a=read('MASTER_ASSET_INDEX');n=len(a);q=read('QUALITY_TRACKER');b=read('RESUME_CHECKPOINT')
g=len({x['geometry'] for x in q.values() if 'geometry' in x});pairs=n*(n-1)//2
assert len({x['primary_sha256'] for x in a})==n and read('visual_pairs')['comparisons']==pairs
save('DUPLICATE_REGISTRY',dict(distinct_primary_hashes=n,distinct_normalized_vertex_sets=g,preview_pairs_screened=pairs,judgment='Single-view and orientation-sensitive checks cannot exclude visually equivalent content.'))
h=read('HISTORICAL_REFERENCE_REGISTRY');h['artistic_approximations']=[a['id'] for a in read('MASTER_ASSET_INDEX') if a['repo'].endswith('historical-humans')];save('HISTORICAL_REFERENCE_REGISTRY',h)
s='''# Muse V24 · Batch 005

**382 candidates out of 12,500 (3.06%).** 12,118 remain. No surplus. 191 Indian-focused and 191 international. Scene use is provisional. Three Indian historical characters are artistic approximations. None is a documented period reconstruction.

Ten private repositories received the assets. Independent clones verified TOTALFILES files including 417 primary and dependency files. Two generated shields use CC0 photographs and documented diameters from The Met. Depth and rear fittings are estimates. There are 370 Mint and 10 Poly Haven records licensed CC0. Four upper-body motion studies, 87 repair sets and two procedural costume studies and a legacy rig motion test are excluded from acquisition counts. Additional spending was ₹0.

**No professional or live Muse approvals.** The acquisition percentage does not measure overall production readiness. The review film was decoded successfully and measured 2,700 frames at 1080 × 1920, 60 fps, 45 seconds. It is silent and uses three portrait animations with camera studies of seven other subjects.

| Repository and verified revision | Count | Target | Deficit | Source MB | Tracked MB | Projected source GB |
|---|---:|---:|---:|---:|---:|---:|
'''
for key,r in R.items():
 sha=r['remote_commit']
 s+=f"| [{key[8:]}]({r['url']}) · [{sha[:8]}]({r['url']}/commit/{sha}) | {r['count']} | {r['target']} | {r['deficit']} | {r['bytes']/1e6:.2f} | {r['tracked_bytes']/1e6:.2f} | {r['forecast']/1e9:.2f} |\n"
s+='''
Tracked files sum to TRACKED bytes including PAYLOAD bytes of primary bundles. These are logical file sizes. GitHub reported zero KiB for the new repositories at polling time, so actual compressed history and billable usage remain unconfirmed. See [receipts](Verified) and [full SHAs](REPOSITORY_REGISTRY.json).

At the current category means, source payloads alone project to FORECAST GB. Architecture and environments exceed 4 GB each at target. Reassess at 3 GB per repository. The 40 GB aggregate is a planning ceiling. [GitHub limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits) do not establish a storage entitlement. No paid LFS or compute was enabled.

## A–Z audit

| Gate | Evidence and outstanding work |
|---|---|
| A Acquisition | 380 acquisitions plus 2 generated studies. Original 750 excluded. |
| B Integrity | 417 source bundle files and all release files verified. |
| C Culture | No confirmed period reconstruction. No era assigned from dress alone. |
| D Duplicates | 382 distinct hashes, 375 distinct normalized vertex sets. 72,771 preview comparisons. Multi-view equivalence pending. |
| E Environments | 31 candidates. Scene-scale review pending. |
| F Organization | Ten private repositories verified. |
| G Geometry | 272 zero-area triangles removed in 87 separate copies. Blender reimport passed. Topology and silhouette QA pending. |
| H Anatomy | Portrait deformation tested. Full anatomy pending. |
| I Integration | 375 mesh records searched and loaded offline. No live Muse test. |
| J Joints | Four three-bone studies and one legacy 20-bone motion test. No full-body approval. |
| K Keyframes | Portrait checks cover 241 samples per study. Zero measured foot drift. Highest relative edge strain 7.14%. |
| L Licensing | CC0 evidence retained. Other rights and source accuracy require review. |
| M Materials | 12 offline Studio renders. Image loading checked. Physical fidelity pending. |
| N Naming | Unique stable IDs preserved. |
| O Optimization | 111 compact copies tested. See [development review](DEVELOPMENT_008.md). LOD pending. |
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
for old,new in [('Batch 005','Batch %03d'%b['completed_batch']),('382',str(n)),('3.06%',f'{n/125:.2f}%'),('12,118',f'{12500-n:,}'),('191 ',str(n//2)+' '),('417 ',str(sum(len(x['files']) for x in a))+' '),('370 Mint',str(n-12)+' Mint'),('87 ',str(b['review_copies'])+' '),('375 ',str(g)+' '),('72,771',f'{pairs:,}'),('272 zero',str(b['removed_degenerate_triangles'])+' zero'),('380 acquisitions',str(n-2)+' acquisitions'),('GitHub reported zero KiB for the new repositories at polling time, so actual compressed history and billable usage remain unconfirmed.','GitHub size reporting may lag. Compressed history and billable usage are separate from logical file sizes.')]:
 s='\n'.join(line if line.startswith('| [') else line.replace(old,new) for line in s.split('\n'))
(D/'PROGRESS.md').write_text(s.replace('TOTALFILES',str(sum(r['files_verified'] for r in R.values()))).replace('TRACKED',format(sum(r['tracked_bytes'] for r in R.values()),',')).replace('PAYLOAD',format(sum(r['bytes'] for r in R.values()),',')).replace('FORECAST',format(sum(r['forecast'] for r in R.values())/1e9,'.2f')))
