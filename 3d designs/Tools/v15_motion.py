"""Use the proof.cpp shared library per v14_inspect. Run on an original GLB."""
from v14_inspect import *
def pose(j,d,name):
 a=next(a for a in j["animations"] if a["name"]==name)
 tr={c["target"]["node"]:a["samplers"][c["sampler"]] for c in a["channels"]}
 t=array(j,d,tr[2]['input']).ravel()
 parents={c:i for i,n in enumerate(j['nodes']) for c in n.get('children',[])}
 g={};skin=j['skins'][0];joints=skin['joints']
 for k in joints:
  local=np.tile(np.eye(4),(len(t),1,1));node=j['nodes'][k]
  assert not any(x in node for x in ('matrix','scale','rotation'))
  local[:,:3,3]=node['translation']
  if k in tr:
   assert np.array_equal(t,array(j,d,tr[k]['input']).ravel())
   if k==1:local[:,:3,3]=array(j,d,tr[k]["output"])
   else:local[:,:3,:3]=Rotation.from_quat(array(j,d,tr[k]['output'])).as_matrix()
  g[k]=g[parents[k]]@local if k in parents else local
 inv=array(j,d,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
 return t,np.stack([g[k] for k in joints],1)@inv
def soles(parts,M):
 p=np.vstack([x[0] for x in parts]);b=np.vstack([x[3] for x in parts]);w=np.vstack([x[4] for x in parts])
 mask=p[:,1]<.14
 pts=np.c_[p[mask],np.ones(sum(mask))]
 return sum((M[:,b[mask,i],:3]@pts[None,:,:,None])[...,0]*w[mask,i][None,:,None] for i in range(4))
def review(src,out):
 j,d=load(src);parts=list(mesh(j,d));height=max(x[0][:,1].max() for x in parts)
 sheet=Image.new('RGB',(1080,480))
 for row,name in enumerate(['Walk','Bend']):
  t,m=pose(j,d,name)
  print(name, contact(parts,m))
  for col,k in enumerate(([0,12,24,36,48,60],[0,23,36,63,94,126])[row]):
   sheet.paste(frame(parts,m[k],height,1.36 if col<4 else .3),(180*col,240*row))
 sheet.save(out,quality=92)

def chair(src,dst):
 """Original seated transition. Anchor both ankles using the sampled skin matrices."""
 j,d=load(src)
 assert not any(a['name']=='SitStand' for a in j['animations'])
 import copy
 a=copy.deepcopy(next(a for a in j['animations'] if a['name']=='Bend'))
 a['name']='SitStand';j['animations'].append(a)
 t=array(j,d,a['samplers'][0]['input']).ravel().copy()
 s=np.minimum(t,t[-1]-t)/(.42*t[-1])
 s=np.clip(s,0,1);s=s*s*(3-2*s)
 lean=4*s*(1-s)
 hip=8*s+22*lean
 shin=-8*s-12*lean
 thigh=-80*s-10*lean
 angles={2:hip,3:3*s+12*lean,4:3*lean,6:-9*s-18*lean,
         10:thigh-hip,17:thigh-hip,11:shin-thigh,18:shin-thigh,12:-shin,19:-shin}
 for c in a['channels']:
  k=c['target']['node'];sam=a['samplers'][c['sampler']]
  if k==1:
   root=sam;x=np.zeros((len(t),3))
  elif k in (7,14):
   x=Rotation.from_euler('XZ',np.c_[-24*s-45*lean,(-23-7*s)*(1 if k==7 else -1)],degrees=True).as_quat()
  else:x=Rotation.from_euler('x',angles[k][:,None],degrees=True).as_quat()
  sam['output']=store(j,d,sam['output'],x.astype('<f4'))
 _,m=pose(j,d,'SitStand')
 offset=-m[:,j['skins'][0]['joints'].index(12),:3,3]
 root['output']=store(j,d,root['output'],offset.astype('<f4'))
 write(dst,j,d)
 jj,dd=load(dst);orig,raw=load(src)
 assert dd[:len(raw)]==raw and jj['animations'][:-1]==orig['animations']
 assert all(jj[k]==orig[k] for k in ('nodes','skins','meshes','materials'))
 _,m=pose(jj,dd,'SitStand');parts=list(mesh(jj,dd))
 metrics=contact(parts,m);print(metrics)
 assert max(x['max_mm'] for x in metrics)<.1
 sheet=Image.new('RGB',(1080,480))
 for row,yaw in enumerate([1.55,.45]):
  for col,k in enumerate([0,21,34,63,88,111]):
   sheet.paste(frame(parts,m[k],1.8,yaw),(180*col,240*row))
 sheet.save(dst.with_suffix('.jpg'),quality=94)

if __name__=='__main__':
 src,dst=map(Path,sys.argv[1:])
 assert src.resolve()!=dst.resolve()
 review(src,dst.with_name(dst.stem+'_gait.jpg'))
 chair(src,dst)

def seat_test(path):
 """Vertex clearance over a fixed seat footprint, in metres."""
 j,d=load(path);t,m=pose(j,d,'SitStand')
 result=[]
 for p,n,u,b,w,f,tex in list(mesh(j,d))[:3]:
  M=sum(m[:,b[:,i],:3]*w[None,:,i,None,None] for i in range(4))
  v=np.einsum('tijk,ik->tij',M[:,:,:,:3],p)+M[:,:,:,3]
  inside=(abs(v[:,:,0])<=.25)&(v[:,:,2]<=-.15)&(v[:,:,2]>=-.55)
  clearance=np.where(inside,v[:,:,1],2).min(1)-.387
  result.append(dict(min_mm=round(float(clearance.min()*1000),3),penetrating_keys=int(sum(clearance<0)),within_mm=int(sum(abs(clearance)<.001))))
 return result
