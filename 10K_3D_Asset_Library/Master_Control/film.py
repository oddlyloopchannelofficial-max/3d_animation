import bpy,sys,math
from mathutils import Vector
from pathlib import Path
root,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(exist_ok=True,parents=True)
for j,path in enumerate(sorted(root.glob('*.blend'))):
 bpy.ops.wm.open_mainfile(filepath=str(path))
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=3;s.cycles.max_bounces=1;s.cycles.use_denoising=False
 s.render.resolution_x=270;s.render.resolution_y=480;s.render.resolution_percentage=100
 s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=92
 s.world=bpy.data.worlds.new('Slate');s.world.color=(.11,.145,.18)
 o=next(o for o in s.objects if o.type=='MESH')
 pts=[o.matrix_world@Vector(v) for v in o.bound_box]
 lo=Vector(map(min,zip(*pts)));hi=Vector(map(max,zip(*pts)));h=hi.z-lo.z;ctr=(lo+hi)/2;ctr.z+=h*.16
 bpy.ops.object.camera_add();cam=s.camera=bpy.context.object;cam.data.lens=67
 for pos,power,color in [((-3,-4,5),3.4,(1,.85,.69)),((2,3,3),5,(.75,.85,1)),((4,-3,1),1,(.78,.88,1))]:
  bpy.ops.object.light_add(type='SUN');l=bpy.context.object;l.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.color=color;l.data.angle=.5
 for i in range(32):
  s.frame_set(49+4*i);t=i/31;theta=.32*math.cos(math.pi*t)
  cam.location=ctr+Vector((math.sin(theta),-math.cos(theta),.08))*h*(1.45-.12*t)
  cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
  s.render.filepath=str(out/('%04d.jpg'%(32*j+i)));bpy.ops.render.render(write_still=True)
