"""Estimate tower inclination by regressing robust cross-section midpoints on height."""
import bpy,numpy as np,sys,json,hashlib
from pathlib import Path
p=Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(p))
v=np.array([tuple(o.matrix_world@x.co) for o in bpy.context.scene.objects if o.type=='MESH' for x in o.data.vertices])
h=np.ptp(v[:,2]);z=(v[:,2]-v[:,2].min())/h
out=[]
for low,high in [(.1,.85),(.15,.83),(.2,.8)]:
 edges=np.linspace(low,high,16);pts=[]
 for a,b in zip(edges,edges[1:]):
  x=v[(z>=a)&(z<b)]
  if len(x)>30:pts.append([x[:,2].mean(),*np.percentile(x[:,:2],[2,98],axis=0).mean(axis=0)])
 assert len(pts)>=8
 m=np.array(pts);s=np.polyfit(m[:,0],m[:,1:],1)[0]
 out.append(dict(interval=[low,high],sections=len(m),estimated_degrees=float(np.degrees(np.arctan(np.linalg.norm(s))))))
print('MEASURED',json.dumps(dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),results=out,approved=False)))
