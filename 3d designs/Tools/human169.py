from fit159 import *
from scipy.optimize import minimize
from scipy.special import softmax
j,d=load(Path('uv164.glb'));parts=list(mesh(j,d));pants=parts[2]
pair=cKDTree(pants[0]).query(parts[1][0]);ii=np.where(pair[0]<1e-7)[0];assert len(ii)==46
from sweep169 import weights
bones,wt=weights(.12,.99,.55,.72)
pants[3][:]=bones;pants[4][:]=wt
def assign(index,key,val):
 q=j['meshes'][0]['primitives'][index]['attributes']
 q[key]=store(j,d,q[key],val)
p,n,u,b,w,f,_=parts[1]
assign(2,"JOINTS_0",pants[3])
b[ii]=pants[3][pair[1][ii]]
w[ii]=pants[4][pair[1][ii]]
assign(2,'WEIGHTS_0',pants[4])
tri=f.reshape(-1,3);edges=np.vstack([tri[:,[i,i-1]] for i in range(3)])
_,ix,c=np.unique(np.sort(edges,1),axis=0,return_counts=True,return_index=True)
for side in (-1,1):
 nxt={x:y for x,y in edges[ix[c==1]] if p[x,0]*side>.2}
 ring=[min(nxt)]
 while nxt[ring[-1]]!=ring[0]:
  ring.append(nxt[ring[-1]]);assert len(ring)<=len(nxt)
 assert len(ring)==22
 ring=np.array(ring);center=p[ring].mean(0)
 def lap(x):return .5*x+.25*np.roll(x,1,0)+.25*np.roll(x,-1,0)
 v=p[ring].copy();W=np.zeros((22,20));np.add.at(W,(np.arange(22)[:,None],b[ring]),w[ring])
 for _ in range(4):v=lap(v);W=lap(W)
 p[ring]=center+1.15*(v-center)
 b[ring]=np.argsort(-W)[:,:4];ww=np.take_along_axis(W,b[ring],axis=1);w[ring]=ww/ww.sum(1,keepdims=True)
 # Relax triangles immediately above the cut, retaining the original skeleton.
 region=np.unique(tri[np.isin(tri,ring).any(1)])
 region=np.setdiff1d(region,ring)
 for _ in range(3):
  ref=p.copy()
  for i in region:
   adj=np.unique(tri[(tri==i).any(1)])
   p[i]=.66*ref[i]+.34*ref[adj].mean(0)
 axis=np.array([side*.72,.69,0]);axis/=np.linalg.norm(axis)
 # Use the local angular ordering to set evenly spaced rim samples.
 angles=np.unwrap(np.arctan2((v-center)[:,2],(v-center)@axis));direction=np.sign(angles[-1]-angles[0]);grid=direction*2*np.pi*np.arange(len(ring))/len(ring);grid+=np.mean(angles-grid)
 p[ring]=center+np.cos(grid[:,None])*axis*.042+np.sin(grid[:,None])*np.array([0,0,.052])
 p[ring]=.6*p[ring]+.4*(center+1.05*(v-center))
 upper=7 if side>0 else 14
 print("cuff",side,np.unique(b[ring,0],return_counts=True))
normal=np.zeros_like(p);r=p[tri];fn=np.cross(r[:,1]-r[:,0],r[:,2]-r[:,0])
for col in tri.T:np.add.at(normal,col,fn)
normal/=np.linalg.norm(normal,axis=1,keepdims=True)
assert np.isfinite(normal).all()
for key,x in [('POSITION',p),('NORMAL',normal),('JOINTS_0',b),('WEIGHTS_0',w)]:assign(1,key,x)
write(Path('human169.glb'),j,d)
