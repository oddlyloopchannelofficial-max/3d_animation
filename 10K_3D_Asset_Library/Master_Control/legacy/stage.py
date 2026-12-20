import os,sys,subprocess,json,hashlib,statistics,collections,shutil
from pathlib import Path
D=Path(__file__).resolve().parent
lib,cats,catalog=map(Path,sys.argv[1:])
repos=(D/'repos').read_text().split()
targets=[1500,1500,1200,1000,800,1500,1500,1200,1500,800]
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
mint={i['url']:i for i in read(catalog)}
fix={i['asset_id']:i for i in read(D/'repairs.json')}
checks={x['id']:x for n in ['recovery','repairs','003'] for x in map(json.loads,(D/(n+'.jsonl')).read_text().splitlines())}
assets=[]
for old in read(lib/'asset_index.json'):
 x=fix.get(old['asset_id'],old)
 name=x['asset_name'];k=int(x['category'][:2])
 n=[0,2,3,4,5,6,6,6,7,7,8,9,9,9,10][k]
 if name in ['Indian Maharaja King','Indian Maharani Queen','Indian Warrior with Sword']:n=1
 if name in ['American Lobster','Bluefin Tuna','Atlantic Cod','Beluga Whale']:n=5
 if name in ['AC Generator Model','Belt Sander','Bench Grinder']:n=8
 if name=='Anatomical Human Heart':n=9
 if x['file_format']=='HDRI':n=7
 a=dict(id=x['asset_id'],name=name,region=x['classification'],repo=repos[n-1],path=x['primary_repository_path'],files=x['files'],source=x['original_source_url'],license=x['license'],creator=x['original_creator'],evidence=x['license_evidence'],context='Scene focus only. Geography, period and accuracy unverified.',batch=x['batch'],bytes=sum(f['bytes'] for f in x['files']),master_commit='3e7f3beff1473aa2f5ce17ec7a8963d2f29efad8',preview=x['preview_path'])
 assets.append(a)
for a in read(cats/'003.json'):
 a.update(files=[{k:a[k] for k in ('path','bytes','sha256')}],master_commit=None,batch=3,preview='Master_Control/Previews/'+a['id']+'.jpg')
 assets.append(a)
seen=set()
for a in assets:
 if a['source'] in mint:
  m=mint[a['source']];assert m['glbBytes']==a['bytes']
  a.update(download=m['glbUrl'],description=m['description'])
 else:assert a['source'].startswith('https://polyhaven.com/a/')
 assert a['license']=='CC0-1.0' and 'error' not in checks[a['id']]
 a['status']='REVIEW_REQUIRED'
 a['primary_sha256']=next(f['sha256'] for f in a['files'] if f['path']==a['path'])
 assert a['primary_sha256'] not in seen;seen.add(a['primary_sha256'])
 for f in a['files']:
  p=cats/a['repo']/f['path']
  if a['batch']!=3 and not p.exists():
   p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(lib/f['path'],p)
  assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
registry={}
for repo,target in zip(repos,targets):
 folder=cats/repo;subset=[a for a in assets if a['repo']==repo]
 sizes=[a['bytes'] for a in subset];total=sum(sizes)
 def git(*args):return subprocess.check_output(['git','-C',str(folder),*args]).decode().strip()
 save(folder/'asset_index.json',subset)
 save(folder/'manifest.json',{a['id']:a['files'] for a in subset})
 save(folder/'validation.json',{a['id']:checks[a['id']] for a in subset})
 save(folder/'resume_checkpoint.json',dict(count=len(subset),target=target,approved=0,next='Verify remote storage and perform visual review'))
 (folder/'README.md').write_text(f'# {repo}\n\n{len(subset)} CC0 candidates, {total:,} payload bytes. See asset_index.json for individual creators, source links, evidence and SHA-256. Powered by Poly Haven for applicable assets. No attribution required under CC0. No production approvals.\n')
 git('add','--','.')
 if git('status','--porcelain'):git('commit','-qm','Stage CC0 assets and verified dependencies for V24 review')
 registry[repo]=dict(target=target,count=len(subset),deficit=target-len(subset),bytes=total,median=statistics.median(sizes),average=round(statistics.mean(sizes)),largest=max(sizes),forecast=round(statistics.mean(sizes)*target),remaining_to_warning=3000000000-total,local_commit=git('rev-parse','HEAD'),remote_commit=None)
 print(repo,len(subset),total)
save(D/'MASTER_ASSET_INDEX.json',assets)
save(D/'REPOSITORY_REGISTRY.json',registry)
save(D/'QUALITY_TRACKER.json',checks)
