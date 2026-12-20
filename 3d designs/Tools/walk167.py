"""Run Blender from scratch containing uv164.glb, ANM_007_Dog.glb and dog167.json.
Add -- wide for landscape. Add full after -- to save a 1080p scene without rendering."""
import bpy as b,math,json,sys,hashlib
from mathutils import Vector
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.render.engine='CYCLES';s.render.fps=60;s.cycles.samples=16;s.cycles.use_denoising=False
wide='wide' in sys.argv;tag='wide' if wide else 'tall'
s.render.resolution_x,s.render.resolution_y=(1920,1080) if wide else (1080,1920)
s.render.resolution_percentage=100 if 'full' in sys.argv else 25
s.frame_start=1;s.frame_end=144
s.world=b.data.worlds.new('Studio');s.world.color=(.36,.42,.51)
def aim(obj,t):obj.rotation_euler=(Vector(t)-obj.location).to_track_quat('-Z','Y').to_euler()
def linear(obj):
 for fc in obj.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
def actor(file,start,speed,sha):
 path=Path(file);assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
 old=set(s.objects);actions=set(b.data.actions)
 b.ops.import_scene.gltf(filepath=str(path.resolve()))
 added=set(s.objects)-old
 arm=next(o for o in added if o.type=='ARMATURE')
 for tr in arm.animation_data.nla_tracks:tr.mute=True
 walk=next(a for a in set(b.data.actions)-actions if a.name.startswith('Walk'))
 arm.animation_data.action=walk
 for fc in walk.fcurves:
  fc.modifiers.new('CYCLES')
 root=b.data.objects.new(path.stem+' travel',None);s.collection.objects.link(root)
 for o in added:
  if o.name.startswith('Icosphere'):o.hide_render=True
  if not o.parent:o.parent=root
 for frame in (0,145):
  root.location=Vector(start)+Vector((0,-speed*frame/60,0));root.keyframe_insert('location',frame=frame)
 linear(root)
 return root
h=actor('uv164.glb',(-.31,.67,0),.810,'193b69fe347f80a1f69c7135c4573e8b4af66ef5451bf49923b7ea180748f4d3')
dog=actor('ANM_007_Dog.glb',(.38,-.05,0),json.loads(Path('dog167.json').read_text())['speed_m_s'],'1eada14cb20725a7a83d3eef3c6b23bcf0f54e8be92ebd2994a32332790ef8e6')
b.ops.mesh.primitive_plane_add(size=100)
floor=b.context.object;mat=b.data.materials.new('Slate tiles');mat.use_nodes=True;floor.data.materials.append(mat)
bs=mat.node_tree.nodes['Principled BSDF'];checker=mat.node_tree.nodes.new('ShaderNodeTexChecker')
checker.inputs[1].default_value=(.105,.16,.19,1);checker.inputs[2].default_value=(.135,.20,.23,1);checker.inputs[3].default_value=200
mat.node_tree.links.new(checker.outputs[0],bs.inputs[0])
for pos,power,size in [((-2,-3,4),350,3),((2,2,3),400,2),((2,-2,2),80,2)]:
 b.ops.object.light_add(type='AREA',location=pos);l=b.context.object;l.data.energy=power;l.data.size=size;aim(l,(0,0,.8))
b.ops.object.camera_add();cam=s.camera=b.context.object;cam.data.lens=48
for frame in range(0,146,5):
 t=frame/60;theta=.17+.83*t/2.4
 target=Vector((0,.31-.56*t,.83));dist=5.55 if wide else 4.50
 cam.location=target+Vector((dist*math.sin(theta),-dist*math.cos(theta),.6+.35*math.cos(math.pi*t/2.4)))
 aim(cam,target);cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
linear(cam);s.frame_set(1)
s.render.image_settings.file_format='PNG'
if 'full' in sys.argv:
 s.cycles.samples=128;s.render.filepath='//frames/'+tag+'_';b.ops.file.pack_all();b.ops.wm.save_as_mainfile(filepath=str(Path(tag+'.blend').resolve()))
else:
 if "motion" in sys.argv:
  s.cycles.samples=6;Path("motion").mkdir(exist_ok=True)
 for k in (range(1,145) if "motion" in sys.argv else (1,48,96,144)):
  s.frame_set(k);s.render.filepath=str(Path(('motion/' if 'motion' in sys.argv else '')+tag+'%03d.png'%k).resolve());b.ops.render.render(write_still=True)
