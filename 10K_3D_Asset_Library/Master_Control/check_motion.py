import bpy,sys,json,numpy as np
from pathlib import Path
folder,out=map(Path,sys.argv[sys.argv.index('--')+1:])
records={}
for path in sorted(folder.glob('*.blend')):
 bpy.ops.wm.open_mainfile(filepath=str(path))
 scene=bpy.context.scene
 mesh=next(o for o in scene.objects if o.type=='MESH')
 rig=mesh.modifiers['Portrait weights'].object
 assert [p.name for p in rig.pose.bones]==['Base','Spine','Head']
 assert rig.pose.bones['Head'].parent.name=='Spine' and rig.pose.bones['Spine'].parent.name=='Base'
 err=max(abs(1-sum(g.weight for g in v.groups)) for v in mesh.data.vertices)
 assert err<1e-6
 def points():
  v=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
  p=np.empty(len(v)*3,'f');v.foreach_get('co',p);return p.reshape((-1,3))
 scene.frame_set(1);start=prev=points();z=start[:,2];feet=z<z.min()+.1*np.ptp(z)
 edges=np.empty(len(mesh.data.edges)*2,'i');mesh.data.edges.foreach_get('vertices',edges);i,j=edges.reshape((-1,2)).T
 def lengths(p):return np.linalg.norm(p[i]-p[j],axis=1)
 rest=lengths(start);valid=rest>.0001
 slip=step=strain=0.
 for n in range(2,242):
  scene.frame_set(n);p=points();assert np.isfinite(p).all()
  slip=max(slip,float(np.linalg.norm(p[feet]-start[feet],axis=1).max()))
  step=max(step,float(np.linalg.norm(p-prev,axis=1).max()))
  strain=max(strain,float(np.abs(lengths(p)[valid]/rest[valid]-1).max()));prev=p
 closure=float(np.max(np.abs(p-start)))
 assert closure<1e-5 and slip<1e-5 and step>0
 records[path.stem]=dict(frames=241,weight_error=err,max_foot_drift=slip,max_frame_step=step,max_edge_strain=strain,loop_error=closure)
assert len(records)==4
out.write_text(json.dumps(records,indent=2))
