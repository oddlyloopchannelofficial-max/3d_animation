"""Read-only on the indexed content. Write separate QA evidence and correction queue."""
import json,struct,hashlib,io,zipfile,ast,sys,collections
from pathlib import Path
import numpy as np
from PIL import Image
def digest(b):return hashlib.sha256(b).hexdigest()
def glb(b):
 assert struct.unpack_from('<4sII',b)==(b'glTF',2,len(b))
 n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:n+20]);buf=b[n+28:]
 def get(k):
  a=j['accessors'][k];v=j['bufferViews'][a['bufferView']]
  assert 'byteStride' not in v
  ar=np.frombuffer(buf,{5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],offset=v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]).reshape(a['count'],-1)
  assert np.isfinite(ar).all()
  return ar
 return j,buf,get
def audit():
 rows=json.load(open('asset_index.json'));out={};groups=collections.defaultdict(list)
 issues=dict(HUM='face and fingers, eye direction, poses and interaction',CLO='fit, hem thickness and cloth penetration in motion',ANM='species anatomy, gait and ground contact',BRD='flight silhouette, feather overlap and landing',HSE='wall cutouts, interiors, glazing and roof detail',BLD='room depth, doors and masonry',TER='landscape edges, slope detail and scale',PLT='leaf thickness, branch attachment and wind',VEH='cabins, wheel contact and doors',OBJ='rim, seams, glaze and grip',MEC='clearances, moving parts and dimensions',FUR='joinery, grain, hinges and upholstery',MAT='repeat scale, physical response and live renderer')
 for row in rows:
  p=Path(row['path']);b=p.read_bytes();key=row['id'];prefix=key[:3];assert digest(b)==row['sha256']
  d=out[key]=dict(sha256=digest(b),priority=1 if prefix in ['HUM','CLO','ANM','BRD'] else 2 if prefix in ['MAT','OBJ','VEH'] else 3,correction=issues[prefix],closeup='not certified',runtime='untested')
  if prefix=='MAT':
   with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    a=[np.asarray(Image.open(io.BytesIO(z.read(k+'.png'))).convert('RGB')) for k in ['BaseColor','Normal','ORM']]
    assert len(set(x.shape for x in a))==1
    d.update(size=list(a[0].shape[:2]),seam=[round(float(np.abs(x[0].astype(float)-x[-1]).mean()),2) for x in a],roughness=[int(f(a[2][:,:,1])) for f in [np.min,np.max]],metallic=int(np.median(a[2][:,:,2])))
   continue
  j,buf,get=glb(b);vv=[];nt=bad=flat=boundary=nonman=0;sig=hashlib.sha256();sizes=[]
  for im in j.get('images',[]):
   v=j['bufferViews'][im['bufferView']];o=v.get('byteOffset',0);img=Image.open(io.BytesIO(buf[o:o+v['byteLength']]));img.verify();sizes.append(list(img.size))
  skins=j.get('skins',[]);bones=len(skins[0]['joints']) if skins else 0
  for m in j['meshes']:
   for q in m['primitives']:
    at=q['attributes'];x=get(at['POSITION']);vv.append(x);f=get(q['indices']).reshape(-1,3);nt+=len(f);assert f.max()<len(x)
    sig.update(f.tobytes());a,b,c=x[f].transpose(1,0,2);bad+=int((np.linalg.norm(np.cross(b-a,c-a),axis=1)<1e-12).sum())
    edge=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1).astype(np.uint64);ct=np.unique(edge[:,0]*len(x)+edge[:,1],return_counts=True)[1]
    boundary+=int(sum(ct==1));nonman+=int(sum(ct>2))
    uv=get(at['TEXCOORD_0']);a,b,c=uv[f].transpose(1,0,2);u=b-a;v=c-a;flat+=int((abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])<1e-12).sum())
    if bones:assert get(at['JOINTS_0']).max()<bones and np.allclose(get(at['WEIGHTS_0']).sum(1),1,atol=.0001)
  clips={}
  for clip in j.get('animations',[]):
   durations=[]
   for ch in clip['channels']:
    s=clip['samplers'][ch['sampler']];t=get(s['input']).ravel();v=get(s['output']);assert np.all(np.diff(t)>0) and len(t)==len(v)
    if ch['target']['path']=='rotation':assert np.allclose(np.linalg.norm(v,axis=1),1,atol=.0001)
    durations.append(float(t[-1]))
   clips[clip['name']]=round(max(durations),4)
  x=np.vstack(vv);g=digest(x[np.lexsort(x.T)].tobytes());groups[sig.hexdigest()].append(key)
  d.update(triangles=nt,extent=np.ptp(x,0).round(5).tolist(),positions=g,degenerate=bad,zero_uv_area=flat,boundary_edges=boundary,nonmanifold_edges=nonman,images=sizes,bones=bones,clips=clips,morphs=sum(len(q.get('targets',[])) for m in j['meshes'] for q in m['primitives']))
 assert len(out)==len(set(d['sha256'] for d in out.values()))==750
 assert len({d['positions'] for d in out.values() if 'positions' in d})==700
 tools={p.name:[n.name for n in ast.walk(ast.parse(p.read_text())) if isinstance(n,(ast.ClassDef,ast.FunctionDef))] for p in Path('Tools').glob('*.py')}
 sheets={p.name:Image.open(p).size for p in Path('Previews').glob('*.jpg')}
 report=dict(notes='Shared indices indicate topology families. UV boundaries may be deliberate. Measurements are not artistic or collision approvals.',assets=out,shared_topology=[v for v in groups.values() if len(v)>1],sources=tools,previews=sheets)
 Path('Quality Reports/V9_'+sys.argv[1]+'.json').write_text(json.dumps(report,separators=(',',':')))
 print(len(out),len(sheets),len(tools),len(report['shared_topology']),collections.Counter(k for r in out.values() for k in ['degenerate','nonmanifold_edges','zero_uv_area'] if r.get(k)),sum(r.get('images')==[] for r in out.values()))
if __name__=='__main__':audit()
