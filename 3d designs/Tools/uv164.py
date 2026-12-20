"""From seam162.glb in scratch. Use Tools/fit159.py and PROOF_SO per V14."""
from fit159 import *
from scipy.spatial.transform import Slerp
j,d=load(Path('seam162.glb'));parts=list(mesh(j,d))
p,n,u,b,w,f,_=parts[1];faces=f.reshape(-1,3)
def area(uv):
 q=uv[faces];a=q[:,1]-q[:,0];h=q[:,2]-q[:,0]
 return a[:,0]*h[:,1]-a[:,1]*h[:,0]
original=u.copy();initial=area(u)
for k in np.where(abs(initial)<1e-9)[0]:
 if abs(area(u)[k])>1e-7:continue
 best=None
 for i in faces[k]:
  for z in np.linspace(0,2*np.pi,24,endpoint=False):
   test=u.copy();test[i]+=.0015*np.array([np.cos(z),np.sin(z)])
   a=area(test);mask=(faces==i).any(1)&(abs(initial)>1e-9)
   if (a[mask]*initial[mask]<=0).any():continue
   rating=abs(a[k])/(1+np.max(abs(a[mask]/initial[mask]-1),initial=0))
   if best is None or rating>best[0]:best=(rating,test)
 if best:u=best[1]
r=dict(collapsed_before=int(sum(abs(initial)<1e-9)),collapsed_after=int(sum(abs(area(u))<1e-9)),max_uv_shift=float(np.linalg.norm(u-original,axis=1).max()),changed_vertices=int((u!=original).any(1).sum()))
print(r,flush=True)
assert r['collapsed_after']==0
q=j['meshes'][0]['primitives'][1]['attributes']
q['TEXCOORD_0']=store(j,d,q['TEXCOORD_0'],u)
write(Path('uv164.glb'),j,d)
j,d=load(Path('uv164.glb'));parts=list(mesh(j,d))
r.update(sha256=hashlib.sha256(Path('uv164.glb').read_bytes()).hexdigest(),actions={})
arrays={};pair=cKDTree(parts[2][0]).query(parts[1][0]);ii=np.where(pair[0]<1e-7)[0];assert len(ii)==46
arrays['pairs']=np.c_[ii,pair[1][ii]]
for i,part in enumerate(parts[1:3]):arrays['faces'+str(i)]=part[5].reshape(-1,3)
for a in j['animations']:
 name=a['name'];t,_=pose(j,d,name);times=(t[:-1]+t[1:])/2
 for sm in a['samplers']:
  assert sm.get('interpolation','LINEAR')=='LINEAR'
  src=array(j,d,sm['output']);assert np.array_equal(t,array(j,d,sm['input']).ravel())
  y=Slerp(t,Rotation.from_quat(src))(times).as_quat() if src.shape[1]==4 else (src[:-1]+src[1:])/2
  sm['input']=store(j,d,sm['input'],times[:,None]);sm['output']=store(j,d,sm['output'],y.astype('f'))
 _,m=pose(j,d,name)
 for i,part in enumerate(parts[1:3]):arrays[name+str(i)]=np.array([skin(part,M) for M in m],dtype='f')
 gap=np.linalg.norm(arrays[name+'0'][:,ii]-arrays[name+'1'][:,pair[1][ii]],axis=2).max()
 r['actions'][name]=dict(keys=len(m),gap_m=float(gap),**measure(parts,m))
np.savez('poses.npz',**arrays)
Path('uv164.json').write_text(json.dumps(r,indent=2))
