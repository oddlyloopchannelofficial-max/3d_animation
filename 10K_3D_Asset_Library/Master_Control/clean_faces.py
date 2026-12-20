"""Prepare separate review versions by filtering degenerate glTF triangles only."""
from pathlib import Path
import json,struct,hashlib,sys
import numpy as np
D=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def export(src,out,a):
 p=src/a['repo']/a['path'];q=out/a['repo']/a['path']
 raw=p.read_bytes();assert digest(raw)==a['primary_sha256']
 embedded=p.suffix=='.glb'
 if embedded:
  n=struct.unpack_from('<I',raw,12)[0]
  doc=json.loads(raw[20:20+n]);data=bytearray(raw[28+n:])
 else:
  doc=json.loads(raw);data=bytearray((p.parent/doc['buffers'][0]['uri']).read_bytes())
 assert len(doc['buffers'])==1
 def view(idx):
  acc=doc['accessors'][idx];buf=doc['bufferViews'][acc['bufferView']]
  dim={'SCALAR':1,'VEC3':3}[acc['type']];dt=np.dtype({5123:'<u2',5125:'<u4',5126:'<f4'}[acc['componentType']])
  assert not acc.get('sparse') and buf['buffer']==0
  return np.ndarray((acc['count'],dim),dtype=dt,buffer=data,offset=buf.get('byteOffset',0)+acc.get('byteOffset',0),strides=(buf.get('byteStride',dt.itemsize*dim),dt.itemsize))
 removed=zero=0
 seen=set()
 for mesh in doc['meshes']:
  for pr in mesh['primitives']:
   idx=pr['indices'];assert idx not in seen and pr.get('mode',4)==4;seen.add(idx)
   v=view(pr['attributes']['POSITION']).astype('float64')
   f=view(idx).reshape(-1,3);x,y,z=v[f].transpose(1,0,2)
   area=np.linalg.norm(np.cross(y-x,z-x),axis=1)*.5
   assert np.isfinite(area).all()
   keep=f[area>1e-12];assert len(keep)>0
   removed+=len(f)-len(keep);zero+=int((area==0).sum())
   if len(keep)!=len(f):
    f[:len(keep)]=keep
    doc['accessors'][idx].update(count=int(keep.size),min=[int(keep.min())],max=[int(keep.max())])
 if not removed:return None
 q.parent.mkdir(parents=True,exist_ok=True)
 js=json.dumps(doc,separators=(',',':')).encode()
 if embedded:
  js+=b' '*(-len(js)%4)
  payload=struct.pack('<4sIII4s',b'glTF',2,28+len(data)+len(js),len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data
 else:payload=js
 files=[]
 for f in a['files']:
  srcfile=src/a['repo']/f['path'];target=out/a['repo']/f['path']
  assert digest(srcfile.read_bytes())==f['sha256']
  b=payload if target==q else data if target.suffix=='.bin' else srcfile.read_bytes()
  if target.exists():assert target.read_bytes()==b
  else:target.write_bytes(b)
  files.append(dict(path=f['path'],bytes=len(b),sha256=digest(b)))
 return dict(id=a['id'],path=a['path'],repo=a['repo'],files=files,removed=removed,zero_area=zero,source_hash=a['primary_sha256'])
if __name__=='__main__':
 src,out=map(Path,sys.argv[1:]);assert src.resolve()!=out.resolve()
 Q=json.loads((D/'QUALITY_TRACKER.json').read_text())
 edits=[export(src,out,a) for a in json.loads((D/'MASTER_ASSET_INDEX.json').read_text()) if Q[a['id']].get('small_faces')]
 edits=list(filter(None,edits))
 (out/'edits.json').write_text(json.dumps(edits,indent=2))
 print(len(edits),sum(e['removed'] for e in edits),sum(e['zero_area'] for e in edits))
