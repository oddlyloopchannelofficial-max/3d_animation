"""Blender 4.3.2. Run in scratch with human169.glb. Portrait or landscape using -- wide."""
import bpy as b,sys,math
from mathutils import Vector
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.render.fps=60
b.ops.import_scene.gltf(filepath=str(Path('human169.glb').resolve()))
arm=next(o for o in s.objects if o.type=='ARMATURE')
for o in s.objects:
 if o.type=='MESH' and not o.name.startswith('Mesh_'):o.hide_render=True
for tr in arm.animation_data.nla_tracks:tr.mute=True
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False
s.render.resolution_percentage=100
s.render.resolution_x,s.render.resolution_y=(512,288) if 'wide' in sys.argv else (288,512)
s.world=b.data.worlds.new('Neutral');s.world.color=(.35,.38,.42)
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
for loc,pow,size in [((-2.4,-2.6,3),185,2.5),((2,1.6,2.6),210,2),((1,-2,1),60,1.7)]:
 b.ops.object.light_add(type='AREA',location=loc);l=b.context.object;l.data.energy=pow;l.data.size=size;aim(l,(0,0,.9))
b.ops.object.camera_add();cam=s.camera=b.context.object;cam.data.lens=70
s.render.image_settings.file_format='PNG'
for i,(name,f,angle,z,depth,dist) in enumerate([('SitStand',.50,3.05,.59,.40,1.32),('SitStand',.50,1.35,.59,.34,1.50),('Walk',.79,.72,1.24,0,1.48),('Bend',.5,-1.75,.83,.02,1.95)]):
 arm.animation_data.action=b.data.actions[name+'_Armature']
 k=f*arm.animation_data.action.frame_range[1];s.frame_set(int(k),subframe=k-int(k))
 t=Vector((0,depth,z));cam.location=t+Vector((math.sin(angle),-math.cos(angle),.13))*dist;aim(cam,t)
 s.render.filepath=str(Path('after%d.png'%i).resolve());b.ops.render.render(write_still=True)
