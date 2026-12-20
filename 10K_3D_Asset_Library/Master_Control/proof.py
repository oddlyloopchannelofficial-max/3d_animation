import bpy,sys,json,math
from mathutils import Vector
from pathlib import Path
base,index,dest=map(Path,sys.argv[sys.argv.index('--')+1:])
dest.mkdir(exist_ok=True,parents=True)
for a in json.loads(index.read_text()):
 p=base/a.get('repo','')/a.get('path',a.get('primary_repository_path',''))
 if p.suffix not in ('.glb','.gltf'):continue
 key=a.get('id',a.get('asset_id'))
 out=dest/(key+'.jpg')
 if out.exists():continue
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(p))
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=3;s.cycles.max_bounces=2;s.cycles.use_denoising=False
 s.render.resolution_x=320;s.render.resolution_y=360;s.render.resolution_percentage=100
 s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=90
 s.world=bpy.data.worlds.new('Slate');s.world.color=(.16,.19,.24)
 pts=[o.matrix_world@Vector(c) for o in s.objects if o.type=='MESH' for c in o.bound_box]
 lo=Vector(map(min,zip(*pts)));hi=Vector(map(max,zip(*pts)));ctr=(lo+hi)/2
 bpy.ops.object.camera_add();cam=s.camera=bpy.context.object;cam.data.type='ORTHO'
 cam.location=ctr+Vector((.38,-1,.22))*max(hi-lo)*3
 cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
 bpy.context.view_layer.update()
 corners=[cam.matrix_world.inverted()@q for q in pts]
 cam.data.ortho_scale=max(max(abs(v.x)*1.125,abs(v.y)) for v in corners)*2.12
 for pos,power,color in [((-3,-4,5),3.2,(1,.85,.69)),((2,3,3),4,(.75,.85,1)),((4,-3,1),1,(.78,.88,1))]:
  bpy.ops.object.light_add(type='SUN');l=bpy.context.object;l.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.color=color;l.data.angle=.5
 s.render.filepath=str(out);bpy.ops.render.render(write_still=True)
