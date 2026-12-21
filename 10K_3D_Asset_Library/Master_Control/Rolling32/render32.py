import bpy,numpy as np,json,sys,hashlib,traceback
from pathlib import Path
def check(a):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 p=root/a.get('repo','')/a.get('path',a.get('primary_repository_path',''))
 for f in a.get('files',[a]):
  b=(root/a.get('repo','')/f['path']).read_bytes()
  assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256'],f['path']
 if p.suffix not in ['.glb','.gltf']:
  sizes=[list(bpy.data.images.load(str(root/f['path'])).size) for f in a['files']]
  assert min(map(min,sizes))>0
  return dict(images=sizes)
 assert bpy.ops.import_scene.gltf(filepath=str(p))=={'FINISHED'}
 data=p.read_bytes()
 j=json.loads(data[20:20+int.from_bytes(data[12:16],'little')])
 solid=0
 for mesh in j['meshes']:
  for prim in mesh['primitives']:
   mat=j['materials'][prim['material']] if 'material' in prim else {}
   if 'Texture' not in str(mat):solid+=1;continue
   def verify(t):
    if isinstance(t,dict):
     for key,val in t.items():
      if key.endswith('Texture') and isinstance(val,dict) and 'index' in val:
       chan=val.get('extensions',{}).get('KHR_texture_transform',{}).get('texCoord',val.get('texCoord',0))
       assert 'TEXCOORD_'+str(chan) in prim['attributes']
       assert 0<=val['index']<len(j['textures'])
      verify(val)
    if isinstance(t,list):
     for child in t:verify(child)
   verify(mat)
 pts=[];faces=bad=edges=0;uv=True
 for ob in bpy.context.scene.objects:
  if ob.type!='MESH':continue
  m=ob.data
  assert not m.validate(verbose=False)
  v=np.empty((len(m.vertices),3),dtype='f');m.vertices.foreach_get('co',v.ravel())
  w=np.array(ob.matrix_world);pts.append(v@w[:3,:3].T+w[:3,3])
  if not m.uv_layers:
   assert not any(node.type=='TEX_IMAGE' for mat in m.materials if mat and mat.use_nodes for node in mat.node_tree.nodes)
  for layer in m.uv_layers:
   coords=np.empty(len(layer.data)*2,dtype='f');layer.data.foreach_get('uv',coords)
   assert np.isfinite(coords).all()
  faces+=len(m.polygons)
  area=np.empty(len(m.polygons),'f');m.polygons.foreach_get('area',area)
  bad+=int((area<=1e-12).sum())
  norm=np.empty(len(area)*3,'f');m.polygons.foreach_get('normal',norm)
  assert np.isfinite(norm).all()
  edges+=len(m.edges)
 v=np.vstack(pts);d=np.ptp(v,axis=0)
 assert np.isfinite(v).all() and d.max()>0 and faces>0
 q=np.unique(np.rint((v-v.min(0))/d.max()*1e5).astype('<i4'),axis=0)
 images=[list(i.size) for i in bpy.data.images if i.type=='IMAGE']
 assert all(min(i)>0 for i in images)
 return dict(vertices=len(v),faces=faces,edges=edges,small_faces=bad,uv=uv,uv_scope="All texture references checked per primitive. Solid materials need no UV",solid_primitives=solid,materials=len(bpy.data.materials),images=images,bounds=d.round(5).tolist(),armatures=len(bpy.data.armatures),actions=len(bpy.data.actions),geometry=hashlib.sha256(q.tobytes()).hexdigest())
root=Path('.')
import bpy as b,glob,json,os,sys,numpy as np,mathutils as m
for f in sys.argv[sys.argv.index('--')+1:]:
 try: 
  checks=check(dict(path=f,bytes=os.path.getsize(f),sha256=hashlib.sha256(Path(f).read_bytes()).hexdigest()))
  assert checks['uv'] and checks['images']
 except Exception as e:
  print('INVALID',f,e);continue
 s=b.context.scene
 meshes=[o for o in s.objects if o.type=='MESH']
 pts=[];faces=0
 for o in meshes:
  a=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',a)
  assert np.isfinite(a).all()
  pts.extend(o.matrix_world@m.Vector(v) for v in o.bound_box)
  faces+=len(o.data.polygons)
 imgs=[list(i.size) for i in b.data.images if i.type=='IMAGE']
 assert faces and imgs and all(min(i)>0 for i in imgs)
 lo=np.min(pts,0);hi=np.max(pts,0);size=max(hi-lo);mid=m.Vector((hi+lo)/2)
 v=m.Vector((.25,-1,.22)).normalized()
 b.ops.object.camera_add(location=mid+v*size*3)
 c=s.camera=b.context.object;c.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();c.data.type='ORTHO';c.data.ortho_scale=size*1.38;c.data.clip_start=size*.001;c.data.clip_end=size*10
 s.world=b.data.worlds.new('studio');s.world.color=(.8,.8,.8)
 s.render.engine='CYCLES';s.cycles.samples=2;s.cycles.use_denoising=False;s.render.resolution_percentage=100;s.render.resolution_x=s.render.resolution_y=224;s.render.image_settings.file_format='JPEG';s.render.filepath=os.path.abspath(f+'.jpg')
 b.ops.render.render(write_still=True)
 json.dump(dict(**checks,blender=b.app.version_string,textures=imgs),open(f+'.json','w'))
