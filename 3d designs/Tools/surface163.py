import struct
"""Run blender -b -t 4 -P surface163.py in a scratch folder with MAT_NNN.zip copies."""
import bpy as b, math,zipfile,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
def aim(o):o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
for z in sorted(Path('.').glob('MAT_???.zip')):
 if z.with_suffix(".json").exists():continue
 b.ops.wm.read_factory_settings(use_empty=True)
 s=b.context.scene;s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=False
 s.render.resolution_x=384;s.render.resolution_y=192;s.render.resolution_percentage=100
 s.world=b.data.worlds.new('studio');s.world.color=(.22,)*3
 b.ops.object.camera_add(location=(0,-6,0));s.camera=b.context.object;aim(s.camera);s.camera.data.type='ORTHO';s.camera.data.ortho_scale=4.35
 for loc,power,size in [((-3,-4,4),600,3),((4,-1,2),300,1.4)]:
  b.ops.object.light_add(type='AREA',location=loc);o=b.context.object;aim(o);o.data.energy=power;o.data.shape='DISK';o.data.size=size
 m=b.data.materials.new(z.stem);m.use_nodes=True;nodes=m.node_tree.nodes;link=m.node_tree.links.new;bs=nodes.get('Principled BSDF')
 stats={'sha256':hashlib.sha256(z.read_bytes()).hexdigest()}
 with zipfile.ZipFile(z) as pack:
  assert pack.testzip() is None
  stats['surface']=json.loads(pack.read('surface.json'))
  for name in ['BaseColor','Normal','ORM']:
   file=Path(name+'.png');file.write_bytes(pack.read(file.name));t=nodes.new('ShaderNodeTexImage');im=t.image=b.data.images.load(str(file.resolve()))
   if name!='BaseColor':im.colorspace_settings.name='Non-Color'
   assert list(im.size)==[512,512]
   a=np.array(im.pixels[:]).reshape(512,512,4)[:,:,:3]
   stats[name]={'mean_RGB':a.mean((0,1)).round(4).tolist(),'wrap_vs_interior_MAE':[[round(float(abs(x[0]-x[-1]).mean()),6),round(float(abs(np.diff(x,axis=0)).mean()),6)] for x in [a,a.transpose(1,0,2)]]}
   im.pack()
   if name=='BaseColor':link(t.outputs[0],bs.inputs['Base Color'])
   elif name=='Normal':
    n=nodes.new('ShaderNodeNormalMap');link(t.outputs[0],n.inputs['Color']);link(n.outputs[0],bs.inputs['Normal'])
   else:
    n=nodes.new('ShaderNodeSeparateColor');link(t.outputs[0],n.inputs[0]);link(n.outputs[1],bs.inputs['Roughness']);link(n.outputs[2],bs.inputs['Metallic'])
 b.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,location=(-1.08,0,0));o=b.context.object;o.data.materials.append(m);b.ops.object.shade_smooth()
 b.ops.mesh.primitive_cube_add(location=(1.08,0,0),rotation=(0,0,.22))
 o=b.context.object;o.scale=(.91,.09,.91);b.ops.object.transform_apply(location=False,rotation=False,scale=True)
 mod=o.modifiers.new("Polished rim","BEVEL");mod.width=.05;mod.segments=6;b.ops.object.modifier_apply(modifier=mod.name)
 b.context.object.data.materials.append(m)
 glass=z.stem in ['MAT_026','MAT_027']
 bs.inputs['Transmission Weight'].default_value=float(glass)
 bs.inputs['IOR'].default_value=1.333 if z.stem=='MAT_026' else 1.5
 glb=str(z.resolve().with_suffix('.glb'));b.ops.export_scene.gltf(filepath=glb,export_format='GLB')
 b.ops.object.select_all(action='DESELECT')
 for o in list(s.objects):
  if o.type=='MESH':b.data.objects.remove(o,do_unlink=True)
 b.ops.import_scene.gltf(filepath=glb)
 meshes=[o for o in s.objects if o.type=='MESH'];assert len(meshes)==2
 stats['reimported_images']=len([n for n in meshes[0].data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.size[0]==512])
 data=Path(glb).read_bytes()
 meta=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
 stats['glb_sha256']=hashlib.sha256(data).hexdigest()
 stats['extensions']=meta['materials'][0].get('extensions',{})
 shader=next(n for n in meshes[0].data.materials[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 import bmesh
 for obj in meshes:
  bm=bmesh.new();bm.from_mesh(obj.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
  assert all(e.is_manifold for e in bm.edges)
  stats.setdefault("volumes_m3",[]).append(bm.calc_volume(signed=True));bm.free()
 assert min(stats["volumes_m3"])>0
 stats['transmission']=shader.inputs['Transmission Weight'].default_value
 stats['ior']=shader.inputs['IOR'].default_value
 assert abs(stats['transmission']-float(glass))<.001 and abs(stats['ior']-(1.333 if z.stem=='MAT_026' else 1.5))<.001 and stats['reimported_images']>=3
 b.ops.mesh.primitive_plane_add(size=10,location=(0,1.5,0),rotation=(math.pi/2,0,0))
 back=b.data.materials.new('Checker');back.use_nodes=True;b.context.object.data.materials.append(back)
 checker=back.node_tree.nodes.new('ShaderNodeTexChecker');checker.inputs['Scale'].default_value=24
 back.node_tree.links.new(checker.outputs[0],back.node_tree.nodes.get('Principled BSDF').inputs[0])
 s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95;s.render.filepath=str(z.resolve().with_suffix('.jpg'));b.ops.render.render(write_still=True)
 z.with_suffix('.json').write_text(json.dumps(stats))
