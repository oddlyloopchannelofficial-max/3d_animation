from fit159 import *
j,d=load(Path('fit161.glb'))
p,n,u,b,w,f,t=list(mesh(j,d))[1]
blend=(.77-.48*np.clip((abs(p[:,0])-.075)/.065,0,1))*np.clip((1.045-p[:,1])/.06,0,1)*np.clip((.18-p[:,2])/.10,0,1)
for i in np.where(blend>0)[0]:
 for k in np.where(np.isin(b[i],[9,16]))[0]:
  slot=np.where(b[i]==1)[0]
  if len(slot):
   delta=w[i,k]*blend[i];w[i,k]-=delta;w[i,slot[0]]+=delta
q=j['meshes'][0]['primitives'][1]['attributes'];q['WEIGHTS_0']=store(j,d,q['WEIGHTS_0'],w)
taper=np.clip((1.02-p[:,1])/.095,0,1)
p[:,0]*=1+.04*taper
p[:,2]+=.004*taper*np.tanh((p[:,2]-.045)*28)
q["POSITION"]=store(j,d,q["POSITION"],p)
write(Path('hem161.glb'),j,d)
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
for row,n in enumerate(['original','fit161','hem161']):
 j,d=load(Path(n+'.glb'));parts=list(mesh(j,d))
 for col,(name,k,yaw) in enumerate([('Inspect',83,3.14),('SitStand',53,3.14),('SitStand',53,1.57)]):
  sheet.paste(crop(parts,pose(j,d,name)[1][k],.44,yaw),(320*col,240*row))
sheet.save('hem161.jpg',quality=95)
