"""Run with the indexed ANM_047_Dolphin.glb in scratch. Requires v13_seams."""
from v13_seams import *
src=Path('ANM_047_Dolphin.glb');j,d=load(src)
assert hashlib.sha256(src.read_bytes()).hexdigest()=='059e6c67faa084e923ad5f6c3afdcbf54b63971335254c13d299e49ca75356b4'
out=Path('trial166');out.mkdir(exist_ok=True)
for i in (9,10,11,12):
 prim=j['meshes'][0]['primitives'][i];at=prim['attributes']
 p=array(j,d,at['POSITION']);f=array(j,d,prim['indices']).reshape(-1,3)
 assert p.shape==(575,3)
 x=p.reshape(23,25,3);center=(x.max(1)+x.min(1))[:,None,:]/2
 if i in (10,12):
  # Turn thick upright cross-sections into horizontal hydrofoils.
  dy=x[:,:,1]-center[:,:,1];dz=x[:,:,2]-center[:,:,2]
  x[:,:,1]=-dz*.88
  x[:,:,2]=center[:,:,2]+dy*.92
  x[:,:,0]*=.83
 else:
  x[:,:,1]=center[:,:,1]+.23*(x[:,:,1]-center[:,:,1])
  x[:,:,2]=center[:,:,2]+.69*(x[:,:,2]-center[:,:,2])
  x[:,:,0]=np.sign(x[:,:,0])*(.19+(abs(x[:,:,0])-.19)*.83)
 uv=array(j,d,at["TEXCOORD_0"]);uv[:,0]=.03+.45*uv[:,0];at["TEXCOORD_0"]=store(j,d,at["TEXCOORD_0"],uv)
 q=p[f];fn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);norm=np.zeros_like(p)
 for col in f.T:np.add.at(norm,col,fn)
 rings=norm.reshape(23,25,3);rings[:,0]+=rings[:,-1];rings[:,-1]=rings[:,0]
 norm/=np.linalg.norm(norm,axis=1,keepdims=True)
 assert np.isfinite(norm).all()
 if np.mean(np.sum(norm.reshape(x.shape)*(x-x.mean(axis=1,keepdims=True)),axis=2))<0:
  norm*=-1
  prim['indices']=store(j,d,prim['indices'],f[:,[0,2,1]].copy().reshape(-1,1))
 for key,value in [('POSITION',p),('NORMAL',norm)]:at[key]=store(j,d,at[key],value)
write(out/src.name,j,d)
orig,raw=load(src);assert d[:len(raw)]==raw and all(orig[k]==j[k] for k in ['animations','skins','nodes','materials'])
