"""Add original exterior joinery to the existing modern series, Y up in metres."""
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
 assert src.stem.startswith('HSE_MOD_')
 porch=v[1];px,py,pz=porch.mean(0);width=np.ptp(porch[:,0])
 assert abs(pz-front-.81)<.01 and abs(py-.224)<.01
 balcony=k in ('Gabled','Townhouse','Split','Apartment','Courtyard')
 if balcony:
  for side in [-1,1]:
   x=px+side*width/2
   add(5,x,3.505,front+.945,.052,.06,1.65)
   for z in np.linspace(.18,1.64,13):add(5,x,3.94,front+z,.032,.81,.032)
   add(1,x,3.92,front+1.81,.087,.93,.087)
   add(2,x,4.45,front+1.81,.122,.064,.122)
 else:
  add(2,px,2.977,front+2.092,width+.36,.201,.066)
  for x in np.linspace(px-width/2+.21,px+width/2-.21,max(2,round(width/2.6)+1)):
   for sign in [-1,1]:
    if abs(x+sign*.5-px)<width/2:
     add(1,x+sign*.282,2.704,front+1.43,.61,.085,.111,sign*np.pi/4)
 for x in np.linspace(px-width/2+.21,px+width/2-.21,max(2,round(width/2.6)+1)):
  add(6,x,.508,front+1.43,.31,.12,.31)
  add(2,x,.947,front+1.43,.30,.096,.30)
  add(2,x,3.062,front+1.43,.234,.108,.234)
 # Contrasting stone nosing on all three front treads.
 for tread in v[2:5]:
  x,y,z=tread.mean(0);a,b,c=np.ptp(tread,axis=0)
  assert abs(a-2.15)<.01
  add(2,x,y+b/2+.009,z+c/2-.036,a,.018,.082)
 if k in ('Veranda','Gabled','Cottage','Homestead'):
  brick=next(q for q in parts if q['material']==7)
  chimney=array(j,d,brick['attributes']['POSITION'])[-24:]
  x,y,z=chimney.mean(0);top=chimney[:,1].max()
  assert abs(x+n*.73)<.02
  add(6,x,top+.055,z,.849,.11,.84)
  add(7,x,top+.25,z,.42,.28,.42)
  add(5,x,top+.402,z,.48,.024,.48)
 assert blocks
 for mat,items in blocks.items():
  attrs={}
  for key,values in zip(('POSITION','NORMAL','TEXCOORD_0'),zip(*items)):
   attrs[key]=store(j,d,at[key],np.vstack(values).astype('<f4'))
  f=(idx.reshape(-1)+np.arange(len(items))[:,None]*24).astype(idx.dtype).reshape(-1,1)
  parts.append(dict(material=mat,indices=store(j,d,base['indices'],f),attributes=attrs))
 dst.parent.mkdir(exist_ok=True);write(dst,j,d)
 print(json.dumps(dict(id=src.stem,geometry_changes=dict(bays=n,added_members=sum(map(len,blocks.values())),depth=float(D)))))
