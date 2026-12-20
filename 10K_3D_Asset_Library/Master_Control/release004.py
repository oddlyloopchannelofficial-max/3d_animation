"""Publish validated V24 batch 004 from the preserved workspace, verifying all tracked payloads by fresh clone."""
from pathlib import Path
import json,hashlib,subprocess,sys,shutil,tempfile,concurrent.futures
D=Path(__file__).resolve().parent
W=Path(sys.argv[1]).resolve()
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def filedata(p,d):return dict(path=str(p.relative_to(d)),bytes=p.stat().st_size,sha256=sha(p))
Q=read(D/'QUALITY_TRACKER.json');A=read(D/'MASTER_ASSET_INDEX.json')
edits={x['id']:x for x in read(D/'edits.json')}
tests={x['id']:x for x in map(json.loads,(D/'studio_results.jsonl').read_text().splitlines())}
assert len(tests)==373 and len(edits)==87
start={x[0]:x[1] for x in map(str.split,(D/'REMOTE_003.txt').read_text().splitlines())}
def release(repo):
 d=W/'categories'/repo
 def git(*args):return subprocess.check_output(['git','-C',str(d),*args],text=True).strip()
 url='https://github.com/oddlyloopchannelofficial-max/'+repo+'.git'
 assert git('remote','get-url','origin')==url
 assert subprocess.check_output(['gh','api','repos/oddlyloopchannelofficial-max/'+repo,'--jq','.private and .permissions.push'],text=True).strip()=='true'
 group=[a for a in A if a['repo']==repo]
 for a in group:
  k=a['id'];a.pop('remote_commit',None)
  assert a['license']=='CC0-1.0' and a['source'].startswith(('https://mint.gg/','https://polyhaven.com/'))
  assert all(sha(d/f['path'])==f['sha256'] for f in a['files'])
  a['studio_test']=tests.get(k,{'status':'image asset outside GLB loader'})
  a['preview_file']=filedata(d/a['preview_local'],d)
  if k in edits:
   a['review_files']=[]
   for f in edits[k]['files']:
    src=W/'review'/repo/f['path'];assert sha(src)==f['sha256']
    dst=d/'Review'/f['path'];dst.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(src,dst)
    a['review_files'].append(filedata(dst,d))
  if a['animations']['study']:
   dst=d/a['animations']['study'];dst.parent.mkdir(exist_ok=True)
   shutil.copyfile(W/'Portraits-V24'/dst.name,dst)
   a['study_file']=filedata(dst,d)
   for name in ['portrait.py','check_motion.py','motion.json','film.py']:shutil.copyfile(D/name,dst.parent/name)
 if repo.endswith('-clothing'):
  dst=d/'Studies';dst.mkdir(exist_ok=True)
  for p in [D/'veshti.py',D/'wrap.jsonl',W/'studies/veshti1.glb']:shutil.copyfile(p,dst/p.name)
 save(d/'asset_index.json',group)
 save(d/'manifest.json',{a['id']:a['files'] for a in group})
 save(d/'validation.json',{a['id']:Q[a['id']] for a in group})
 save(d/'licenses.json',{a['id']:{k:a[k] for k in ['license','creator','source','evidence','redistribution','attribution_required']} for a in group})
 save(d/'resume_checkpoint.json',dict(batch=4,count=len(group),approved=0,next='Production review and batch 005'))
 (d/'README.md').write_text('# '+repo+'\n\n'+str(len(group))+' CC0 candidates. See asset_index.json and licenses.json for source, creator, attribution and checksums. Powered by Poly Haven for applicable records. Mint models are AI approximations. Review files, portrait rigs and studies are derivatives or experimental work excluded from the count. No production or live Muse approvals.\n')
 git('add','--','.')
 paths=git('ls-files').splitlines()
 inventory=[filedata(d/p,d) for p in paths if p!='checksums.json']
 assert sum(x['bytes'] for x in inventory)<3000000000 and max(x['bytes'] for x in inventory)<95000000
 save(d/'checksums.json',inventory);git('add','checksums.json')
 current=git('ls-remote','origin','refs/heads/main').split()[0]
 if git('status','--porcelain'):
  assert current==start[repo]==git('rev-parse','HEAD')
  git('commit','-qm','Publish batch 004, source evidence, previews and verified review copies')
 head=git('rev-parse','HEAD')
 if current!=head:
  assert current==start[repo] and git('rev-parse','HEAD^')==current
  git('push','-u','origin','main')
 assert head==git('ls-remote','origin','refs/heads/main').split()[0]
 print('PUSH',repo,head,flush=True)
 with tempfile.TemporaryDirectory() as tmp:
  subprocess.run(['git','clone','--quiet','--depth','1','--branch','main',url,tmp],check=True)
  t=Path(tmp);assert subprocess.check_output(['git','-C',tmp,'rev-parse','HEAD'],text=True).strip()==head
  assert read(t/'checksums.json')==inventory
  for f in inventory:assert sha(t/f['path'])==f['sha256']
  assert read(t/'asset_index.json')==group
  licences=read(t/'licenses.json')
  assert all(licences[a['id']]['license']=='CC0-1.0' and licences[a['id']]['evidence']==a['evidence'] for a in group)
  result=dict(repo=repo,remote_commit=head,previous_commit=start[repo],url=url[:-4],count=len(group),files_verified=len(inventory)+1,tracked_bytes=sum(f['bytes'] for f in inventory)+(t/'checksums.json').stat().st_size,sha256_manifest=sha(t/'checksums.json'),payload_bytes=sum(a['bytes'] for a in group),review_count=sum('review_files' in a for a in group),fresh_clone=True,license_records=len(licences))
  (D/'Verified').mkdir(exist_ok=True);save(D/'Verified'/(repo+'.json'),result)
  print('VERIFIED',repo,len(group),flush=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:
 jobs=[pool.submit(release,r) for r in start]
 for f in jobs:f.result()
