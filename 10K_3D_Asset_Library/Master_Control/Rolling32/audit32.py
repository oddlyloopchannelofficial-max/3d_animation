import hashlib,json,subprocess,glob
from pathlib import Path as P
D=P('central/10K_3D_Asset_Library')
M=D/'Master_Control'
def read(p):return json.loads(p.read_text())
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def git(*a):return subprocess.check_output(['git','-C','central',*a],text=True).strip()
s=read(D/'resume_checkpoint.json');a=read(D/'asset_index.json');m=read(D/'manifest.json');catalog=read(M/'MASTER_ASSET_INDEX.json')
assert s['completed_batch']==17
assert len(a)==len(set(x['sha256'] for x in a))==len(set(m['asset_ids']))==s['actual_downloaded']
assert set(m['asset_ids'])=={x['asset_id'] for x in a}
for k,p in [('asset_index',D/'asset_index.json'),('master_catalog',M/'MASTER_ASSET_INDEX.json')]:assert hashlib.sha256(p.read_bytes()).hexdigest()==m[k+'_sha256']
mfest=read(M/'MASTER_MANIFEST.json');sources=read(M/'SOURCE_REGISTRY.json');l=read(M/'LICENSE_REGISTRY.json')
for x in catalog:
 i=x['id']
 if i not in sources and i in m["asset_ids"]:sources[i]={k:x.get(k) for k in ["creator","source","download","evidence","license","attribution_notice"]}
 if i not in mfest and i in m['asset_ids']:
  mfest[i]=dict(repo=x['repo'],commit=x['remote_commit'],files=x['files'],review=x.get('review_files',[]),portrait=x.get('study_file'),preview=x['preview_file'])
  sources[i]={k:x.get(k) for k in ['creator','source','download','evidence']}
  l['records'][i]=[x['license'],x['evidence']]
for k,d in [('MASTER_MANIFEST',mfest),('SOURCE_REGISTRY',sources),('LICENSE_REGISTRY',l['records'])]:
 assert set(m['asset_ids'])<=set(d),k
 save(M/(k+'.json'),d if k!='LICENSE_REGISTRY' else l)
pins={};held={}
for b in [14,15,16,17]:
 f='Master_Control/V27_%03d.json'%b
 pins[f]=git('log','-1','--format=%H','--',D.name+'/'+f)
 r=read(D/f);held.update(r['excluded'])
 assert len(r['receipts'][0]['entries'])==sum(x['batch']==b for x in a)
assert pins[f]==git('rev-parse','HEAD')
s.update(latest_verified_commit_sha=pins[f],verified_batches=pins,rejected_candidates=[i for i,v in held.items() if 'status' not in v],review_pending=[i for i,v in held.items() if 'status' in v],storage_limits=dict(source='https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits',push_limit_GB=2,file_limit_MB=100,recommended_repo_GB=10,objects_tracked_bytes=read(M/'STORAGE_TRACKER.json')['categories']['muse-3d-objects']['tracked_bytes']),next='Batch 018. Prioritize Indian provenance. Respect checksum exclusions and pending visual reviews in V27 receipts. See STORAGE_TRACKER for current heads.')
for p in [M/'RESUME_CHECKPOINT.json',D/'resume_checkpoint.json']:save(p,s)
print(s['actual_downloaded'],s['Indian'],s['International'],pins,held.keys())
