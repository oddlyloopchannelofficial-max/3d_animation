"""Terrain detail fields with fixed borders. Reuse original UVs and biome textures."""
from v13_seams import *
def revision(src,dst):
 j,d=load(src);family,l=divmod(int(src.name[4:7])-1,5)
 q=j['meshes'][0]['primitives'][0];a=q['attributes'];p=array(j,d,a['POSITION'])
 assert len(p)==81*81
 z,x=np.mgrid[-1:1:81j,-1:1:81j];h=p[:,1].reshape(81,81)
 relief=float(h.max());dz,dx=np.gradient(h);slope=np.hypot(dx,dz);s=slope/(slope.mean()+1e-6)
 u=x+.037*np.sin(9*z+l);w=z+.032*np.sin(8*x-l);r=np.hypot(u,w)
 taper=np.clip((1-np.maximum(abs(x),abs(z)))*8,0,1)
 angle=np.arctan2(w,u)
 if family==0:field=-np.maximum(0,np.cos(17*angle+5*r+l))**4*r*np.minimum(s,2)*.006
 elif family==1:field=.005*np.sin(h*1.82+l)*np.minimum(1,s)
 elif family==2:field=.009*np.cos(angle*23+r*5)*np.exp(-((r-.48-l*.04)/.23)**2)
 elif family==3:field=.004*np.sin(56*(x*np.cos(l*.16)+z*np.sin(l*.16))+4*np.sin(z*3+l))
 elif family==4:field=.005*np.sin(w*48+u*11)*np.exp(-h/(.25*relief))
 elif family==5:field=.006*np.sin(29*u+4*l)*np.cos(22*w)*np.minimum(1,s)
 elif family==6:field=.005*np.cos(49*u+11*w)*np.exp(-((h/relief-.21)/.13)**2)
 elif family==7:field=.003*np.sin((x*.65+z*.35)*(5+l)*9.8)*np.minimum(1,s)
 elif family==8:field=.007*np.sin(h*1.22+l)*np.minimum(1,s)
 else:field=.004*np.sin(58*u+17*z+l)*np.cos(7*w)/(1+s)
 before=h.copy();h[:]=np.maximum(0,h+relief*field*taper)
 assert np.array_equal(h[taper==0],before[taper==0])
 f=array(j,d,q['indices']).reshape(-1,3);v0,v1,v2=p[f].transpose(1,0,2)
 cross=np.cross(v1-v0,v2-v0);n=np.zeros_like(p)
 for col in f.T:np.add.at(n,col,cross)
 n/=np.linalg.norm(n,axis=1,keepdims=True)
 if n[:,1].mean()<0:
  n*=-1;q['indices']=store(j,d,q['indices'],f[:,::-1].reshape(-1,1).copy())
 assert np.all(n[:,1]>0)
 a['POSITION']=store(j,d,a['POSITION'],p);a['NORMAL']=store(j,d,a['NORMAL'],n)
 dst.parent.mkdir(exist_ok=True);write(dst,j,d)
 print(json.dumps(dict(id=src.stem,geometry_changes=dict(max_offset_m=float(abs(h-before).max()),fixed_border=True,modified=int((h!=before).sum())))))
