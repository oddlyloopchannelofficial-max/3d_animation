import json,hashlib,glob,sys,subprocess
from pathlib import Path as P
B=int(sys.argv[1]);D=P('central/10K_3D_Asset_Library');M=D/'Master_Control'
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
s=read(D/'resume_checkpoint.json');a=read(D/'asset_index.json');q=read(M/'QUALITY_TRACKER.json')
for x in a:
 i=x['asset_id']
 if B==18 and x['batch'] in [14,15,16,17]:
  f='raw/'+i.split('-')[-1]+'.'+x['primary_repository_path'].split('.')[-1]
  q[i]['geometry']=P(f+'.geom').read_text()
v=[q[x['asset_id']]['geometry'] for x in a if q[x['asset_id']].get('geometry')]
print(len(a),len(v),len(set(v)))
assert len(v)==len(set(v))==len(a)-7
r=read(M/'DUPLICATE_REGISTRY.json');r.update(distinct_primary_hashes=len(set(x['sha256'] for x in a)),distinct_normalized_vertex_sets=len(set(v)),non_mesh_files=7,preview_pairs_screened_scope='Legacy pair review only',normalized_method='World vertex positions minus minimum, divided by longest axis span, times 100000, rounded to little-endian int32, unique sorted rows, SHA256.')
write(M/'DUPLICATE_REGISTRY.json',r);write(M/'QUALITY_TRACKER.json',q)
sha=subprocess.check_output(['git','-C','central','rev-parse','HEAD'],text=True).strip()
s['latest_verified_commit_sha']=sha;s['verified_batches'][s['batch_receipt']]=sha
s['next']=f'Batch {B+1:03}. Compare central and category heads. Recover any unindexed package by pinned blob before new uploads. Respect V27 and V28 holds. Prioritize Indian documentation.'
s['storage_limits'].update({k+'_tracked_bytes':v['tracked_bytes'] for k,v in read(M/'STORAGE_TRACKER.json')['categories'].items() if 'tracked_bytes' in v})
for p in [D/'resume_checkpoint.json',M/'RESUME_CHECKPOINT.json']:write(p,s)
