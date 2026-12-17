"""Replace raised black vent strips with inset shadows and plaster piers."""
from v13_seams import *
def revision(src,dst):
 j,d=load(src);assert src.stem.endswith('_Windcatcher') and not j.get('skins')
 parts=j['meshes'][0]['primitives']
 wall,vent=[next(q for q in parts if q['material']==k) for k in (0,3)]
 def boxes(q):return array(j,d,q['attributes']['POSITION']).reshape(-1,24,3)
 w=boxes(wall);v=boxes(vent)
 towers=[i for i,b in enumerate(w) if np.allclose(np.ptp(b,axis=0),[1.69,.23,1.67],atol=.001)]
 assert towers
 unit=np.sign(w[0]-w[0].mean(0))*.5
 ext=[];moved=0
 for i in towers:
  x,y,z=w[i].mean(0);shaft=w[i-1];assert np.allclose(np.ptp(shaft,axis=0)[[0,2]],[1.48,1.45],atol=.001)
  shaft[:,1]=np.minimum(shaft[:,1],y-1.49)
  def block(cx,cy,cz,a,b,c):ext.append(unit*[a,b,c]+[cx,cy,cz])
  block(x,y-1.55,z,1.59,.12,1.57)
  block(x,y-.175,z,1.54,.12,1.52)
  for side in [-1,1]:
   for t in [-.662,-.331,0,.331,.662]:
    block(x+t,y-.8625,z+side*.635,.117,1.255,.22)
   for t in [-.331,0,.331]:
    block(x+side*.64,y-.8625,z+t,.22,1.255,.117)
  for b in v:
   dx,dy,dz=b.mean(0)-[x,y,z]
   if abs(dy+.81)<.001 and abs(max(abs(dx),abs(dz))-.752)<.001:
    b[:,1]=np.minimum(b[:,1],y-.235)
    if abs(dx)>abs(dz):b[:,0]-=np.sign(dx)*.198
    else:b[:,2]-=np.sign(dz)*.198
    moved+=1
 assert moved==16*len(towers)
 for q,p in [(wall,w),(vent,v)]:
  at=q['attributes'];f=array(j,d,q['indices']);faces=f.reshape(-1,36)
  assert np.all(faces==faces[0]+24*np.arange(len(p))[:,None])
  if q is wall:
   for key in ['NORMAL','TEXCOORD_0']:
    a=array(j,d,at[key]);at[key]=store(j,d,at[key],np.vstack([a,np.tile(a[:24],(len(ext),1))]))
   p=np.concatenate([p,ext]);q['indices']=store(j,d,q['indices'],(faces[0]+24*np.arange(len(p))[:,None]).astype(f.dtype).reshape(-1,1))
  at['POSITION']=store(j,d,at['POSITION'],p.reshape(-1,3).astype('<f4'))
 dst.parent.mkdir(exist_ok=True);write(dst,j,d)
 print(json.dumps(dict(id=src.stem,geometry_changes=dict(towers=len(towers),inset_vents=moved,plaster_members=len(ext)))))
