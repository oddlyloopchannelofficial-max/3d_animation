from pathlib import Path
import sys,subprocess,hashlib,json,shutil,tempfile
import glb_loader_v3 as loader,asset_manager
D=Path(__file__).resolve().parent
root=Path(sys.argv[1]);repo='muse-3d-objects';d=root/repo
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def file(p):return dict(path=str(p.relative_to(d)),sha256=sha(p),bytes=p.stat().st_size)
def git(*args):return subprocess.check_output(['git','-C',str(d),*args],text=True).strip()
receipt=read(D/'Objects004.json');url=receipt['url']+'.git'
assert git('remote','get-url','origin')==url and git('ls-remote','origin','refs/heads/main').split()[0]==receipt['remote_commit']==git('rev-parse','HEAD')
assert subprocess.check_output(['gh','api','repos/oddlyloopchannelofficial-max/'+repo,'--jq','.private and .permissions.push'],text=True).strip()=='true'
group=read(d/'asset_index.json');new=read(root/'005.json')
Q=read(D/'QUALITY_TRACKER.json');qnew={x['id']:x for x in map(json.loads,(D/'005.jsonl').read_text().splitlines())}
old=read(D/'MASTER_ASSET_INDEX.json')
for a in new:
 k=a['id'];q=qnew[k];tag=k.split('-')[-1]
 assert q['geometry'] not in {x.get('geometry') for x in Q.values()} and q['small_faces']==0 and q['uv']
 assert read(D/'Met.json')[tag]['isPublicDomain']
 assert a['primary_sha256'] not in {x['primary_sha256'] for x in old} and sha(d/a['path'])==a['primary_sha256']
 assert asset_manager.search(new,asset_id=k)==[a]
 m=loader.load_glb_v3(str(d/a['path']));items=m.static_items();assert len(items)>=3
 pre=d/a['preview_local'];shutil.copyfile(D/'Previews'/pre.name,pre)
 a.update(preview_file=file(pre),textures=len(q['images']),materials=q['materials'],studio_test=dict(id=k,items=len(items),materials=len(m.materials),rendered=False),reproducible=True,generated=True)
 group.append(a);Q[k]=q
assert len(group)==59
for f in ['shields.py','Met.json','005.jsonl','museum_sources.py']:shutil.copyfile(D/f,d/f)
save(d/'asset_index.json',group);save(d/'manifest.json',{a['id']:a['files'] for a in group})
save(d/'validation.json',{a['id']:Q[a['id']] for a in group})
save(d/'licenses.json',{a['id']:{k:a[k] for k in ['license','creator','source','evidence','redistribution','attribution_required']} for a in group})
save(d/'resume_checkpoint.json',dict(batch=5,count=len(group),approved=0,next='Batch 006'))
(d/'README.md').write_text('# Objects and tools\n\n57 CC0 source candidates and two reproducible shield studies. The Met Open Access photographs are CC0. Geometry is original project work. Diameter follows museum evidence. Depth, materials and hidden details are approximations. No scan or production approval. See Met.json, licenses.json and validation.json. Powered by Poly Haven where applicable.\n')
git('add','--','.')
inv=[file(d/p) for p in git('ls-files').splitlines() if p!='checksums.json'];save(d/'checksums.json',inv)
git('add','checksums.json');git('commit','-qm','Add two dimensioned museum shield studies with licensed image sources and validation')
head=git('rev-parse','HEAD');git('push','origin','main')
assert git('ls-remote','origin','refs/heads/main').split()[0]==head
with tempfile.TemporaryDirectory() as tmp:
 subprocess.run(['git','clone','-q','--depth','1',url,tmp],check=True)
 t=Path(tmp);assert subprocess.check_output(['git','-C',tmp,'rev-parse','HEAD'],text=True).strip()==head
 assert read(t/'checksums.json')==inv
 for f in inv:assert sha(t/f['path'])==f['sha256']
 assert read(t/'asset_index.json')==group and len(read(t/'licenses.json'))==59
receipt.update(previous_commit=receipt['remote_commit'],remote_commit=head,count=len(group),files_verified=len(inv)+1,tracked_bytes=sum(f['bytes'] for f in inv)+(d/'checksums.json').stat().st_size,sha256_manifest=sha(d/'checksums.json'),payload_bytes=sum(a['bytes'] for a in group),license_records=len(group))
save(D/'Verified'/(repo+'.json'),receipt);save(D/'QUALITY_TRACKER.json',Q);save(D/'MASTER_ASSET_INDEX.json',old+new);print(receipt)
