"""Offline GLB delivery profile. Reuse geometry buffers byte for byte and limit embedded JPEGs to 1024 pixels. Originals stay intact."""
from pathlib import Path
import sys,io,struct,hashlib,json
from PIL import Image
D=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def compact(b,limit=1024):
 n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);data=b[n+28:]
 views=g['bufferViews'];assert len(g['buffers'])==1
 imgs={i['bufferView'] for i in g.get('images',[]) if i['mimeType']=='image/jpeg'}
 assert not (imgs & {a.get('bufferView') for a in g['accessors']})
 packed=bytearray();prev=0
 for j,v in sorted(enumerate(views),key=lambda z:z[1].get('byteOffset',0)):
  start=v.get('byteOffset',0);end=start+v['byteLength'];assert start>=prev and end<=len(data)
  prev=end;chunk=data[start:end]
  if j in imgs:
   source=Image.open(io.BytesIO(chunk))
   if max(source.size)>limit:
    source.thumbnail((limit,limit),Image.Resampling.LANCZOS)
    dest=io.BytesIO();source.save(dest,'JPEG',quality=91,subsampling=0,optimize=True)
    if len(dest.getvalue())<len(chunk):chunk=dest.getvalue()
  packed.extend(bytes(-len(packed)%4));v['byteOffset']=len(packed);v['byteLength']=len(chunk);packed.extend(chunk)
 g['buffers'][0]['byteLength']=len(packed);packed.extend(bytes(-len(packed)%4))
 js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
 result=struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(packed),len(js),b'JSON')+js+struct.pack('<I4s',len(packed),b'BIN\0')+packed
 return result if len(result)<len(b) else b
if __name__=='__main__':
 root,out=map(Path,sys.argv[1:]);assert out.resolve()!=root.resolve()
 prior={r['id']:r for r in json.loads((D/'compact.json').read_text())} if (D/'compact.json').exists() else {}
 records=[]
 for a in json.loads((D/'MASTER_ASSET_INDEX.json').read_text()):
  if a['category'] not in ('architecture','environments') or not a['path'].endswith('.glb'):continue
  p=root/a['repo']/a['path'];dest=out/a['repo']/a['path'];dest.parent.mkdir(exist_ok=True,parents=True)
  b=p.read_bytes();assert sha(b)==a['primary_sha256']
  if dest.exists():
   c=dest.read_bytes()
   r=prior.get(a['id'])
   if r:
    assert r['source_sha256']==sha(b) and r['sha256']==sha(c)
   else:assert compact(b)==c
  else:c=compact(b);dest.write_bytes(c)
  records.append(dict(id=a['id'],repo=a['repo'],path=a['path'],source_sha256=sha(b),original=len(b),bytes=len(c),sha256=sha(c)))
 (D/'compact.json').write_text(json.dumps(records,indent=2))
 print(len(records),sum(a['original'] for a in records),sum(a['bytes'] for a in records))
