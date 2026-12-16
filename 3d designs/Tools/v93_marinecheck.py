from pathlib import Path
import json,hashlib,io,numpy as np
from PIL import Image
sha=lambda x:hashlib.sha256(x).hexdigest()
records={}
for p in sorted(Path(__import__('sys').argv[1]).glob('*.glb')):
 b=p.read_bytes();assert int.from_bytes(b[8:12],'little')==len(b)
 end=20+int.from_bytes(b[12:16],'little');d=json.loads(b[20:end]);buf=b[end+8:]
 def raw(i):
  r=d['bufferViews'][i];a=r.get('byteOffset',0);return buf[a:a+r['byteLength']]
 def acc(i):
  a=d['accessors'][i];return np.frombuffer(raw(a['bufferView']),{5123:'<u2',5126:'<f4'}[a['componentType']]).reshape(a['count'],-1)
 for im in d['images']:Image.open(io.BytesIO(raw(im['bufferView']))).verify()
 pts=[];nt=0
 for pr in d['meshes'][0]['primitives']:
  a={k:acc(n) for k,n in pr['attributes'].items()};v=a['POSITION'];pts.append(v)
  assert all(np.isfinite(w).all() for w in a.values()) and np.allclose(np.linalg.norm(a['NORMAL'],axis=1),1,atol=.001)
  if d.get('skins'):assert a['JOINTS_0'].max()<len(d['skins'][0]['joints']) and np.allclose(a['WEIGHTS_0'].sum(1),1)
  f=acc(pr['indices']).reshape(-1,3);nt+=len(f);assert f.max()<len(v)
  x,y,z=v[f].transpose(1,0,2);assert np.linalg.norm(np.cross(y-x,z-x),axis=1).min()>1e-12
 for clip in d.get('animations',[]):
  for s in clip['samplers']:
   q=acc(s['output']);t=acc(s['input']).ravel()
   assert len(q)==len(t) and (np.diff(t)>0).all() and (q.shape[1]==3 or np.allclose(np.linalg.norm(q,axis=1),1)) and (np.allclose(q[0],q[-1],atol=.0001) or (q.shape[1]==4 and np.allclose(q[0],-q[-1],atol=.0001)))
 v=np.vstack(pts);assert np.ptp(v,axis=0).min()>0
 assert all(np.isfinite(acc(k)).all() for k in range(len(d['accessors'])))
 records[p.stem]=dict(bones=len(d['skins'][0]['joints']) if d.get('skins') else 0,clips=[c['name'] for c in d.get('animations',[])],size=len(b),vertices=len(v),triangles=nt,geometry_sha256=sha(v.tobytes()),sha256=sha(b),bounds=[v.min(0).tolist(),v.max(0).tolist()],materials=len(d['materials']),textures=len(d['textures']))
assert len(set(r['geometry_sha256'] for r in records.values()))==len(records)>0
print(json.dumps(records))
