"""Report per-file triangle integrity and UV degeneracy, without inferring overlap intent."""
from v11_cloth import load,array,Path,np,json,sys
def audit(path):
 j,d=load(path)
 rows=[]
 for m in j['meshes']:
  for q in m['primitives']:
   f=array(j,d,q['indices']).reshape(-1,3)
   p,u,n=[array(j,d,q['attributes'][k]) for k in ('POSITION','TEXCOORD_0','NORMAL')]
   assert all(np.isfinite(x).all() for x in (p,u,n))
   a,b,c=p[f].transpose(1,0,2)
   x,y,z=u[f].transpose(1,0,2)
   s,t=y-x,z-x
   edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
   counts=np.unique(edges,axis=0,return_counts=True)[1]
   rows.append(dict(material=q['material'],zero_area=int(sum(np.linalg.norm(np.cross(b-a,c-a),axis=1)==0)),boundary=int(sum(counts==1)),nonmanifold_gt2=int(sum(counts>2)),collapsed_uv=int(sum(abs(s[:,0]*t[:,1]-s[:,1]*t[:,0])<1e-12)),invalid_normal=int(sum(abs(np.linalg.norm(n,axis=1)-1)>.01))))
 return rows
if __name__=='__main__':print(json.dumps({Path(p).stem:audit(Path(p)) for p in sys.argv[1:]}))
