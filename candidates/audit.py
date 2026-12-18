"""Audit indexed triangles after welding identical GLB positions per mesh and material."""
import json,struct,sys,hashlib
from pathlib import Path
import numpy as np
def check(path):
 data=path.read_bytes()
 n=struct.unpack_from('<I',data,12)[0];d=json.loads(data[20:20+n])
 def array(i):
  a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
  dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']])
  size={'SCALAR':1,'VEC3':3}[a['type']]
  return np.ndarray((a['count'],size),dtype=dt,buffer=data,offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',size*dt.itemsize),dt.itemsize))
 report=dict(sha256=hashlib.sha256(data).hexdigest(),meshes=len(d['meshes']),triangles=0,boundaries=0,oversubscribed=0,winding=0,degenerate=0,inverted_or_flat=0)
 for m in d['meshes']:
  for p in m['primitives']:
   assert p.get('mode',4)==4
   pts=array(p['attributes']['POSITION']).astype('d')
   assert np.isfinite(pts).all()
   xyz,ix=np.unique(pts,axis=0,return_inverse=True)
   f=ix.ravel()[array(p['indices']).ravel()].reshape(-1,3)
   a,b,c=xyz[f].transpose(1,0,2);normal=np.cross(b-a,c-a)
   report['triangles']+=len(f)
   report['degenerate']+=int(np.sum(np.linalg.norm(normal,axis=1)<1e-15))
   report['inverted_or_flat']+=int(np.sum(a*normal)<=0)
   u=f.ravel();v=np.roll(f,-1,axis=1).ravel()
   keys=np.minimum(u,v)*len(xyz)+np.maximum(u,v)
   _,index,count=np.unique(keys,return_inverse=True,return_counts=True)
   report['boundaries']+=int(np.sum(count==1))
   report['oversubscribed']+=int(np.sum(count>2))
   report['winding']+=int(np.sum((count==2)&(np.bincount(index,weights=np.sign(u-v))!=0)))
 return report
for k in sys.argv[1:] or [r['id'] for r in json.load(open('catalogue.json'))]:
 path=Path(k,k+'.glb')
 result=check(path)
 print(k,*list(result.values())[3:],flush=True)
 (path.parent/'topology.json').write_text(json.dumps(result,indent=2))
