from pathlib import Path
import json,hashlib,base64,struct
rows=[]
for p in sorted(Path('../3d designs').rglob('*.gltf')):
 d=json.loads(p.read_bytes())
 for b in d['buffers']:
  assert len(base64.b64decode(b['uri'].split(',')[1]))==b['byteLength']
 rows.append(dict(id=p.stem,source=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),parts=len(d['nodes'])))
assert len(rows)==23
Path('originals.json').write_text(json.dumps(rows,indent=2))
