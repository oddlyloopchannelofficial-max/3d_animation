"""Run with batch 159 fit159.glb in scratch, PROOF_SO set per V14."""
from fit159 import *
import fit159
from scipy.optimize import minimize
from scipy.special import softmax
j,d=load(Path('fit159.glb'));parts=list(mesh(j,d));p,_,_,b,w,f,_=parts[2]
e=np.unique(np.sort(np.vstack([f.reshape(-1,3)[:,[i,i-1]] for i in range(3)]),axis=1),axis=0)
length=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)
mask=(p[e,1].min(1)>.69)&(length>.002)
e,length=e[mask],length[mask]
clips={'Walk':(.58,1.52),'Inspect':(.78,1.11),'Bend':(.55,1.68),'SitStand':(.37,2.1),'Greet':(.95,1.05),'Observe':(.99,1.01)}
seq=[];bounds=[]
for name,limits in clips.items():
 m=pose(j,d,name)[1][::2];seq.extend(m);bounds.extend([limits]*len(m))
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
res=minimize(loss,x0.ravel(),jac=True,method='L-BFGS-B',options={'maxiter':260})
print(res.message,len(idx),res.fun)
w[idx]=softmax(res.x.reshape(-1,4),axis=1)
q=j['meshes'][0]['primitives'][2]['attributes'];q['WEIGHTS_0']=store(j,d,q['WEIGHTS_0'],w)
write(Path('fit161.glb'),j,d)
fit159.sheet=Image.new('RGB',(1080,480))
out={n:evaluate(Path(n+'.glb'),i) for i,n in enumerate(['fit159','fit161'])}
fit159.sheet.save('fit161.jpg',quality=94)
Path('fit161.json').write_text(json.dumps(out,indent=2))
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
sheet=Image.new('RGB',(960,720))
for row,n in enumerate(['original','fit159','fit161']):
 j,d=load(Path(n+'.glb'));parts=list(mesh(j,d))
 for col,(name,k,yaw) in enumerate([('Inspect',83,3.14),('SitStand',53,3.14),('SitStand',53,1.57)]):
  sheet.paste(crop(parts,pose(j,d,name)[1][k],.44,yaw),(320*col,240*row))
sheet.save('waist161.jpg',quality=95)
