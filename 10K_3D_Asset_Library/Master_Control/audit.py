import bpy,numpy as np,json,sys,hashlib,traceback
from pathlib import Path
root,index,out=map(Path,sys.argv[sys.argv.index('--')+1:])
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
 pts=[];faces=bad=edges=0;uv=True
 for ob in bpy.context.scene.objects:
  if ob.type!='MESH':continue
  m=ob.data
  assert not m.validate(verbose=False)
  v=np.empty((len(m.vertices),3),dtype='f');m.vertices.foreach_get('co',v.ravel())
  w=np.array(ob.matrix_world);pts.append(v@w[:3,:3].T+w[:3,3])
  uv &= bool(m.uv_layers)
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
 return dict(vertices=len(v),faces=faces,edges=edges,small_faces=bad,uv=uv,materials=len(bpy.data.materials),images=images,bounds=d.round(5).tolist(),armatures=len(bpy.data.armatures),actions=len(bpy.data.actions),geometry=hashlib.sha256(q.tobytes()).hexdigest())
with out.open('w') as log:
 for a in json.loads(index.read_text()):
  try:r=check(a)
  except Exception as e:traceback.print_exc();r=dict(error=repr(e))
  print(json.dumps(dict(id=a.get('id',a.get('asset_id')),**r)),file=log,flush=True)
