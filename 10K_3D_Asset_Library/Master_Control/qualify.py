"""Check staged CC0 catalog, compare old hashes, remove zero-area faces in review copies and test the pinned Studio loader."""
from pathlib import Path
import json,hashlib,sys,subprocess,gc
from clean_faces import export
import asset_manager,glb_loader_v3
D=Path(__file__).resolve().parent;W=Path(sys.argv[1]).resolve();src=W/'intake';out=W/'review'
def read(p):return json.loads(p.read_text())
def save(p,a):p.write_text(json.dumps(a,indent=2,ensure_ascii=False)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=read(D/'MASTER_ASSET_INDEX.json');seen={a['primary_sha256'] for a in old};seen.update(sha(p) for p in (W/'master/3d designs').rglob('*.glb'))
geom={x['geometry'] for x in read(D/'QUALITY_TRACKER.json').values() if 'geometry' in x}
urls={a['source'] for a in old}
for code in sys.argv[2:]:
 A=read(src/(code+'.json'));edits=[]
 Q={x['id']:x for x in map(json.loads,(D/(code+'.jsonl')).read_text().splitlines())}
 assert len(A)==len(Q) and len(A)==2*sum(a['region']=='Indian' for a in A)
 for a in A:
  k=a['id'];q=Q[k];p=src/a['repo']/a['path']
  assert a['license']=='CC0-1.0' and a['source'] not in urls and a['sha256'] not in seen and sha(p)==a['sha256'],k
  assert q['geometry'] not in geom and q['images'] and q['uv'] and q['materials'] and q['faces']>0,k
  geom.add(q['geometry']);seen.add(a['sha256']);urls.add(a['source'])
  a.update(primary_sha256=a['sha256'],files=[{key:a[key] for key in ['path','bytes','sha256']}],master_commit=None,preview='Master_Control/Previews/'+k+'.jpg',preview_local='Previews/'+k+'.jpg',category=a['repo'][8:].replace('-',' '),status='REVIEW_REQUIRED',quality_grade='REVIEW_REQUIRED',selectable=False,dependencies=[],attribution_required=False,redistribution='CC0-1.0',validation='validation.json',muse_compatibility='LIVE_TEST_PENDING',textures=len(q['images']),materials=q['materials'],rigging=dict(source_armatures=q['armatures'],study_bones=0,approved=False),animations=dict(source_actions=q['actions'],study=None,approved=False))
  a['tags']=sorted(set((a['category']+' '+a['name']+' '+a['context'].split('|')[0]+' '+a['region']).lower().split()))
  if q['small_faces']:
   edit=export(src,out,a)
   if edit:
    assert edit['zero_area']==edit['removed']
    edits.append(edit)
  assert asset_manager.search(A,asset_id=k)==[a]
  m=glb_loader_v3.load_glb_v3(str(p));i=m.static_items();assert len(i)>0
  a['studio_test']=dict(id=k,items=len(i),materials=len(m.materials),rendered=False)
  del i,m
  if len(seen)%8==0:gc.collect()
 save(D/(code+'-edits.json'),edits)
 log=D/(code+'-reimport.jsonl')
 subprocess.run(['blender','-b','-t','2','--python-exit-code','1','-P',str(D/'audit.py'),'--',str(out),str(D/(code+'-edits.json')),str(log)],check=True)
 new={x['id']:x for x in map(json.loads,log.read_text().splitlines())}
 for e in edits:
  a=Q[e['id']];b=new[e['id']]
  assert not b['small_faces'] and a['faces']==b['faces']+e['removed'] and all(a[z]==b[z] for z in ['bounds','images','uv','materials'])
 save(src/(code+'-qualified.json'),A)
 print(code,len(A),len(edits),'qualified',flush=True)
