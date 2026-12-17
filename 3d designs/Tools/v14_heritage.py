"""Add original exterior joinery to the existing heritage series, Y up in metres."""
from v13_seams import *
from collections import defaultdict
def revision(src,dst):
 j,d=load(src);k=src.stem.split('_')[-1]
 parts=j['meshes'][0]['primitives'];base=next(q for q in parts if q['material']==6)
 at=base['attributes'];v=array(j,d,at['POSITION']).reshape(-1,24,3)
 unit=np.sign(v[0]-v[0].mean(0))*.5
 normal=array(j,d,at['NORMAL'])[:24];idx=array(j,d,base['indices'])[:36]
 assert idx.max()==23 and not j.get('skins')
 W,D=np.rint(np.ptp(v[0],axis=0)[[0,2]]/2.6)*2.6
 n=round(W/2.6);front=D/2;blocks=defaultdict(list)
 def add(mat,x,y,z,w,h,b,angle=0):
  c,s=np.cos(angle),np.sin(angle);rot=np.array([[c,s,0],[-s,c,0],[0,0,1]])
  local=unit*[w,h,b];uv=[]
  for face in local.reshape(-1,4,3):
   axes=np.flatnonzero(np.ptp(face,axis=0)>0);uv.extend(face[:,axes]*1.5)
  blocks[mat].append((local@rot+[x,y,z],normal@rot,uv))
 if k=='Cabin':
  x,y,z=v[1].mean(0);top=v[1,:,1].max()
  assert abs(x+W/2+.27)<.01
  add(6,x,top+.07,z,1.09,.14,1.21)
  for sign in [-1,1]:
   add(7,x,top+.32,z+sign*.25,.34,.36,.35)
   add(7,x,top+.53,z+sign*.25,.41,.06,.42)
   add(3,x,top+.565,z+sign*.25,.26,.01,.27)
 if k in ('Cabin','Thinnai') or (k=='Timber' and len(v)==5):
  for x in np.linspace(-W/2+.16,W/2-.16,n+1):
   z=front+1.83
   add(6,x,.48,z,.26,.168,.27)
   add(2,x,.59,z,.216,.052,.226)
   for side in (-1,1):
    if abs(x+side*.56)>W/2:continue
    add(1,x+side*.316,2.37,z,.70,.105,.124,side*np.pi/4)
   if k=='Thinnai':
    for y,w in [(2.49,.205),(2.555,.24),(2.604,.29)]:
     add(2,x,y,z,w,.046,w)
 if k=='Thinnai':
  for i in range(round(W/.26)+1):
   add(2,-W/2+i*.26,2.767,front+2.315,.094,.102,.184)
 if k=='Terrace':
  for x,y,z in v.mean(1)[1::3]:
   for sign in [-1,1]:
    add(6,x+sign*.684,1.47,front+.247,.147,2.16,.248)
    add(2,x+sign*.684,2.55,front+.25,.207,.126,.30)
   add(6,x,2.785,front+.235,1.69,.146,.42)
   add(2,x,2.895,front+.24,1.84,.074,.48)
   for t in range(-4,5):add(2,x+t*.166,2.67,front+.33,.085,.084,.11)
 elif k=='Timber':
  for x in (np.arange(n)-(n-1)/2)*2.6:
   for side in [-1,1]:
    add(1,x+side*.988,3.316,front+.18,.616,.092,.154,-side*.858)
    if abs(x-(n//2-(n-1)/2)*2.6)>.1:
     add(1,x+side*.99,.781,front+.18,.54,.084,.154,side*.78)
 assert blocks
 for mat,items in blocks.items():
  attrs={}
  for key,values in zip(('POSITION','NORMAL','TEXCOORD_0'),zip(*items)):
   attrs[key]=store(j,d,at[key],np.vstack(values).astype('<f4'))
  f=(idx.reshape(-1)+np.arange(len(items))[:,None]*24).astype(idx.dtype).reshape(-1,1)
  parts.append(dict(material=mat,indices=store(j,d,base['indices'],f),attributes=attrs))
 dst.parent.mkdir(exist_ok=True);write(dst,j,d)
 print(json.dumps(dict(id=src.stem,geometry_changes=dict(bays=n,added_members=sum(map(len,blocks.values())),depth=float(D)))))
