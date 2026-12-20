"""Build restrained upper-body animation for selected standing meshes in Blender."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
lib,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(exist_ok=True,parents=True)
for a in json.loads((lib/'asset_index.json').read_text()):
 key=a['asset_id']
 split={'V21-MINT-INDIAN-MAHARAJA-KING':.746,'V21-MINT-INDIAN-MAHARANI-QUEEN':.817,'V20-MINT-SOUTH-INDIAN-MAN-IN-DHOTI':.835,'V20-MINT-INDIAN-FARMER-CHARACTER':.799}.get(key)
 if not split:continue
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(lib/a['primary_repository_path']))
 s=bpy.context.scene;s.render.fps=60;s.frame_end=240
 obj=next(o for o in s.objects if o.type=='MESH')
 obj.data.transform(obj.matrix_world);obj.matrix_world.identity()
 v=np.array([p.co[:] for p in obj.data.vertices]);bot=v[:,2].min();height=np.ptp(v[:,2])
 z=(v[:,2]-bot)/height
 cx,cy=np.median(v[z>split,:2],axis=0)
 bpy.ops.object.armature_add(enter_editmode=True)
 rig=bpy.context.object;rig.name='Portrait';bones=rig.data.edit_bones
 for k,(name,l,h) in enumerate([('Base',0,.5),('Spine',.5,split),('Head',split,1)]):
  b=bones[0] if not k else bones.new(name);b.name=name
  b.head=(cx,cy,bot+height*l);b.tail=(cx,cy,bot+height*h)
  if k:b.parent=bones[k-1];b.use_connect=True
 bpy.ops.object.mode_set(mode='OBJECT')
 def ramp(t):
  u=np.clip(t,0,1);return u*u*(3-2*u)
 upper=ramp((z-.42)/.23);head=ramp((z-split+.062)/.124)*ramp((.176-np.abs(v[:,0]-cx)/height)/.119)
 farmer='FARMER' in key
 if farmer:
  head=ramp((z-split+.035)/.07)*ramp((.165-np.abs(v[:,0]-cx)/height)/.075)
 for name,weights in [('Base',1-upper),('Spine',upper-head),('Head',head)]:
  group=obj.vertex_groups.new(name=name)
  for i in np.flatnonzero(weights>0):group.add([int(i)],float(weights[i]),'REPLACE')
 mod=obj.modifiers.new('Portrait weights','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
 for frame,turn,nod,lean in [(1,0,0,0),(45,-3,1,.6),(88,5,0,0),(113,5,3,1),(139,4,0,.3),(185,-2,-1,.7),(241,0,0,0)]:
  if farmer:
   turn*=.43;nod*=.43
  for name,angles in [('Spine',(lean,turn*.18,0)),('Head',(nod,turn,0))]:
   p=rig.pose.bones[name];p.rotation_mode='XYZ';p.rotation_euler=tuple(map(math.radians,angles));p.keyframe_insert('rotation_euler',frame=frame)
 evidence=[]
 for frame in range(1,242,5):
  s.frame_set(frame);mesh=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
  w=np.array([p.co[:] for p in mesh.vertices]);dist=np.linalg.norm(w-v,axis=1)
  assert np.isfinite(w).all() and dist[z<.4].max()<1e-5
  evidence.append([frame,float(dist.max())])
 assert max(i[1] for i in evidence)>.003
 (out/(key+'.json')).write_text(json.dumps(evidence))
 s.frame_set(1)
 bpy.ops.wm.save_as_mainfile(filepath=str(out/(key+'.blend')),compress=True)
