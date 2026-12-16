"""Compact buffer storage on the eight repaired, single-scene V8 studies only."""
from studio import *
import subprocess
paths=[]
for key in json.loads(Path('Quality Reports/Review.json').read_text())['blocked']:
 p=target(key);paths.append(str(p))
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);buf=b[28+n:];assert g['asset']['extras']['repair']==1
 refs=[]
 for mesh in g['meshes']:
  for q in mesh['primitives']:refs.extend([(q,'indices')]+[(q['attributes'],k) for k in q['attributes']])
 for skin in g['skins']:refs.append((skin,'inverseBindMatrices'))
 for a in g['animations']:
  for s in a['samplers']:refs.extend([(s,'input'),(s,'output')])
 used=sorted(set(o[k] for o,k in refs));g['accessors']=[g['accessors'][k] for k in used]
 for o,k in refs:o[k]=used.index(o[k])
 m=Model();m.j=g;views=g['bufferViews'];g['bufferViews']=[]
 for q in g['accessors']+g['images']:
  v=views[q['bufferView']];off=v['byteOffset'];q['bufferView']=m.view(buf[off:off+v['byteLength']])
 temp=p.with_suffix('.compact');m.save(temp);temp.replace(p)
subprocess.run(['blender','-b','-t','3','--factory-startup','--disable-autoexec','--python-exit-code','1','-P','Tools/batch_import.py','--',*paths],check=True)
index=Path('asset_index.json');rows=json.loads(index.read_text())
import hashlib
for r in rows:
 if r['path'] in paths:
  b=Path(r['path']).read_bytes();r.update(size=len(b),sha256=hashlib.sha256(b).hexdigest())
index.write_text(json.dumps(rows,indent=1))
