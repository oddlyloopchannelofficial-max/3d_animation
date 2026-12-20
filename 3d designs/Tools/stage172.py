"""Run Blender from scratch containing human169.glb, dog171.glb and dog171.json.
Use -- save render for A or -- stageB save to build B without rendering."""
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
def actor(file,start,speed,sha,rate):
 path=Path(file);assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
 old=set(s.objects);actions=set(b.data.actions)
 b.ops.import_scene.gltf(filepath=str(path.resolve()))
 added=set(s.objects)-old
 arm=next(o for o in added if o.type=='ARMATURE')
 for tr in arm.animation_data.nla_tracks:tr.mute=True
 walk=next(a for a in set(b.data.actions)-actions if a.name.startswith('Walk'))
 arm.animation_data.action=walk
 for fc in walk.fcurves:
  for pt in fc.keyframe_points:
   pt.co.x/=rate;pt.handle_left.x/=rate;pt.handle_right.x/=rate
  fc.update()
  fc.modifiers.new('CYCLES')
 root=b.data.objects.new(path.stem+' travel',None);s.collection.objects.link(root)
 for o in added:
  if o.name.startswith('Icosphere'):o.hide_render=True
  if not o.parent:o.parent=root
 for frame in (0,601):
  root.location=Vector(start)+Vector((0,-speed*frame/60,0));root.keyframe_insert('location',frame=frame)
 linear(root)
 return root
import random,time
random.seed(21)
long='stageB' in sys.argv
s.frame_end=600 if long else 300
s.render.resolution_percentage=100 if long else 50
s.cycles.samples=4 if not long else 48
s.cycles.max_bounces=1;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
s.render.use_persistent_data=True
s.cycles.sample_clamp_indirect=2;s.cycles.use_adaptive_sampling=False
s.world.color=(.52,.62,.77)
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=.18
h=actor('human169.glb',(-.35,.62,0),.81*.88,'833d7251a3a633fbb8b9303dcce0032f71f365d613a08f356b356131a6353a65',.88)
dog=actor('dog171.glb',(.36,-.20,0),json.loads(Path('dog171.json').read_text())['speed_m_s']*1.44,'2d3fcc41c2c24de5b3834f3e3156290ecea644148e4c173fd985262b75f318ea',1.44)
for m in b.data.materials:
 if not m.use_nodes:continue
 bs=m.node_tree.nodes.get('Principled BSDF')
 if not bs:continue
 print('material',m.name)
 if any(x in m.name.lower() for x in ['mantle','chest','cloth','shirt','denim','trouser','cotton','twill']):
  bs.inputs['Sheen Weight'].default_value=.18
  bs.inputs['Sheen Roughness'].default_value=.72
 if 'complexion' in m.name.lower():bs.inputs['Specular IOR Level'].default_value=.26
def mat(name,c):
 m=b.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;bs=m.node_tree.nodes['Principled BSDF'];bs.inputs[0].default_value=(*c,1);bs.inputs['Roughness'].default_value=.77;return m
def box(pos,scale,m,bevel=0):
 b.ops.mesh.primitive_cube_add(size=1,location=pos);o=b.context.object;o.dimensions=scale;o.data.materials.append(m)
 if bevel:
  b.ops.object.transform_apply(location=False,rotation=False,scale=True)
  mod=o.modifiers.new('Edge','BEVEL');mod.width=bevel;mod.segments=2
 return o
def crown(pos,scale,m):
 b.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=pos);o=b.context.object;o.scale=scale;o.data.materials.append(m);b.ops.object.shade_smooth()
grass=mat('Meadow',(.085,.18,.059));cream=mat('Plaster',(.77,.61,.40));trim=mat('Trim',(.82,.74,.56));dark=mat('Window',(.045,.095,.105));bark=mat('Oak',(.125,.057,.018))
leaves=[mat('Canopy',c) for c in [(.047,.163,.058),(.095,.24,.053),(.18,.32,.077),(.027,.126,.074)]]
slabs=[mat('Sandstone',(v,v*.87,v*.72)) for v in [.45,.47,.49,.51]]
box((0,0,-.105),(120,120,.16),grass)
for k in range(-15,14):
 for x in (-.87,0,.87):box((x,k*.74,-.052),(.868,.738,.104),random.choice(slabs),.004)
for side in (-1,1):
 box((side*1.39,0,.04),(.17,22,.135),trim,.01)
 for k in range(-5,6):
  y=k*1.9
  box((side*6,y,2.4),(2,1.9,5),cream)
  box((side*4.97,y,1.71),(.1,1.17,2.54),dark)
  box((side*4.81,y+.88,2.16),(.37,.27,4.32),trim,.025)
  if side==-1 or k>0:
   x=side*random.uniform(2.4,3.3)
   box((x,y,1.25),(.16,.18,2.5),bark,.04)
   for _ in range(5):crown((x+random.uniform(-.6,.6),y+random.uniform(-.55,.55),random.uniform(2.3,3.25)),(.95,.85,.88),random.choice(leaves))
  for i in range(4 if side<0 or k>0 else 0):crown((side*1.95,y+i*.48,.18),(.44,.45,random.uniform(.29,.48)),random.choice(leaves))
box((0,8.3,2.7),(13,2,5.5),cream)
for x in range(-5,6,2):
 box((x,7.26,1.55),(1.24,.18,3.1),dark);box((x+.96,7.02,2.12),(.22,.5,4.24),trim,.025)
box((0,7,3.21),(12,.58,.23),trim,.03)
b.ops.object.light_add(type='SUN',location=(4,1,6));sun=b.context.object;aim(sun,(0,0,0));sun.data.energy=3.2;sun.data.angle=.115;sun.data.color=(1,.82,.62)
b.ops.object.light_add(type='AREA',location=(.6,-4,4));fill=b.context.object;aim(fill,(0,-1,.9));fill.data.energy=195;fill.data.size=5
b.ops.object.camera_add();cam=s.camera=b.context.object;cam.data.lens=49
for f in range(0,s.frame_end+1,3):
 t=f/60;progress=f/s.frame_end;theta=.18+1.0*(.5-.5*math.cos(progress*math.pi))
 target=Vector((0,.21-.581*t,.82));dist=(4.20+.32*math.cos(progress*6.28)) if not long else 5.6
 cam.location=target+Vector((dist*math.sin(theta),-dist*math.cos(theta),.48+.28*math.cos(progress*math.pi)))
 aim(cam,target);cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
linear(cam);s.frame_set(1);s.render.image_settings.file_format='PNG';s.render.image_settings.compression=12
folder=Path('stageB' if long else 'stageA');folder.mkdir(exist_ok=True)
s.render.filepath='//'+str(folder)+'/';b.ops.file.pack_all()
if 'save' in sys.argv:b.ops.wm.save_as_mainfile(filepath=str(folder.resolve())+'.blend',compress=True)
if 'render' in sys.argv or 'test' in sys.argv:
 start=time.time()
 for i in ([1,150,300] if 'test' in sys.argv else range(1,s.frame_end+1)):
  s.frame_set(i);p=folder/('%04d.png'%i)
  if p.exists():continue
  s.render.filepath=str(p.resolve());b.ops.render.render(write_still=True)
  print('TIME',i,time.time()-start,flush=True)
