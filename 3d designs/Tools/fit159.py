"""Run with PROOF_SO as in V14, original.glb and recovered rebuilt.glb (batch 157)."""
from v16_local import *
from v14_inspect import *
def pose(j,d,name):
 a=next(a for a in j["animations"] if a["name"]==name)
 tr={c["target"]["node"]:a["samplers"][c["sampler"]] for c in a["channels"]}
 t=array(j,d,next(iter(tr.values()))['input']).ravel()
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
def evaluate(path,row):
 j,d=load(path);parts=list(mesh(j,d));p,_,_,b,w,f,_=parts[2]
 e=np.unique(np.sort(np.vstack([f.reshape(-1,3)[:,[i,i-1]] for i in range(3)]),axis=1),axis=0)
 length=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)
 mask=(p[e,1].min(1)>.69)&(length>.002)
 e,length=e[mask],length[mask]
 clips={a['name']:pose(j,d,a['name'])[1] for a in j['animations']}
 mats=np.concatenate(list(clips.values()))
 v=np.array([skin(parts[2],m) for m in mats])
 def ratios():
  return np.linalg.norm(v[:,e[:,0]]-v[:,e[:,1]],axis=2)/length
 if row==2:
  # Coordinate descent on unique vertices. Penalize collapse and overextension across all actions.
  low=np.repeat([.8,.50,.8,.78,.54,.34],[len(x) for x in clips.values()])[:,None]
  high=np.repeat([1.2,1.55,1.2,1.11,1.72,2.13],[len(x) for x in clips.values()])[:,None]
  def loss(r):return np.maximum(low-r,0)**2+np.maximum(r-high,0)**2
  _,ix,count=np.unique(p,axis=0,return_inverse=True,return_counts=True)
  for step in [.035,.025,.02,.015,.01,.008,.004,.002,.001]:
   cost=loss(ratios()).max(0)
   for i in np.unique(e[cost>1e-8]):
    if count[ix.ravel()[i]]!=1:continue
    idx=np.where((e==i).any(1))[0];other=e[idx].sum(1)-i
    A=mats[:,b[i],:3]@np.r_[p[i],1.]
    def score(x):
     r=np.linalg.norm(x[:,None]-v[:,other],axis=2)/length[idx]
     z=loss(r);return z.max(axis=0).sum()+.005*z.sum()
    best=score(v[:,i]);pick=None
    for a in np.where(w[i]>=step)[0]:
     for c in np.where(w[i]>0)[0]:
      if a==c:continue
      x=v[:,i]+step*(A[:,c]-A[:,a]);val=score(x)
      if val<best-1e-10:best=val;pick=(a,c,x)
    if pick:
     a,c,x=pick;w[i,a]-=step;w[i,c]+=step;v[:,i]=x
  q=j['meshes'][0]['primitives'][2]['attributes']
  q['WEIGHTS_0']=store(j,d,q['WEIGHTS_0'],w)
  write(Path('fit159.glb'),j,d)
  return evaluate(Path('fit159.glb'),3)
 r=ratios();out={};start=0
 for col,(name,m) in enumerate(clips.items()):
  z=r[start:start+len(m)];start+=len(m)
  out[name]=[len(m),round(float(z.min()),5),round(float(z.max()),5)]
  key=int(np.argmin(z.min(1))) if name in ['Walk','SitStand','Inspect'] else len(m)//2
  out[name].append(key)
  sheet.paste(frame(parts,m[key],1.8,.6),(180*col,240*min(row,2)))
 print(path,out,flush=True)
 return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),keys_min_max_preview=out,seat=seat_test(path),feet=contact(parts,clips['SitStand']))
if __name__=='__main__':
 sheet=Image.new('RGB',(1080,720))
 out={}
 for i,n in enumerate(['original','rebuilt','candidate']):out[n]=evaluate(Path(('rebuilt' if i==2 else n)+'.glb'),i)
 sheet.save('fit159.jpg',quality=94)
 Path('fit159.json').write_text(json.dumps(out,indent=2))
