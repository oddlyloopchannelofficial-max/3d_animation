import bpy,sys
from mathutils import Vector
from pathlib import Path
src,folder=map(Path,sys.argv[sys.argv.index('--')+1:]);folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(src))
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=3;s.cycles.max_bounces=2;s.cycles.use_denoising=False
s.render.resolution_x=360;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=92
s.world=bpy.data.worlds.new('Slate');s.world.color=(.12,.165,.22)
bpy.ops.object.camera_add();cam=s.camera=bpy.context.object;cam.data.lens=60
for pos,power,color in [((-3,-4,5),3.1,(1,.85,.69)),((2,3,3),4,(.75,.85,1)),((4,-3,1),1,(.78,.88,1))]:
 bpy.ops.object.light_add(type='SUN');l=bpy.context.object;l.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.color=color;l.data.angle=.5
cam.location=Vector((.7,-3.44,1.15));cam.rotation_euler=(Vector((0,0,.86))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.filepath=str(folder/'frame_')
s.render.use_overwrite=False
bpy.ops.render.render(animation=True)
