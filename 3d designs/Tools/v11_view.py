import bpy as b,sys,glob,os
from mathutils import Vector
for pattern in sys.argv[sys.argv.index('--')+1:]:
 for p in sorted(glob.glob(pattern)):
  dest=os.path.abspath('out10/'+os.path.basename(p)+'.jpg')
  if os.path.exists(dest):continue
  b.ops.wm.read_factory_settings(use_empty=True)
  b.ops.import_scene.gltf(filepath=os.path.abspath(p))
  s=b.context.scene
  deps=b.context.evaluated_depsgraph_get()
  pts=[]
  for obj in s.objects:
   if obj.type!='MESH':continue
   if any(o.type=='ARMATURE' for o in s.objects) and not any(m.type=='ARMATURE' for m in obj.modifiers):continue
   ev=obj.evaluated_get(deps)
   pts.extend(ev.matrix_world@v.co for v in ev.data.vertices)
  assert pts
  lo=Vector(map(min,zip(*pts)));hi=Vector(map(max,zip(*pts)));center=(hi+lo)*.5
  scale=max(hi-lo)
  b.ops.object.camera_add(location=center+Vector((1,-2,1.04))*scale)
  cam=s.camera=b.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
  cam.data.type='ORTHO';cam.data.ortho_scale=scale*1.55;cam.data.clip_start=.001;cam.data.clip_end=scale*10
  s.world=b.data.worlds.new('Studio');s.world.color=(.48,.51,.57)
  b.ops.object.light_add(type='SUN');sun=b.context.object;sun.data.energy=3;sun.rotation_euler=(.65,-.45,-.28);sun.data.angle=.26
  b.ops.mesh.primitive_plane_add(size=scale*30,location=(0,0,lo.z-.001*scale))
  s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=False;s.cycles.max_bounces=2
  s.render.resolution_x=360;s.render.resolution_y=300;s.render.resolution_percentage=100
  s.render.image_settings.file_format='JPEG';s.render.filepath=dest
  b.ops.render.render(write_still=True)
