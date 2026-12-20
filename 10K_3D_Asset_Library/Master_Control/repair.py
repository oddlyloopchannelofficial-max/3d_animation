import json,hashlib,sys
from pathlib import Path
L=Path(sys.argv[1])
out=[]
for a in json.loads((L/'asset_index.json').read_text()):
 p=L/a['primary_repository_path']
 if p.suffix!='.gltf':continue
 x=json.loads(p.read_text())
 for i in x['images']:
  i['uri']=Path(i['uri']).name
  assert (p.parent/i['uri']).is_file()
 q=p.with_name(p.stem+'_V24.gltf')
 b=(json.dumps(x,indent=2)+'\n').encode()
 if q.exists():assert q.read_bytes()==b
 else:q.write_bytes(b)
 f=next(f for f in a['files'] if f['path']==a['primary_repository_path'])
 f.update(path=str(q.relative_to(L)),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
 a.update(primary_repository_path=f['path'],file_size_bytes=sum(i['bytes'] for i in a['files']),sha256=f['sha256'])
 out.append(a)
Path(sys.argv[2]).write_text(json.dumps(out,indent=2))
