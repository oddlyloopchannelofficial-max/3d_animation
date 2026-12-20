import json,sys,re,shutil,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
root,lib=map(Path,sys.argv[1:])
def read(p):return json.loads(p.read_text())
def save(p,obj):p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
A=[a for a in read(D/'MASTER_ASSET_INDEX.json') if a['batch']<4];Q=read(D/'QUALITY_TRACKER.json')
Q.update({r['id']:r for r in map(json.loads,(D/'004.jsonl').read_text().splitlines())})
for a in read(root/'004.json'):
 a.update(primary_sha256=a['sha256'],files=[{k:a[k] for k in ('path','bytes','sha256')}],preview='Master_Control/Previews/'+a['id']+'.jpg',master_commit=None,status='REVIEW_REQUIRED')
 A.append(a)
assert len(A)==len({a['primary_sha256'] for a in A})==len({a['source'] for a in A})==380
assert len({q['geometry'] for q in Q.values() if 'geometry' in q})==373
motion=read(D/'motion.json')
for a in A:
 a.pop('remote_commit',None)
 k=a['id'];q=Q[k];category=a['repo'][8:].replace('-',' ')
 tags=set(re.findall('[a-z0-9]+',(category+' '+a['name']+' '+a['region']+' '+(a['context'].split('|')[0] if a['batch']==4 else '')).lower()))
 a.update(category=category,tags=sorted(tags),dependencies=[f['path'] for f in a['files'] if f['path']!=a['path']],quality_grade='REVIEW_REQUIRED',rigging=dict(source_armatures=q.get('armatures',0),study_bones=3 if k in motion else 0,approved=False),animations=dict(source_actions=q.get('actions',0),study='Portraits/'+k+'.blend' if k in motion else None,approved=False),muse_compatibility='LIVE_TEST_PENDING',selectable=False,attribution_required=False,redistribution='CC0-1.0',textures=len(q['images']),materials=q.get('materials',0),validation='validation.json',preview_local='Previews/'+k+Path(a['preview']).suffix)
 p=(D/a['preview'].split('Master_Control/')[-1]) if a['preview'].startswith('Master_Control/') else lib/a['preview']
 dest=root/a['repo']/a['preview_local'];dest.parent.mkdir(exist_ok=True)
 shutil.copyfile(p,dest)
save(D/'MASTER_ASSET_INDEX.json',A);save(D/'QUALITY_TRACKER.json',Q)
