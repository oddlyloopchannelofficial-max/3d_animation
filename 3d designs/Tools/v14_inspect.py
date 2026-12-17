"""Fix planted Inspect poses, independently skin foot vertices and render sampled motion.
Build Tools/proof.cpp as a shared library and set PROOF_SO to its path.
Run python Tools/v14_inspect.py destination originals... from 3d designs.
"""
from v13_seams import *
from scipy.spatial.transform import Rotation
import ctypes as ct,os
draw=ct.CDLL(os.environ['PROOF_SO']).draw
def ptr(a):return ct.c_void_p(a.ctypes.data)
def clip(j):return next(a for a in j['animations'] if a['name']=='Inspect')
def tracks(j):
 a=clip(j);assert all(c['target']['path']=='rotation' for c in a['channels'])
 return {c['target']['node']:a['samplers'][c['sampler']] for c in a['channels']}
def matrices(j,d):
 tr=tracks(j);t=array(j,d,tr[2]['input']).ravel()
 parents={c:i for i,n in enumerate(j['nodes']) for c in n.get('children',[])}
 g={};skin=j['skins'][0];joints=skin['joints']
 for k in joints:
  local=np.tile(np.eye(4),(len(t),1,1));node=j['nodes'][k]
  assert not any(x in node for x in ('matrix','scale','rotation'))
  local[:,:3,3]=node['translation']
  if k in tr:
   assert np.array_equal(t,array(j,d,tr[k]['input']).ravel())
   local[:,:3,:3]=Rotation.from_quat(array(j,d,tr[k]['output'])).as_matrix()
  g[k]=g[parents[k]]@local if k in parents else local
 inv=array(j,d,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
 return t,np.stack([g[k] for k in joints],1)@inv
def mesh(j,d):
 for q in j['meshes'][0]['primitives']:
  a=q['attributes'];p,n,u,b,w=[array(j,d,a[k]) for k in ('POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0')]
  assert np.allclose(w.sum(1),1,atol=.002)
  mat=j['materials'][q['material']]['pbrMetallicRoughness'];tex=np.ones((1,1,3))*255
  if 'baseColorTexture' in mat:
   im=j['textures'][mat['baseColorTexture']['index']]['source'];v=j['bufferViews'][j['images'][im]['bufferView']];o=v.get('byteOffset',0)
   tex=np.asarray(Image.open(io.BytesIO(d[o:o+v['byteLength']])).convert('RGB'))
  tex=np.ascontiguousarray(tex*np.power(mat.get('baseColorFactor',[1,1,1])[:3],1/2.2),dtype=np.uint8)
  yield p,n,u,b,w,array(j,d,q['indices']).astype(np.int32),tex
def contact(parts,M):
 p=np.vstack([x[0] for x in parts]);b=np.vstack([x[3] for x in parts]);w=np.vstack([x[4] for x in parts])
 result=[]
 for side in [-1,1]:
  mask=(p[:,1]<p[:,1].min()+.006)&(p[:,0]*side>0)
  assert mask.any()
  pts=np.c_[p[mask],np.ones(sum(mask))]
  posed=sum((M[:,b[mask,i],:3]@pts[None,:,:,None])[...,0]*w[mask,i][None,:,None] for i in range(4))
  diff=posed-posed[0]
  result.append(dict(samples=len(M),vertices=len(pts),max_mm=round(1000*float(np.max(np.linalg.norm(diff,axis=2))),5),minimum_y_mm=round(1000*float(posed[:,:,1].min()),4)))
 return result
def frame(parts,M,height,yaw):
 W,H=180,240;img=np.full((H,W,3),[230,234,236],np.uint8);z=np.full((H,W),-1e8,np.float32)
 R=Rotation.from_euler('y',yaw).as_matrix().T
 for p,n,u,b,w,f,tex in parts:
  m=sum(M[b[:,i],:3]*w[:,i,None,None] for i in range(4))
  v=(np.einsum('ijk,ik->ij',m[:,:,:3],p)+m[:,:,3])@R
  nr=np.einsum('ijk,ik->ij',m[:,:,:3],n)@R
  scale=H*.87/height
  v=v*[scale,-scale,scale]+[W/2,H*.935,0]
  buf=np.ascontiguousarray(np.c_[v,u,.51+.55*np.maximum(0,nr@[-.48,.72,.49])],dtype=np.float32)
  draw(W,H,ptr(img),ptr(z),ptr(buf),ptr(f),f.size//3,ptr(tex),tex.shape[1],tex.shape[0])
 img[int(H*.935)+1]=[111,125,131]
 return Image.fromarray(img)
def fix(src,folder):
 j,d=load(src);a=tracks(j);t,m=matrices(j,d);parts=list(mesh(j,d))
 assert j['nodes'][2]['name']=='pelvis' and j['nodes'][3]['name']=='spine-3'
 rot=[Rotation.from_quat(array(j,d,a[k]['output'])) for k in [2,3]]
 for k,v in [(2,Rotation.identity(len(t))),(3,rot[0]*rot[1])]:
  a[k]['output']=store(j,d,a[k]['output'],v.as_quat().astype('<f4'))
 dst=folder/src.name;write(dst,j,d)
 jj,dd=load(dst);original,raw=load(src)
 assert dd[:len(raw)]==raw and all(original[x]==jj[x] for x in ['skins','nodes','meshes','materials'])
 assert [a for a in jj['animations'] if a['name']!='Inspect']==[a for a in original['animations'] if a['name']!='Inspect']
 _,fixed=matrices(jj,dd);before=contact(parts,m);after=contact(parts,fixed)
 assert max(x['max_mm'] for x in after)<.001
 height=max(x[0][:,1].max() for x in parts)
 sheet=Image.new('RGB',(900,480))
 for row,seq in enumerate([m,fixed]):
  for col,num in enumerate([0,22,48,98,126]):sheet.paste(frame(parts,seq[num],height,1.08),(180*col,240*row))
 sheet.save(folder/(src.stem+'.jpg'),quality=90)
 return dict(id=src.stem,before=before,after=after,duration=float(t[-1]),sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),size=dst.stat().st_size)
if __name__=='__main__':
 folder=Path(sys.argv[1]);folder.mkdir(exist_ok=True)
 for name in sys.argv[2:]:
  p=Path(name);result=fix(p,folder);(folder/(p.stem+'.json')).write_text(json.dumps(result))
