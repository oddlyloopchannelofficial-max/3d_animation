"""Run from 3d designs after validating each batch with Blender."""
import json,struct,hashlib,ast
from pathlib import Path
from collections import Counter
import numpy as np
def read(p):return json.loads(Path(p).read_text())
def save(p,data):Path(p).write_text(json.dumps(data,indent=1))
rows=read('asset_index.json')
known={r['path']:r for r in rows}
cast={r['path']:r for p in Path('Quality Reports').glob('Cast*.json') for r in read(p)}
hosts={p.split('/')[-1]:h for h,_,p in ast.literal_eval(Path('Tools/garments.py').read_text().split('inventory=')[1].split('if __name__')[0])}
checks=read('Quality Reports/Blender.json')
geo=set()
for p in sorted(Path('.').rglob('*.glb')):
 b=p.read_bytes();sha=hashlib.sha256(b).hexdigest()
 assert struct.unpack_from('<4sII',b)==(b'glTF',2,len(b))
 n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);data=b[28+n:]
 def arr(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dim={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
  x=np.frombuffer(data,{5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],a['count']*dim,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,dim)
  assert np.isfinite(x).all()
  return x
 pts=[];tri=0;nj=len(g.get('skins',[{'joints':[]}])[0]['joints'])
 for m in g['meshes']:
  for q in m['primitives']:
   at=q['attributes'];x=arr(at['POSITION']);idx=arr(q['indices']);assert idx.max()<len(x) and idx.size%3==0
   tri+=idx.size//3;pts.append(x)
   if nj:assert arr(at['JOINTS_0']).max()<nj and np.allclose(arr(at['WEIGHTS_0']).sum(1),1)
 x=np.vstack(pts);sig=hashlib.sha256(x[np.lexsort(x.T)].tobytes()).hexdigest()
 assert sig not in geo,p
 geo.add(sig)
 for clip in g.get('animations',[]):
  for t in clip['samplers']:
   assert (np.diff(arr(t['input']).ravel())>0).all();arr(t['output'])
 if str(p) in known:
  assert known[str(p)]['sha256']==sha,p
  continue
 meta=g['asset'].get('extras',{})
 row=cast.get(str(p),dict(id=p.stem,name=p.stem[8:].replace('_',' '),category=p.parent.name,path=str(p),format='GLB',size=len(b),sha256=sha,vertices=len(x),triangles=tri,materials=len(g['materials']),textures=len(g.get('images',[])),bones=nj,clips=[a['name'] for a in g.get('animations',[])],bounds=[x.min(0).tolist(),x.max(0).tolist()],units='m',up='Y',version=1,dependencies=[],source=meta.get('source','Tools/garments.py'),license=meta.get('license','CC0 inputs, original additions'),status='REQUIRES_VISUAL_REVIEW',limitations=meta.get('limitations','Host-specific clothing. Check body masking and fit in motion.'),checks='geometry, indices, weights, animation tracks and Blender import',geometry_sha256=sig))
 if p.stem in hosts:row.update(host=hosts[p.stem],preview='Previews/Clothing.jpg')
 if meta.get('host'):row['host']=meta['host']
 assert row['sha256']==sha and checks.get(p.stem)=='PASS',p
 rows.append(row)
assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'] for r in rows)
assert len(rows)==len({r['id'] for r in rows})==len({r['sha256'] for r in rows})==len(geo)+50
save('asset_index.json',rows)
c=Counter(r['path'].split('/')[0] for r in rows)
print(len(rows),c)
record=Path('../PROGRESS.md')
suffix=record.read_text().partition('## Verified recovery and expansion')[2] if record.exists() else ''
record.write_text(f"""# V8 library checkpoint

Branch codex-v8-studio-01. The first 626 assets comprise 519 previously indexed entries plus 96 recovered people and 11 recovered garments. The 23 older prototypes are excluded.

{len(rows)}/750 inventoried ({len(rows)/7.5:.2f}%). {len(geo)} GLBs and 50 surface packs. {750-len(rows)} inventory slots remain. Blender import, SHA-256, position signatures and rig checks are technical checks only. No new hero approval. Review close-ups, garment collisions, species anatomy, action timing and Muse playback separately.

## Inventory

"""+''.join(f'- {k} — {v}\n' for k,v in sorted(c.items()))+"""
## Resume

Use the current branch tip and 3d designs/asset_index.json. Preserve existing files. Tools/catalogue.json records the expansion requests. Compare its IDs to the live index before scheduling work. Run Tools/ledger.py from 3d designs after Blender checks. Verify the branch after each ten new files and the final partial batch. The earlier interrupted MP4 is not a deliverable.
"""+("\n## Verified recovery and expansion"+suffix if suffix else ""))
