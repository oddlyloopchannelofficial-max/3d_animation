from v15_motion import *
from scipy.spatial import cKDTree
def skin(part,m):
 p,n,u,b,w,f,tex=part
 return sum((m[b[:,i],:3]@np.c_[p,np.ones(len(p))][:,:,None])[...,0]*w[:,i,None] for i in range(4))
def measure(parts,m):
 p,_,_,b,w,f,_=parts[2]
 e=np.unique(np.sort(np.vstack([f.reshape(-1,3)[:,[i,i-1]] for i in range(3)]),axis=1),axis=0)
 def lengths(x):return np.linalg.norm(x[e[:,0]]-x[e[:,1]],axis=1)
 e=e[(p[e,1].min(1)>.69)&(lengths(p)>.002)]
 hands=np.isin(parts[0][3][:,0],[8,15])
 knee=(p[:,1]>.34)&(p[:,1]<.56)
 ratios=[];gap=[]
 for M in m:
  v=skin(parts[2],M);h=skin(parts[0],M)[hands]
  ratios.append(lengths(v)/lengths(p));gap.append(cKDTree(v[knee]).query(h)[0].min())
 r=np.array(ratios)
 return dict(hand_knee_vertex_mm=round(min(gap)*1000,2),hip_edge_range=np.round([r.min(),r.max()],3).tolist(),worst_frame_p05_p95=np.round([np.percentile(r,5,axis=1).min(),np.percentile(r,95,axis=1).max()],3).tolist())
def gait(parts,t,m):
 p=parts[0][0];v=np.array([skin(parts[0],M)[p[:,1]<.006] for M in m]);out=[]
 for side in [1,-1]:
  x=v[:,side*p[p[:,1]<.006,0]>0];y=x[:,:,1].min(1);z=x[:,:,2].mean(1)
  for a in np.split(np.where(y<.0005)[0],np.where(np.diff(np.where(y<.0005)[0])>1)[0]+1):
   if len(a)>3:out.append([side,int(a[0]),int(a[-1]),round(-np.polyfit(t[a],z[a],1)[0],5),round(np.ptp(z[a]+.810*t[a])*1000,3)])
 return out
def adjust(src,dst,factor):
 j,d=load(src);a,=[a for a in j['animations'] if a['name']=='SitStand']
 tr={c['target']['node']:a['samplers'][c['sampler']] for c in a['channels']}
 def rot(k):return Rotation.from_quat(array(j,d,tr[k]['output']))
 offset=Rotation.from_rotvec(rot(2).as_rotvec()*factor)
 for k in [2,3,10,17,7,14]:
  if k not in tr:continue
  if k in [7,14] and k not in j['nodes'][2]['children']:continue
  r=(offset.inv() if k==2 else offset)*rot(k)
  tr[k]['output']=store(j,d,tr[k]['output'],r.as_quat().astype('<f4'))
 t,m=pose(j,d,'SitStand')
 root=tr[1];x=array(j,d,root['output'])-m[:,j['skins'][0]['joints'].index(12),:3,3]
 root['output']=store(j,d,root['output'],x.astype('<f4'))
 write(dst,j,d)
def smooth(src,dst,passes,strength=.65):
 from scipy.sparse import coo_matrix,diags
 j,d=load(src);p,n,u,b,w,f,_=list(mesh(j,d))[2]
 _,ix=np.unique(p,axis=0,return_inverse=True);ix=ix.ravel()
 e=ix[f.reshape(-1,3)];a=e.ravel();c=np.roll(e,1,axis=1).ravel()
 A=coo_matrix((np.ones(len(a)),(a,c))).tocsr();A=A+A.T
 A=diags(1/np.maximum(1,A.sum(1).A1))@A
 v=np.zeros((len(p),20));np.add.at(v,(np.arange(len(p))[:,None],b),w)
 B=coo_matrix((np.ones(len(p)),(ix,np.arange(len(p))))).tocsr()
 B=diags(1/B.sum(1).A1)@B
 mask=np.clip((p[:,1:2]-.69)/.07,0,1)*np.clip((.969-p[:,1:2])/.04,0,1)
 mask*=np.clip((abs(p[:,:1])-.02)/.04,0,1)*np.clip((.09-p[:,2:3])/.04,0,1)
 for _ in range(passes):v+=mask*strength*((A@(B@v))[ix]-v)
 ids=np.argsort(-v)[:,:4];wt=np.take_along_axis(v,ids,1);wt/=wt.sum(1,keepdims=True)
 q=j['meshes'][0]['primitives'][2]['attributes']
 for k,x in [('JOINTS_0',ids.astype(b.dtype)),('WEIGHTS_0',wt.astype(w.dtype))]:q[k]=store(j,d,q[k],x)
 write(dst,j,d)
