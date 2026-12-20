"""Render five poses per action of each skinned GLB in isolated scratch using Blender 4.3."""
import bpy as b,math,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
def vertices(o):
 obj=o.evaluated_get(b.context.evaluated_depsgraph_get());a=np.empty(len(obj.data.vertices)*3,'f');obj.data.vertices.foreach_get('co',a)
 return a.reshape(-1,3)@np.array(obj.matrix_world)[:3,:3].T+np.array(obj.matrix_world)[:3,3]
report={}
for path in sorted(Path('.').glob('*.glb')):
 b.ops.wm.read_factory_settings(use_empty=True);s=b.context.scene;s.render.fps=60
 b.ops.import_scene.gltf(filepath=str(path.resolve()))
 arm=next(o for o in s.objects if o.type=='ARMATURE')
 obj=max((o for o in s.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
 for o in s.objects:
  if o.type=='MESH' and o!=obj:o.hide_render=True
 for track in arm.animation_data.nla_tracks:track.mute=True
 s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=False
 s.render.resolution_x=260;s.render.resolution_y=178;s.render.resolution_percentage=100
 s.world=b.data.worlds.new('Sky');s.world.color=(.45,.50,.56)
 b.ops.object.camera_add();cam=s.camera=b.context.object;cam.data.type='ORTHO'
 for angle,power in [((.45,-.6,-.4),2.6),((-.9,.4,1.6),1.5)]:
  b.ops.object.light_add(type='SUN');l=b.context.object;l.rotation_euler=angle;l.data.energy=power;l.data.angle=.45
 r=report[path.stem]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bones':len(arm.data.bones),'actions':{}}
 for a in sorted(b.data.actions,key=lambda x:x.name):
  arm.animation_data.action=a;name=a.name.split('_')[0];poses=[]
  for t in np.linspace(*a.frame_range,17):
   s.frame_set(int(t),subframe=t-int(t));poses.append(vertices(obj))
  V=np.array(poses);lo=V.min((0,1));hi=V.max((0,1));mid=(lo+hi)*.5
  delta=V-V[0];local=delta-delta.mean(1,keepdims=True)
  r['actions'][name]=dict(duration_s=float(a.frame_range[1]/60),bounds_m=[lo.tolist(),hi.tolist()],loop_gap_m=float(np.linalg.norm(delta[-1],axis=1).max()),max_motion_after_centroid_m=float(np.linalg.norm(local,axis=2).max()),min_z_m=V[:,:,2].min(1).round(5).tolist())
  direction=Vector((.22,-.62,1)) if 'Eagle' in path.name else Vector((1,-.35,.24))
  cam.location=Vector(mid)+direction.normalized()*max(hi-lo)*2;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
  coords=(V.reshape(-1,3)-mid)@np.array(cam.rotation_euler.to_matrix())
  cam.data.ortho_scale=max(abs(coords[:,0]).max(),abs(coords[:,1]).max()*260/178)*2.18
  for i,k in enumerate([0,3,7,10,14]):
   t=a.frame_range[1]*k/16;s.frame_set(int(t),subframe=t-int(t));s.render.image_settings.file_format='JPEG';s.render.filepath=str(path.resolve().with_name(path.stem+'_'+name+str(i)+'.jpg'));b.ops.render.render(write_still=True)
 Path('fauna166.json').write_text(json.dumps(report,indent=2))
