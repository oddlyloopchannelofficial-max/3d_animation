"""Profile-aware UVs and chamfers for the indexed Machines series. Dimensions in metres."""
from v13_seams import *
def revision(src,dst):
 j,d=load(src);k,l=divmod(int(src.name[4:7])-1,5);rows=[]
 for q in j['meshes'][0]['primitives']:
  a=q['attributes'];p=array(j,d,a['POSITION']);uv=array(j,d,a['TEXCOORD_0']);n=array(j,d,a['NORMAL']);m=q['material']
  faces=array(j,d,q['indices']).reshape(-1,3);offset=0
  if 'WEIGHTS_0' in a:
   assert np.allclose(array(j,d,a['WEIGHTS_0']).sum(1),1) and array(j,d,a['JOINTS_0']).max()==0
  if k==4:
   width=len(p)//13;assert width*13==len(p)
   grid=p.reshape(13,width,3);end=grid.mean(0)
   # Ground both spring seats without altering middle coils.
   y=grid[:,:,1];lo,hi=y.min(),y.max();y[:]=np.clip(y,lo+.0012,hi-.0012)
   uv[:,0]=np.tile(np.linspace(0,4+2*l,width),13);uv[:,1]=np.repeat(np.linspace(0,1,13),width)
   # Separate flat cut faces preserve the sharp edge against the curved wire.
   caps=[];cn=[];cu=[];extra=[]
   for side,adj in [(0,1),(-1,-2)]:
    ring=grid[:-1,side].copy();center=ring.mean(0)
    direction=center-grid[:-1,adj].mean(0)
    axis=np.cross(ring[0]-center,ring[1]-center)
    if axis@direction<0:ring=ring[::-1];axis=-axis
    axis/=np.linalg.norm(axis)
    offset=len(p)+len(caps);caps.extend([center,*ring]);cn.extend([axis]*13)
    t=np.arange(12)*np.pi/6;cu.extend([[.5,.5],*np.c_[.5+.45*np.cos(t),.5+.45*np.sin(t)]])
    for i in range(12):extra.append([offset,offset+1+i,offset+1+(i+1)%12])
   p=np.vstack([p,caps]).astype('<f4');n=np.vstack([n,cn]).astype('<f4');uv=np.vstack([uv,cu]).astype('<f4')
   faces=np.vstack([faces,extra]).astype(faces.dtype)
   q['indices']=store(j,d,q['indices'],faces.reshape(-1,1))
   rows.append(dict(ground_seats_mm=1.2,cut_faces=2))
  else:
   while offset+585<=len(p):
    w=65;count=9
    if offset==0 and k==0 and m==0:w=[12,18,24,32,40][l]*12+1;count=7
    if offset==0 and k==2 and m==2:count=len(p)//65
    sl=slice(offset,offset+w*count)
    if len(uv[sl])!=w*count or not np.allclose(uv[sl,0].reshape(count,w),np.linspace(0,1,w),atol=1e-6):break
    g=p[sl].reshape(count,w,3)
    if k==0 and m==0:
     # Shaft insert reaches 24 mm. Remove radial overlap at the bore.
     g[[0,1,-1],:,0:3:2]*=.024/.019
    elif k==2 and m==2:
     g[[0,1,-1],:,0:3:2]*=.032/.015
    else:
     assert count==9
     # Narrow the chamfer on thin seal lips, widen it on steel and iron rims.
     factor={0:1.16,1:1.08,2:1.12,3:1.1,4:.84}[m]
     for i,b in [(0,1),(2,3),(4,5),(6,7)]:
      flat,slope=(i,b) if i in (0,4) else (b,i)
      g[flat,:,::2]+=(factor-1)*(g[flat,:,::2]-g[slope,:,::2])
      g[slope,:,1]+=(factor-1)*(g[slope,:,1]-g[flat,:,1])
     g[-1]=g[0]
    lengths=np.linalg.norm(np.diff(g,axis=0),axis=2).mean(1)
    assert lengths.min()>1e-8
    uv[sl,1]=np.repeat(np.r_[0,np.cumsum(lengths)]/lengths.sum(),w)
    rows.append(dict(material=m,profile_rows=count,segments=w-1))
    offset+=w*count
  if offset or k==4:
   v0,v1,v2=p[faces].transpose(1,0,2);fn=np.cross(v1-v0,v2-v0)
   out=np.zeros_like(p)
   for col in faces.T:np.add.at(out,col,fn)
   lens=np.linalg.norm(out,axis=1);ok=lens>1e-12
   out[ok]/=lens[ok,None];out[(out*n).sum(1)<0]*=-1
   n[ok]=out[ok]*.4+n[ok]*.6;n/=np.linalg.norm(n,axis=1,keepdims=True)
   for key,x in [('POSITION',p),('NORMAL',n),('TEXCOORD_0',uv)]:a[key]=store(j,d,a[key],x)
 assert rows
 dst.parent.mkdir(exist_ok=True);write(dst,j,d)
 print(json.dumps(dict(id=src.stem,geometry_changes=rows,clips=[c['name'] for c in j.get('animations',[])],original_buffer_preserved=True)))
