"""Unfold collapsed UV faces on thin garment walls. Preserve the existing panel UVs."""
from v11_cloth import *
def store(j,d,i,x):
 a=j['accessors'][i].copy();a.pop('byteOffset',None)
 a.update(count=len(x),bufferView=len(j['bufferViews']))
 if 'min' in a or 'max' in a:
  a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
 raw=x.tobytes()
 j['bufferViews'].append(dict(buffer=0,byteOffset=len(d),byteLength=len(raw)))
 d.extend(raw+b'\0'*(-len(raw)%4));j['accessors'].append(a)
 return len(j['accessors'])-1
def unfold(path):
 j,d=load(path);total=0
 for m in j['meshes']:
  for q in m['primitives']:
   at=q['attributes'];u=array(j,d,at['TEXCOORD_0']);p=array(j,d,at['POSITION'])
   idx=array(j,d,q['indices']);f=idx.reshape(-1,3)
   a,b,c=u[f].transpose(1,0,2);s,t=b-a,c-a
   bad=np.abs(s[:,0]*t[:,1]-s[:,1]*t[:,0])<1e-12
   if not bad.any():continue
   total+=int(bad.sum());tri=f[bad].copy()
   # Place edge along U, keeping the exact physical aspect ratio in a local chart.
   x,y,z=p[tri].astype(float).transpose(1,0,2)
   e=y-x;w=np.linalg.norm(e,axis=1);e/=w[:,None]
   h=np.linalg.norm(np.cross(e,z-x),axis=1);assert h.min()>0
   charts=np.zeros((len(x),3,2));charts[:,1,0]=w;charts[:,2,0]=(e*(z-x)).sum(1);charts[:,2,1]=h
   charts=charts*2+u[tri].mean(1)[:,None,:]
   assert len(p)+tri.size<=np.iinfo(idx.dtype).max
   for k,i in list(at.items()):
    v=array(j,d,i);extra=charts.reshape(-1,2).astype(v.dtype) if k=='TEXCOORD_0' else v[tri.ravel()]
    at[k]=store(j,d,i,np.vstack([v,extra]))
   f[bad]=np.arange(len(p),len(p)+tri.size).reshape(-1,3)
   q['indices']=store(j,d,q['indices'],idx)
 if total:write(path,j,d)
 return total
if __name__=='__main__':
 for f in sys.argv[1:]:print(f,unfold(Path(f)))
