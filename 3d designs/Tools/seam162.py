from fit159 import *
j,d=load(Path('fit161.glb'))
parts=list(mesh(j,d))
def boundary(part):
 p,n,u,b,w,f,t=part
 _,i,ix=np.unique(p.round(5),axis=0,return_index=True,return_inverse=True)
 a=i[ix.ravel()[f.reshape(-1,3)]]
 e=np.stack([a,np.roll(a,1,axis=1)],2).reshape(-1,2)
 _,idx,c=np.unique(np.sort(e,axis=1),axis=0,return_counts=True,return_index=True)
 return e[idx[c==1]]
def ring(part,shirt):
 p=part[0];edges=boundary(part)
 nxt={int(a):int(b) for a,b in edges if (.89<p[a,1]<1.14)}
 if not shirt:nxt={b:a for a,b in nxt.items()}
 x=[min(nxt)]
 while nxt[x[-1]]!=x[0]:
  x.append(nxt[x[-1]])
  assert len(x)<=len(nxt)
 assert len(x)==len(nxt)
 return np.array(x)
shirt=list(parts[1]);pants=parts[2];P,N,U,B,W,F,_=shirt
tri=F.reshape(-1,3);shirt[5]=tri[P[tri,1].min(1)>1.0]
A=ring(shirt,True);ids=ring(pants,False)
# Relax the zigzag cut while preserving most of the waist volume.
q=j['meshes'][0]['primitives'][2]['attributes']
p,nrm,uv0,bones,weights,faces0,_=pants
weights20=np.zeros((len(ids),20));np.add.at(weights20,(np.arange(len(ids))[:,None],bones[ids]),weights[ids])
def smooth(values):
 return .25*(np.roll(values,1,0)+np.roll(values,-1,0))+.5*values
for _ in range(3):
 weights20=smooth(weights20)
 p[ids]=.55*p[ids]+.45*smooth(p[ids])
p[ids,1]=.28*p[ids,1]+.72*.958
blend=.56*np.clip((.155-p[ids,2])/.095,0,1)
for k in [9,16]:
 weights20[:,1]+=weights20[:,k]*blend;weights20[:,k]*=1-blend
bones[ids]=np.argsort(-weights20)[:,:4]
w4=np.take_along_axis(weights20,bones[ids],1);weights[ids]=w4/w4.sum(1,keepdims=True)
inner=np.setdiff1d(np.where(p[:,1]>.81)[0],ids)
for i in inner:
 slots=np.where(bones[i]==1)[0]
 if len(slots):
  for k in np.where(np.isin(bones[i],[9,16]))[0]:
   delta=weights[i,k]*.56*np.clip((.155-p[i,2])/.095,0,1)*np.clip((p[i,1]-.81)/.15,0,1)
   weights[i,k]-=delta;weights[i,slots[0]]+=delta
from scipy.optimize import minimize
from scipy.special import softmax
def tune():
 p,_,_,b,w,f,_=pants
 e=np.unique(np.sort(np.vstack([f.reshape(-1,3)[:,[i,i-1]] for i in range(3)]),axis=1),axis=0)
 length=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)
 mask=(p[e,1].min(1)>.69)&(length>.002)
 e,length=e[mask],length[mask]
 clips={'Walk':(.58,1.52),'Inspect':(.78,1.11),'Bend':(.55,1.68),'SitStand':(.44,1.94),'Greet':(.95,1.05),'Observe':(.99,1.01)}
 seq=[];bounds=[]
 for name,limits in clips.items():
  m=pose(j,d,name)[1][::3];seq.extend(m);bounds.extend([limits]*len(m))
 m=np.array(seq);low,high=np.array(bounds).T[:,:,None]
 v=np.array([skin(parts[2],M) for M in m])
 r=np.linalg.norm(v[:,e[:,0]]-v[:,e[:,1]],axis=2)/length
 dirty=np.unique(e[((r<low)|(r>high)).any(0)])
 _,ix,count=np.unique(p,axis=0,return_inverse=True,return_counts=True)
 idx=dirty[count[ix.ravel()[dirty]]==1]
 mask=np.isin(e,idx).any(1);e,length=e[mask],length[mask]
 A=np.einsum('tnkij,nj->tnki',m[:,b[idx],:3],np.c_[p[idx],np.ones(len(idx))])
 x0=np.log(np.maximum(w[idx].astype(float),1e-8))
 def loss(x):
  weights=softmax(x.reshape(-1,4),axis=1)
  v[:,idx]=np.einsum('tnki,nk->tni',A,weights)
  dv=v[:,e[:,0]]-v[:,e[:,1]]
  dist=np.maximum(1e-10,np.linalg.norm(dv,axis=2))
  ratio=dist/length
  diff=ratio-np.clip(ratio,low,high)
  factor=np.array([12 if a==.78 else 1 for a in low.ravel()])[:,None]
  g=dv*(factor*diff/(dist*length))[...,None]
  grad=np.zeros_like(v)
  for sign,k in [(1,0),(-1,1)]:np.add.at(grad.transpose(1,0,2),e[:,k],sign*g.transpose(1,0,2))
  delta=weights-w[idx]
  dw=np.einsum('tnki,tni->nk',A,grad[:,idx])+.1*delta
  return .5*(factor*diff**2).sum()+.05*(delta**2).sum(),(weights*(dw-(dw*weights).sum(1,keepdims=True))).ravel()
 res=minimize(loss,x0.ravel(),jac=True,method='L-BFGS-B',options={'maxiter':155})
 print(res.message,len(idx),res.fun)
 w[idx]=softmax(res.x.reshape(-1,4),axis=1)
