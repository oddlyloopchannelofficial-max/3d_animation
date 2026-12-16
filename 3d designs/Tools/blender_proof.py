"""Offline blocking check, including rigged actors, without ModernGL."""
import sys,math,json,bpy
from mathutils import Vector
from pathlib import Path
from math import pi
D=json.loads(Path('../stage.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.fps=60;s.render.engine='CYCLES'
s.cycles.samples=12;s.cycles.max_bounces=2;s.cycles.use_denoising=False
s.render.resolution_x=360;s.render.resolution_y=640;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Morning');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.57,.78,1,1)
def xyz(p):return (p[0],-p[2],p[1])
def add(key):
 before=set(s.objects);act=set(bpy.data.actions)
 bpy.ops.import_scene.gltf(filepath=str(Path(D['lookup'][key]).resolve()))
 roots=[o for o in set(s.objects)-before if not o.parent and o.type in ['MESH','ARMATURE','EMPTY'] and not o.hide_render and o.name!='Icosphere']
 assert roots,key
 return roots,{a.name.split('_')[0]:a for a in set(bpy.data.actions)-act}
def place(roots,p,yaw,scale=1):
 for o in roots:o.location=xyz(p);o.rotation_mode="XYZ";o.rotation_euler=(0,0,yaw);o.scale=(scale,)*3
for key,x,y,z,scale,angle in D['layout']:place(add(key)[0],(x,y,z),angle,scale)
for w,d,x,y,z,col in [(180,180,0,-.035,0,(.24,.32,.092,1)),(3.18,60,0,-.003,0,(.55,.39,.18,1)),(160,6.82,0,0,16.5,(.105,.126,.143,1))]:
 bpy.ops.mesh.primitive_plane_add(size=1,location=xyz((x,y,z)));o=bpy.context.object;o.scale=(w,d,1)
 mat=bpy.data.materials.new('ground');mat.diffuse_color=col;o.data.materials.append(mat)
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=3.1;sun.data.color=(1,.83,.64);sun.data.angle=.12;sun.rotation_euler=Vector((-.63,.28,-.68)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.sensor_fit='VERTICAL';cam.data.angle=math.radians(51);cam.data.clip_start=.024;cam.data.clip_end=500
actors=[add(a[0]) for a in D['frames'][0][1]]
out=Path('Previews')
for f in map(int,sys.argv[sys.argv.index('--')+1:]):
 (pos,aim),cast=D['frames'][f];cam.location=xyz(pos);cam.rotation_euler=(Vector(xyz(aim))-cam.location).to_track_quat('-Z','Y').to_euler()
 for (roots,clips),(key,clip,t,p,yaw) in zip(actors,cast):
  place(roots,p,yaw)
  for o in roots:
   if o.type!='ARMATURE':continue
   a=clips[clip];ad=o.animation_data_create();ad.use_nla=True;ad.action=None
   for track in list(ad.nla_tracks):ad.nla_tracks.remove(track)
   tr=ad.nla_tracks.new();st=tr.strips.new('play',0,a);st.use_animated_time=True;st.strip_time=(60*t)%a.frame_range[1]
 s.frame_set(0);s.render.filepath=str((out/f'Stage_{f:04}.jpg').resolve());s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=93
 bpy.ops.render.render(write_still=True)
