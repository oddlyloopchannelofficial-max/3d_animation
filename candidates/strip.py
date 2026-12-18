# Remove unused primitive texture coordinate bindings on untextured hardware.
import json,struct,sys
from pathlib import Path
for name in sys.argv[1:]:
 p=Path(name,name+'.glb');data=p.read_bytes()
 n=struct.unpack_from('<I',data,12)[0];d=json.loads(data[20:20+n]);tail=data[20+n:]
 for mesh in d['meshes']:
  for part in mesh['primitives']:
   if 'Texture' not in json.dumps(d['materials'][part['material']]):
    part['attributes'].pop('TEXCOORD_0',None)
 used=sorted({i for m in d['meshes'] for a in m['primitives'] for i in [a['indices'],*a['attributes'].values()]})
 assert not d.get('animations') and not d.get('skins')
 d['accessors']=[d['accessors'][j] for j in used]
 for m in d['meshes']:
  for a in m['primitives']:
   a['indices']=used.index(a['indices'])
   a['attributes']={k:used.index(v) for k,v in a['attributes'].items()}
 views=sorted({a['bufferView'] for a in d['accessors']+d['images']})
 d['bufferViews']=[d['bufferViews'][j] for j in views]
 for a in d['accessors']+d['images']:a['bufferView']=views.index(a['bufferView'])
 raw=json.dumps(d,separators=(',',':')).encode();raw+=b' '*(-len(raw)%4)
 p.write_bytes(data[:8]+struct.pack('<II',20+len(raw)+len(tail),len(raw))+b'JSON'+raw+tail)
