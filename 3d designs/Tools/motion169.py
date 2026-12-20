from fit159 import *
from scipy.spatial.transform import Slerp
for file in ['uv164','human169']:
 j,d=load(Path(file+'.glb'));parts=list(mesh(j,d));r={'sha256':hashlib.sha256(Path(file+'.glb').read_bytes()).hexdigest(),'actions':{}}
 arrays={};pair=cKDTree(parts[2][0]).query(parts[1][0]);ii=np.where(pair[0]<1e-7)[0];assert len(ii)==46
 arrays['pairs']=np.c_[ii,pair[1][ii]]
 for i,part in enumerate(parts[1:3]):arrays['faces'+str(i)]=part[5].reshape(-1,3)
 for a in j['animations']:
  name=a['name'];t,_=pose(j,d,name);times=np.sort(np.r_[t,(t[:-1]+t[1:])/2])
  for sm in a['samplers']:
   assert sm.get('interpolation','LINEAR')=='LINEAR'
   src=array(j,d,sm['output']);assert np.array_equal(t,array(j,d,sm['input']).ravel())
   y=Slerp(t,Rotation.from_quat(src))(times).as_quat() if src.shape[1]==4 else np.array([np.interp(times,t,k) for k in src.T]).T
   sm['input']=store(j,d,sm['input'],times[:,None]);sm['output']=store(j,d,sm['output'],y.astype('f'))
  _,m=pose(j,d,name)
  for i,part in enumerate(parts[1:3]):arrays[name+str(i)]=np.array([skin(part,M) for M in m],dtype='f')
  gap=np.linalg.norm(arrays[name+'0'][:,ii]-arrays[name+'1'][:,pair[1][ii]],axis=2).max()
  feet=soles(parts,m)[:,:,1].min(1)
  r['actions'][name]=dict(samples=len(m),gap_m=float(gap),floor_min_max_mm=(1000*np.array([feet.min(),feet.max()])).tolist(),**measure(parts,m))
  if name=='Walk':r['walk']=gait(parts,times,m)
 np.savez(file+'169.npz',**arrays)
 Path(file+'169.json').write_text(json.dumps(r,indent=2))
