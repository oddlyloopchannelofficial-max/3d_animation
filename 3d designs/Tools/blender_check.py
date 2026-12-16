"""blender -b -t 4 --python Tools/blender_check.py [-- prefix]."""
import bpy,sys,os,json,math
from pathlib import Path
prefix=sys.argv[-1] if '--' in sys.argv else ''
folder=Path('Quality Reports');folder.mkdir(exist_ok=True)
log={}
for row in json.loads(Path('asset_index.json').read_text()):
 if row['format']!='GLB' or not row['id'].startswith(prefix):continue
 bpy.ops.wm.read_factory_settings(use_empty=True)
 try:
  assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=os.path.abspath(row['path']))
  meshes=[o for o in bpy.context.scene.objects if o.type=="MESH" and (not row["bones"] or o.find_armature())]
  if row["bones"]:print("DEBUG",len(meshes),len(bpy.data.armatures),len(bpy.data.actions),sum(len(o.data.polygons) for o in meshes),row["triangles"])
  assert len(meshes)>0
  assert sum(len(o.data.polygons) for o in meshes)==row['triangles']
  if row['bones']:
   assert len(bpy.data.armatures)==1 and len(bpy.data.actions)>0
   for f in [1,8,16,24,32,48]:
    bpy.context.scene.frame_set(f)
    for o in meshes:
     ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
     assert all(math.isfinite(x) for pt in ob.bound_box for x in pt)
  log[row['id']]='PASS'
 except Exception as ex:log[row['id']]='FAIL '+repr(ex)
(folder/('Blender'+prefix+'.json')).write_text(json.dumps(log,indent=1))
print('IMPORTS',len(log),'FAILURES',[(k,v) for k,v in log.items() if v!='PASS'])
