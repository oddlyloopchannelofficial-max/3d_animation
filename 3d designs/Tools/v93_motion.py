"""Sample evaluated skin deformation across a cycle, without video output."""
import bpy as b,glob,sys,os,numpy as np,json
from pathlib import Path
out={}
for f in sorted(glob.glob(sys.argv[-1]+'/*.glb')):
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.import_scene.gltf(filepath=os.path.abspath(f))
 S=b.context.scene;rig=next(o for o in S.objects if o.type=='ARMATURE');o=next(o for o in S.objects if o.type=='MESH')
 rig.animation_data_create();rig.animation_data.use_nla=False
 stats=out[Path(f).stem]={}
 for action in b.data.actions:
  rig.animation_data.action=action
  frames=[]
  for t in np.linspace(*action.frame_range,17):
   S.frame_set(int(t),subframe=t-int(t));b.context.view_layer.update()
   mesh=o.evaluated_get(b.context.evaluated_depsgraph_get())
   v=np.empty(len(mesh.data.vertices)*3,np.float32);mesh.data.vertices.foreach_get('co',v)
   v=v.reshape(-1,3)@np.asarray(mesh.matrix_world)[:3,:3].T+np.asarray(mesh.matrix_world)[:3,3]
   assert np.isfinite(v).all();frames.append(v)
  a=np.stack(frames)
  stats[action.name]=dict(samples=len(a),min_z=float(a[:,:,2].min()),max_floor=float(a[:,:,2].min(axis=1).max()),loop_error=float(np.linalg.norm(a[-1]-a[0],axis=1).max()),max_travel=float(np.linalg.norm(a-a[0],axis=2).max()))
  assert stats[action.name]['loop_error']<.0001 and stats[action.name]['max_travel']>.00001
print(json.dumps(out))
Path(sys.argv[-1]+'.json').write_text(json.dumps(out,indent=2))
