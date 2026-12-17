from library10 import *
from PIL import Image,ImageDraw
import numpy as np,struct,io,shutil
def inspect(p):
 b=p.read_bytes()
 magic,ver,n,l=struct.unpack_from('<4sIII',b)
 assert magic==b'glTF' and ver==2 and n==len(b)
 j=json.loads(b[20:20+l])
 def view(i):
  v=j['bufferViews'][i];o=28+l+v.get('byteOffset',0)
  return b[o:o+v['byteLength']]
 def acc(i):
  a=j['accessors'][i]
  z=np.frombuffer(view(a['bufferView']),{5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]).reshape(a['count'],-1)
  assert np.isfinite(z).all()
  return z
 for im in j.get('images',[]):Image.open(io.BytesIO(view(im['bufferView']))).load()
 points=[];tris=0
 for m in j['meshes']:
  for q in m['primitives']:
   attr=q['attributes'];v=acc(attr['POSITION']);f=acc(q['indices']).reshape(-1,3)
   assert f.max()<len(v) and len(acc(attr['TEXCOORD_0']))==len(v)==len(acc(attr['NORMAL']))
   assert q['material']<len(j['materials'])
   points.append(v);tris+=len(f)
 v=np.vstack(points)
 return dict(vertices=len(v),triangles=tris,materials=len(j['materials']),textures=len(j.get('textures',[])),sha256=hashlib.sha256(b).hexdigest(),size=n,bounds=[v.min(0).tolist(),v.max(0).tolist()],geometry_sha256=hashlib.sha256(v.tobytes()).hexdigest())
def batch(num,parent,ids,src,note):
 a=json.load(open('asset_index.json'));by={x['id']:x for x in a}
 assert 1<=len(ids)<=5
 sheet=Image.new('RGB',(360*len(ids),330),'#162134');draw=ImageDraw.Draw(sheet)
 proof=f'Preview Renders/V10_{num}.jpg';report=f'Quality Reports/V10_{num}.json'
 evidence=[]
 for k,i in enumerate(ids):
  x=by[i];p=Path(x['path']);new=Path('out10')/p.name
  assert x['version']<9 and hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'],i
  metrics=inspect(new)
  assert metrics['sha256']!=x['sha256']
  sheet.paste(Image.open(str(new)+'.jpg'),(360*k,0));draw.text((360*k+10,308),i,fill='white')
  evidence.append(dict(id=i,previous=x['sha256'],old_vertices=x['vertices'],**metrics))
  x.update(**metrics,version=10,source_v10=src,report_v10=report,prior_status=x['status'],status='VISUAL_REVIEW_PENDING',default_selection=False,preview=proof,proof=proof,checks='GLB length, finite positions normals UVs, indices, image decode and Blender preview',v10_changes=note)
 sheet.save(proof,quality=91)
 save(report,dict(parent=parent,review=note,preview=proof,metrics=evidence,limitations='Single low-sample camera. Close-ups, hidden surfaces, runtime and final approval pending.'))
 for i in ids:
  p=Path(by[i]['path']);shutil.copyfile(Path('out10')/p.name,p)
 save('asset_index.json',a);rebuild(a,parent,num)
 r=json.load(open('Quality Reports/resume.json'))
 with open('../PROGRESS.md','a') as out:out.write(f"\n- V10 batch {num} · {ids[0]} through {ids[-1]} · {len(r['completed'])}/700 initial. Next {r['next_id']}. See 3d designs/{report}. No new approvals.\n")
 print(json.dumps([by[i]['path'] for i in ids]+[proof,report]))
if __name__=='__main__':batch(int(sys.argv[1]),sys.argv[2],sys.argv[3].split(','),*sys.argv[4:])