def relax(dst):
 # Improve the worst front fold without splitting UV duplicates or changing seat weights.
 j,d=load(dst);parts=list(mesh(j,d));m=pose(j,d,'SitStand')[1];p,_,_,b,w,f,_=parts[2]
 e=np.unique(np.sort(np.vstack([f.reshape(-1,3)[:,[i,i-1]] for i in range(3)]),axis=1),axis=0)
 def lengths(x):return np.linalg.norm(x[e[:,0]]-x[e[:,1]],axis=1)
 e=e[(p[e,1].min(1)>.69)&(lengths(p)>.002)]
 A=np.einsum('tnkij,nj->tnki',m[:64,b,:3],np.c_[p,np.ones(len(p))])
 v=np.einsum('tnki,nk->tni',A,w)
 for it in range(16):
  r=np.array([lengths(x) for x in v])/lengths(p)
  pair=e[np.unravel_index(np.argmin(r),r.shape)[1]]
  best=r.min();choice=None
  for i in pair:
   if sum((p==p[i]).all(1))!=1 or p[i,2]<.06:continue
   edges=e[(e==i).any(1)];other=edges.sum(1)-i
   for k in [0,1,2]:
    for l in [0,1,2]:
     if l==k or w[i,l]<.002:continue
     for x in [.004,.01,.02,.03]:
      if w[i,l]<x:continue
      u=v[:,i]+x*(A[:,i,k]-A[:,i,l])
      ratio=np.linalg.norm(u[:,None]-v[:,other],axis=-1)/np.linalg.norm(p[i]-p[other],axis=1)
      if ratio.min()>best and ratio.max()<2.25:
       best=ratio.min();choice=(i,k,l,x,u)
  if choice is None:break
  i,k,l,x,u=choice;w[i,k]+=x;w[i,l]-=x;v[:,i]=u
  print(pair,i,k,l,x,best)
 q=j['meshes'][0]['primitives'][2]['attributes']
 q['WEIGHTS_0']=store(j,d,q['WEIGHTS_0'],w)
 write(dst,j,d)
if __name__=='__main__':
 src,dst=map(Path,sys.argv[1:])
 assert src.resolve()!=dst.resolve()
 adjust(src,dst,1.55);smooth(dst,dst,1,.45);relax(dst)
 results={};sheet=Image.new('RGB',(1080,960))
 for row,file in enumerate([src,dst]):
  j,d=load(file);parts=list(mesh(j,d));t,m=pose(j,d,'SitStand')
  other=[a for a in j['animations'] if a['name']!='SitStand']
  if row:assert other==keep and d[:len(raw)]==raw
  else:keep=other;raw=d
  results[['before','after'][row]]=dict(sha256=hashlib.sha256(file.read_bytes()).hexdigest(),seat=seat_test(file),feet=contact(parts,m),**measure(parts,m))
  for view,yaw in enumerate([1.55,.45]):
   for col,k in enumerate([0,19,31,52,82,104]):sheet.paste(frame(parts,m[k],1.8,yaw),(180*col,240*(2*row+view)))
 sheet.save('hip.jpg',quality=95)
 results['walk_stance']=gait(parts,*pose(j,d,'Walk'))
 Path('motion.json').write_text(json.dumps(results))
 for name in ['SitStand','Walk']:
  t,m=pose(j,d,name)
  with open(name+'.rgb','wb') as out:
   for M in m:
    out.write(np.hstack([np.asarray(frame(parts,M,1.8,yaw)) for yaw in [1.55,.45]]).tobytes())
