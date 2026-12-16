"""Small self-contained glTF 2 writer. Coordinates in metres, Y up."""
import numpy as np, json, struct, io
from pathlib import Path
from PIL import Image
try:
 import trimesh as tm
except ImportError:
 tm=None
from scipy.spatial.transform import Rotation

def unit(a):return a/np.maximum(1e-15,np.linalg.norm(a,axis=-1,keepdims=True))
def rgb(h):return np.array(list(bytes.fromhex(h)))/255
def grid(p):
 h,w=p.shape[:2];a=np.arange(w*h).reshape(h,w)[:-1,:-1].ravel()
 f=np.stack([a,a+w,a+1,a+1,a+w,a+w+1],1).reshape(-1,3)
 return p.reshape(-1,3),f
class Model:
 def __init__(self):
  self.buf=bytearray();self.j=dict(asset=dict(version='2.0',generator='V8 Studio'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[])],accessors=[],bufferViews=[],materials=[],images=[],textures=[])
 def view(self,data):
  v=self.j['bufferViews'];v.append(dict(buffer=0,byteOffset=len(self.buf),byteLength=len(data)));self.buf.extend(data+b'\0'*(-len(data)%4));return len(v)-1
 def acc(self,x,integer=False):
  x=np.asarray(x,dtype='<u2' if integer else '<f4');a=self.j['accessors'];n=x.size//len(x)
  assert np.isfinite(x).all()
  d=dict(bufferView=self.view(x.tobytes()),componentType=5123 if integer else 5126,count=len(x),type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}[n])
  if n in (1,3):d.update(min=x.reshape(-1,n).min(0).tolist(),max=x.reshape(-1,n).max(0).tolist())
  a.append(d);return len(a)-1
 def mat(self,name,color,rough=.7,metal=0,tex=None):
  p=dict(baseColorFactor=[*rgb(color)**2.2,1],roughnessFactor=rough,metallicFactor=metal)
  if tex is not None:
   b=io.BytesIO();Image.fromarray(np.clip(tex,0,255).astype('uint8')).save(b,'PNG')
   i=len(self.j['images']);self.j['images'].append(dict(bufferView=self.view(b.getvalue()),mimeType='image/png'))
   self.j['textures'].append(dict(source=i));p['baseColorTexture']=dict(index=i)
  a=self.j['materials'];a.append(dict(name=name,pbrMetallicRoughness=p,doubleSided=True));return len(a)-1
 def part(self,v,f,m,uv=None,skin=None):
  v=np.asarray(v);f=np.asarray(f);assert f.min()>=0 and f.max()<len(v)
  k,f=np.unique(f.ravel(),return_inverse=True);f=f.reshape(-1,3);v=v[k];assert len(v)<65535
  if tm is not None:n=tm.Trimesh(v,f,process=False).vertex_normals.copy()
  else:
   a,b,c=v[f].transpose(1,0,2);face=np.cross(b-a,c-a)
   n=np.zeros_like(v,dtype=float)
   for k0 in range(3):np.add.at(n,f[:,k0],face)
   n=unit(n)
  n[np.linalg.norm(n,axis=1)<.5]=[0,1,0]
  a=dict(POSITION=self.acc(v),NORMAL=self.acc(n),TEXCOORD_0=self.acc(v[:,:2] if uv is None else uv[k]))
  if skin:
   j,w=skin(v);a.update(JOINTS_0=self.acc(j,True),WEIGHTS_0=self.acc(w))
  self.j['meshes'][0]['primitives'].append(dict(attributes=a,material=m,indices=self.acc(f.ravel(),True)))
 def rig(self,bones):
  self.j['nodes'][0]['skin']=0;self.j['scenes'][0]['nodes'].append(1);mat=[]
  for name,parent,p in bones:
   d=dict(name=name,translation=(p-bones[parent][2] if parent>=0 else p).tolist())
   if parent>=0:self.j['nodes'][parent+1].setdefault('children',[]).append(len(mat)+1)
   self.j['nodes'].append(d);a=np.eye(4);a[3,:3]=-p;mat.append(a)
  self.j['skins']=[dict(joints=list(range(1,len(bones)+1)),inverseBindMatrices=self.acc(mat),skeleton=1)]
 def clip(self,name,t,tracks):
  a=dict(name=name,samplers=[],channels=[]);ti=self.acc(t)
  for i,angles in tracks.items():
   q=Rotation.from_euler('xyz',angles,degrees=True).as_quat()
   a['channels'].append(dict(sampler=len(a['samplers']),target=dict(node=i+1,path='rotation')))
   a['samplers'].append(dict(input=ti,output=self.acc(q),interpolation='LINEAR'))
  self.j.setdefault('animations',[]).append(a)
 def save(self,path):
  path=Path(path);path.parent.mkdir(exist_ok=True,parents=True)
  self.j['buffers']=[dict(byteLength=len(self.buf))]
  s=json.dumps({k:v for k,v in self.j.items() if v},separators=(',',':')).encode();s+=b' '*(-len(s)%4)
  path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(s)+len(self.buf),len(s),b'JSON')+s+struct.pack('<I4s',len(self.buf),b'BIN\0')+self.buf)
