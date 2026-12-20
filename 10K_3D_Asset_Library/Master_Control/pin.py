"""Build the central manifest from confirmed category checkouts."""
import json,subprocess,sys,collections,statistics,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
root=Path(sys.argv[1])
def load(p):return json.loads(p.read_text())
def save(name,obj):(D/(name+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
R=load(D/'REPOSITORY_REGISTRY.json')
A=[]
for repo,r in R.items():
 d=root/repo;v=load(D/'Verified'/(repo+'.json'))
 def git(*args):return subprocess.check_output(['git','-C',str(d),*args],text=True).strip()
 assert git('rev-parse','HEAD')==v['remote_commit']==git('ls-remote','origin','refs/heads/main').split()[0]
 assert not git('status','--porcelain')
 if r['git_reported_kib']==0:r['git_reported_kib']=None
 group=load(d/'asset_index.json')
 paths={line.split('\t')[1]:line.split()[2] for line in git('ls-tree','-r','HEAD').splitlines()}
 for a in group:
  a['remote_commit']=v['remote_commit'];a['repository_url']=v['url']
  a['remote_verified']=True
  for f in a['files']+a.get('review_files',[])+[a['preview_file']]+([a['study_file']] if 'study_file' in a else []):
   f['git_blob']=paths[f['path']]
  a['preview_url']=v['url']+'/blob/'+v['remote_commit']+'/'+a['preview_local']
  A.append(a)
 sizes=[a['bytes'] for a in group]
 r.update(v);r.update(local_commit=v['remote_commit'],bytes=sum(sizes),deficit=r['target']-len(group),average=round(statistics.mean(sizes)),median=statistics.median(sizes),largest=max(sizes),forecast=round(statistics.mean(sizes)*r['target']),remaining_to_warning=3000000000-v['tracked_bytes'],git_reported_kib=int(subprocess.check_output(['gh','api','repos/oddlyloopchannelofficial-max/'+repo,'--jq','.size'])),planning_ceiling_bytes=4000000000)
assert len(A)==len({a['id'] for a in A})==len(load(D/"MASTER_ASSET_INDEX.json"))
order={a['id']:n for n,a in enumerate(load(D/'MASTER_ASSET_INDEX.json'))}
A.sort(key=lambda a:order[a['id']])
save('MASTER_ASSET_INDEX',A);save('REPOSITORY_REGISTRY',R)
save('MASTER_MANIFEST',{a['id']:dict(repo=a['repo'],commit=a['remote_commit'],files=a['files'],review=a.get('review_files',[]),portrait=a.get('study_file'),preview=a['preview_file']) for a in A})
save('SOURCE_REGISTRY',{a['id']:{k:a.get(k) for k in ['creator','source','download','evidence']} for a in A})
save('LICENSE_REGISTRY',dict(records={a['id']:[a['license'],a['evidence']] for a in A},attribution_required=False,commercial_use=True,modification=True,redistribution=True,scope='CC0 source assets and two original studies using CC0 imagery. Other rights and cultural accuracy require review. Powered by Poly Haven.'))
save('STORAGE_TRACKER',dict(categories=R,payload=sum(x['bytes'] for x in A),tracked_bytes=sum(r['tracked_bytes'] for r in R.values()),forecast=sum(x['forecast'] for x in R.values()),warning=3000000000,planning_limit=4000000000,combined_ceiling=40000000000))
save('MUSE_COMPATIBILITY',dict(live_runtime='No connected live session',studio_revision='2497d9c6576c9e38886c062264936d3c5d14d70c',offline_search_load=sum('items' in a['studio_test'] for a in A),offline_renders=sum(a['studio_test'].get('rendered',False) for a in A),approved=0,selectable=False))
save('MATERIAL_REGISTRY',{k:dict(material_slots=q.get('materials'),images=q['images'],approved=False) for k,q in load(D/'QUALITY_TRACKER.json').items()})
state=load(D/'RESUME_CHECKPOINT.json')
batch=max(a['batch'] for a in A)
counts=collections.Counter(a['region'] for a in A)
assert counts['Indian']==counts['International']
edits=load(D/'edits.json')
state.update(phase=f'{batch:03d} remote verification complete',completed_batch=batch,unfinished_batch=batch+1,last_local=A[-1]['id'],next='Check the ten remote heads. Select independently documented Indian period references and complementary assets for next batch.',acquired=len(A)-2,generated_studies=state["generated_studies"],generated_counted=2,catalog_count=len(A),review_copies=len(edits),removed_degenerate_triangles=sum(x["removed"] for x in edits),local_staged=len(A),basic_checks=len(A),category_remotes_verified=10,category_assets_verified=len(A),Indian_focus=counts["Indian"],International_focus=counts["International"],targets_and_storage=R,total_bytes=sum(a['bytes'] for a in A),permissions='GitHub push verified for ten private repositories',blockers=['Live Muse AI session unavailable','Historical accuracy and professional approval pending'],commits={k:r['remote_commit'] for k,r in R.items()},recovery='Read NEXT_ACTION.md and recheck remote SHAs.')
state['legacy_master_payload_commit']=state.pop('verified_payload_commit',state.get('legacy_master_payload_commit'))
for k in ['EXECUTION_STATE','RESUME_CHECKPOINT']:save(k,state)
print(len(A),sum(r['files_verified'] for r in R.values()),sum(r['tracked_bytes'] for r in R.values()))
