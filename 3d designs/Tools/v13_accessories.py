"""Shape footwear toe spring and brim roll on the four Batch 78 accessories."""
from v13_seams import *
def revision(src,dst):
 j,d=load(src);k=int(src.name[4:7]);assert 47<=k<=50
 changes=[]
 for q in j['meshes'][0]['primitives']:
  a=q['attributes'];v=array(j,d,a['POSITION']);n=array(j,d,a['NORMAL'])
  w=array(j,d,a['WEIGHTS_0']);b=array(j,d,a['JOINTS_0'])
  assert np.max(abs(w.sum(1)-1))<.002 and w.min()>=0 and b.max()<len(j['skins'][0]['joints'])
  def lift(x,z):
   if k==50:
    r=np.hypot(x,z-.065)
    return np.clip((r-.128)/.095,0,1)**2*(.009+.005*np.cos(3*np.arctan2(z-.065,x)))
   return {47:.005,48:.008,49:.011}[k]*np.maximum((z-.14)/.09,0)**2
  x,y,z=v.T;dy=lift(x,z)
  if dy.max()==0:continue
  for i in [0,2]:
   dx=.0001 if i==0 else 0;dz=.0001 if i==2 else 0
   n[:,i]-=n[:,1]*(lift(x+dx,z+dz)-lift(x-dx,z-dz))/.0002
  n/=np.linalg.norm(n,axis=1,keepdims=True);v[:,1]+=dy
  a['POSITION']=store(j,d,a['POSITION'],v);a['NORMAL']=store(j,d,a['NORMAL'],n)
  changes.append(dict(vertices=int(sum(dy>0)),max_lift_m=float(max(dy))))
 for m in j['materials']:
  m['pbrMetallicRoughness'].update(metallicFactor=0,roughnessFactor={47:.68,48:.53,49:.74,50:.89}[k])
 dst.parent.mkdir(exist_ok=True);write(dst,j,d)
 print(json.dumps(dict(id=src.stem,geometry_changes=changes,clips=[a['name'] for a in j['animations']])))
