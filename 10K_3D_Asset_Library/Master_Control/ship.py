"""Promote one verified intake batch. Fast-forward only, verify fresh remote trees, and save receipts for restart."""
from pathlib import Path
import hashlib,subprocess,json,shutil,os,sys,tempfile,concurrent.futures,time
D=Path(__file__).resolve().parent;W=Path(sys.argv[1]).resolve();code=sys.argv[2]
def read(p):return json.loads(p.read_text())
def save(p,x):
 t=p.with_suffix('.pending');t.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n');t.replace(p)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metadata(d,p):return dict(path=str(p.relative_to(d)),bytes=p.stat().st_size,sha256=sha(p))
def install(src,t):
 t.parent.mkdir(exist_ok=True,parents=True)
 if not t.exists():
  try:os.link(src,t)
  except OSError:shutil.copyfile(src,t)
 assert sha(t)==sha(src)
A=read(W/'intake'/(code+'-qualified.json'));R=read(D/'REPOSITORY_REGISTRY.json')
Q={x['id']:x for x in map(json.loads,(D/(code+'.jsonl')).read_text().splitlines())}
edits={x['id']:x for x in read(D/(code+'-edits.json'))}
log=D/('Batch'+code);log.mkdir(exist_ok=True)
assert int(code)==read(D/'RESUME_CHECKPOINT.json')['unfinished_batch']
assert all((D/'Previews'/(a['id']+'.jpg')).stat().st_size>0 for a in A)
def ship(repo):
 d=W/'categories'/repo;v=R[repo];base=v['remote_commit']
 added=[a for a in A if a['repo']==repo]
 def git(*args):return subprocess.check_output(['git','-C',str(d),*args],text=True).strip()
 url='https://github.com/oddlyloopchannelofficial-max/'+repo+'.git'
 assert git('remote','get-url','origin')==url
 assert subprocess.check_output(['gh','api','repos/oddlyloopchannelofficial-max/'+repo,'--jq','.private and .permissions.push'],text=True).strip()=='true'
 head=git('rev-parse','HEAD');remote=git('ls-remote','origin','refs/heads/main').split()[0]
 assert remote in (base,head) and (head==base or (git('rev-parse','HEAD^')==base and git('log','-1','--format=%s').startswith('V24 batch '+code)))
 receipt=log/(repo+'.json')
 if receipt.exists() and read(receipt)['remote_commit']==head==remote:return
 if head==base:
  old=json.loads(git('show','HEAD:asset_index.json'));group=old+added
  assert len({a['id'] for a in group})==len(group)
  allowed={'asset_index.json','licenses.json','validation.json','manifest.json','checksums.json','resume_checkpoint.json','README.md'}
  for a in added:
   k=a['id'];p=d/a['path'];install(W/'intake'/repo/a['path'],p)
   assert sha(p)==a['primary_sha256'];allowed.add(a['path'])
   dst=d/a['preview_local'];install(D/'Previews'/dst.name,dst);a['preview_file']=metadata(d,dst);allowed.add(a['preview_local'])
   if k in edits:
    a['review_files']=[]
    for f in edits[k]['files']:
     t=d/'Review'/f['path'];install(W/'review'/repo/f['path'],t);assert sha(t)==f['sha256']
     a['review_files'].append(metadata(d,t));allowed.add(str(t.relative_to(d)))
  checks=json.loads(git('show','HEAD:validation.json'));checks.update({a['id']:Q[a['id']] for a in added})
  save(d/'asset_index.json',group);save(d/'manifest.json',{a['id']:a['files'] for a in group});save(d/'validation.json',checks)
  save(d/'licenses.json',{a['id']:{k:a[k] for k in ['license','creator','source','evidence','redistribution','attribution_required']} for a in group})
  save(d/'resume_checkpoint.json',dict(batch=int(code),count=len(group),approved=0,next='Review source fidelity, topology and production requirements.'))
  (d/'README.md').write_text('# '+repo+'\n\n'+str(len(group))+' candidates for review. See asset_index.json, licenses.json, checksums.json and validation.json. CC0 source assets include AI approximations. Original project studies are separately identified. No production approvals. Powered by Poly Haven where applicable.\n')
  assert set(git('diff','--cached','--name-only').splitlines())<=allowed
  git('add','--',*sorted(allowed));inv=[metadata(d,d/p) for p in git('ls-files').splitlines() if p!='checksums.json']
  assert sum(f['bytes'] for f in inv)<3000000000 and max(f['bytes'] for f in inv)<95000000
  save(d/'checksums.json',inv);git('add','checksums.json');git('commit','-qm',f'V24 batch {code} | Add {len(added)} assets with source, previews and Blender results')
  head=git('rev-parse','HEAD')
 if remote==base:git('push','origin','main')
 assert git('ls-remote','origin','refs/heads/main').split()[0]==head
 print('pushed',repo,head,flush=True)
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);subprocess.run(['git','clone','--quiet','--depth','1','--bare',url,tmp],check=True)
  def raw(*args):return subprocess.check_output(['git','-C',tmp,*args])
  assert raw('rev-parse','HEAD').decode().strip()==head
  inv=json.loads(raw('show','HEAD:checksums.json'));assert inv==read(d/'checksums.json')
  for f in inv:
   b=raw('show','HEAD:'+f['path']);assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256']
  group=json.loads(raw('show','HEAD:asset_index.json'));lic=json.loads(raw('show','HEAD:licenses.json'))
  assert all(lic[a['id']]['evidence']==a['evidence'] and lic[a['id']]['license']==a['license'] for a in group)
  data=dict(repo=repo,remote_commit=head,previous_commit=base,url=url[:-4],count=len(group),files_verified=len(inv)+1,tracked_bytes=sum(f['bytes'] for f in inv)+(d/'checksums.json').stat().st_size,sha256_manifest=sha(d/'checksums.json'),payload_bytes=sum(a['bytes'] for a in group),review_count=sum('review_files' in a for a in group),fresh_clone=True,license_records=len(lic))
  save(receipt,data);print('verified',repo,len(group),flush=True)
repos=sorted({a['repo'] for a in A})
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(ship,repos))
for repo in repos:save(D/'Verified'/(repo+'.json'),read(log/(repo+'.json')))
quality=read(D/'QUALITY_TRACKER.json');quality.update(Q);save(D/'QUALITY_TRACKER.json',quality)
old=read(D/'MASTER_ASSET_INDEX.json');save(D/'MASTER_ASSET_INDEX.json',[a for a in old if a['batch']!=int(code)]+A)
prev=read(D/'edits.json');save(D/'edits.json',[x for x in prev if x['id'] not in edits]+list(edits.values()))
