"""Fold paired leaf grids with a species-dependent camber and twist."""
from v13_seams import *
def revision(src,dst):
 j,d=load(src);family=(int(src.name[4:7])-1)//5
 amp=[.14,.18,.09,.075,.22,.17,.11,.19,.13,.12][family]
 changes=[]
 for q in j['meshes'][0]['primitives']:
  a=q['attributes'];v=array(j,d,a['POSITION']);uv=array(j,d,a['TEXCOORD_0'])
  # Detect interior leaf rows only. Keep stem loops, flower centres and endpoints fixed.
  ix=np.where((abs(uv[:,0]-.5)<1e-6)&(uv[:,1]>0)&(uv[:,1]<1))[0]
  ix=ix[(ix>0)&(ix<len(v)-1)]
  ix=ix[(uv[ix-1,0]==0)&(uv[ix+1,0]==1)&(uv[ix-1,1]==uv[ix,1])&(uv[ix+1,1]==uv[ix,1])]
  if not len(ix):continue
  t=uv[ix,1];width=np.linalg.norm(v[ix+1]-v[ix-1],axis=1)
  phase=v[ix,0]*9+v[ix,2]*7+family
  fold=width*amp*np.sin(np.pi*t)
  roll=fold*np.sin(phase+np.pi*t)*.62
  v[ix,1]+=fold*.35
  v[ix-1,1]+=roll-fold*.38;v[ix+1,1]-=roll+fold*.38
  f=array(j,d,q['indices']).reshape(-1,3);n=array(j,d,a['NORMAL']);acc=np.zeros_like(n)
  x,y,z=v[f].transpose(1,0,2);cross=np.cross(y-x,z-x)
  for col in f.T:np.add.at(acc,col,cross)
  lens=np.linalg.norm(acc,axis=1);mask=np.zeros(len(v),bool)
  for step in (-1,0,1):mask[ix+step]=True
  mask&=lens>1e-12
  acc[(acc*n).sum(1)<0]*=-1;n[mask]=acc[mask]/lens[mask,None]
  a['POSITION']=store(j,d,a['POSITION'],v);a['NORMAL']=store(j,d,a['NORMAL'],n)
  changes.append(dict(material=q['material'],paired_surface_rows=len(ix),max_fold_m=float(fold.max())))
 assert changes
 dst.parent.mkdir(exist_ok=True);write(dst,j,d);print(json.dumps(dict(id=src.stem,geometry_changes=changes)))