tune()
def normals_for(p,faces):
 s=p[faces];fn=np.cross(s[:,1]-s[:,0],s[:,2]-s[:,0]);out=np.zeros_like(p)
 for col in faces.T:np.add.at(out,col,fn)
 return out/np.maximum(np.linalg.norm(out,axis=1,keepdims=True),1e-12)
for key,val in [('POSITION',p),('NORMAL',normals_for(p,faces0.reshape(-1,3))),('JOINTS_0',bones),('WEIGHTS_0',weights)]:
 q[key]=store(j,d,q[key],val)
Q=pants[0][ids];n=len(P);C=np.arange(len(Q))+n
a,b=np.unravel_index(np.argmin(np.linalg.norm(P[A,None]-Q,axis=2)),(len(A),len(C)))
A=np.roll(A,-a);C=np.roll(C,-b);A=np.r_[A,A[0]];C=np.r_[C,C[0]]
pos=np.vstack((P,Q))
cost=np.full((len(A),len(C)),np.inf);cost[0,0]=0;trace={}
for i,x in enumerate(A):
 for k,y in enumerate(C):
  for di,dk,face in [(1,0,[A[i-1],x,y]),(0,1,[x,y,C[k-1]])]:
   if i<di or k<dk:continue
   v=pos[face];normal=np.cross(v[1]-v[0],v[2]-v[0])
   weight=np.sum((v-np.roll(v,1,axis=0))**2)/max(np.linalg.norm(normal),1e-10)
   value=cost[i-di,k-dk]+weight
   if value<cost[i,k]:cost[i,k]=value;trace[i,k]=(i-di,k-dk,face)
i,k=len(A)-1,len(C)-1;strip=[]
while i or k:
 i,k,face=trace[i,k];strip.append(face)
faces=np.vstack((shirt[5],strip))
used,inv=np.unique(faces,return_inverse=True);faces=inv.reshape(-1,3);v=pos[used]
normals=np.zeros_like(v);s=v[faces];fn=np.cross(s[:,1]-s[:,0],s[:,2]-s[:,0])
for col in faces.T:np.add.at(normals,col,fn)
normals/=np.linalg.norm(normals,axis=1,keepdims=True)
assert np.isfinite(normals).all()
uv=np.vstack((U,U[cKDTree(P).query(Q)[1]]))
prim=j['meshes'][0]['primitives'][1];attrs=prim['attributes']
for key,val in [('POSITION',v),('NORMAL',normals),('TEXCOORD_0',uv[used]),('JOINTS_0',np.vstack((B,pants[3][ids]))[used]),('WEIGHTS_0',np.vstack((W,pants[4][ids]))[used])]:
 attrs[key]=store(j,d,attrs[key],val)
prim['indices']=store(j,d,prim['indices'],faces.astype(array(j,d,prim['indices']).dtype).reshape(-1,1))
write(Path('seam162.glb'),j,d)
j,d=load(Path('seam162.glb'));parts=list(mesh(j,d));sid=np.searchsorted(used,np.arange(n,n+len(Q)))
assert np.array_equal(parts[1][0][sid],Q)
assert set(boundary(parts[1])[parts[1][0][boundary(parts[1])[:,0],1]<1.14,0])==set(sid)
def crop(parts,M,height,yaw):
 W,H=320,240;img=np.full((H,W,3),[230,234,236],np.uint8);z=np.full((H,W),-1e8,np.float32)
 R=Rotation.from_euler('y',yaw).as_matrix().T
 center=skin(parts[2],M)[parts[2][0][:,1]>.78].mean(0)@R
 for p,n,u,b,w,f,tex in parts:
  m=sum(M[b[:,i],:3]*w[:,i,None,None] for i in range(4))
  v=(np.einsum('ijk,ik->ij',m[:,:,:3],p)+m[:,:,3])@R
  nr=np.einsum('ijk,ik->ij',m[:,:,:3],n)@R
  scale=H*.87/height
  v=(v-center)*[scale,-scale,scale]+[W/2,H/2,0]
  buf=np.ascontiguousarray(np.c_[v,u,.51+.55*np.maximum(0,nr@[-.48,.72,.49])],dtype=np.float32)
  draw(W,H,ptr(img),ptr(z),ptr(buf),ptr(f),f.size//3,ptr(tex),tex.shape[1],tex.shape[0])
 return Image.fromarray(img)
sheet=Image.new('RGB',(1280,720))
for row,(action,k) in enumerate([('Walk',57),('SitStand',53),('Bend',63)]):
 for col,yaw in enumerate([0,1.57,3.14,-1.57]):
  sheet.paste(crop(parts,pose(j,d,action)[1][k],.54,yaw),(320*col,240*row))
sheet.save('seam162.jpg',quality=95)
print(len(sid),len(strip),len(v),len(faces))
out={};arrays={}
for i,part in enumerate(parts[1:3]):
 arrays['faces'+str(i)]=part[5].reshape(-1,3)
arrays['pairs']=np.c_[sid,ids]
for a in j['animations']:
 name=a['name'];t,m=pose(j,d,name)
 verts=[np.array([skin(part,M) for M in m],dtype='f') for part in parts[1:3]]
 gap=np.max(np.linalg.norm(verts[0][:,sid]-verts[1][:,ids],axis=2))
 assert gap<1e-6
 for i,x in enumerate(verts):arrays[name+str(i)]=x
 out[name]=dict(keys=len(t),gap_m=float(gap),**measure(parts,m))
np.savez('poses.npz',**arrays)
Path('seam162.json').write_text(json.dumps(dict(actions=out,sha256=hashlib.sha256(Path('seam162.glb').read_bytes()).hexdigest(),seat=seat_test(Path('seam162.glb'))),indent=2))
