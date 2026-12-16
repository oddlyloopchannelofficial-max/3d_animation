"""blender -b --factory-startup --disable-autoexec -P Tools/batch_import.py -- <paths>"""
import bpy,sys,json,math
from pathlib import Path
file=Path('Quality Reports/Blender.json')
log=json.loads(file.read_text())
for arg in sys.argv[sys.argv.index('--')+1:]:
 p=Path(arg)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(p.resolve()))
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
 assert meshes and sum(len(o.data.polygons) for o in meshes)>0 and bpy.data.armatures and bpy.data.actions
 for act in bpy.data.actions:
  rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
  rig.animation_data_create().action=act
  for i in range(5):
   bpy.context.scene.frame_set(round(act.frame_range[0]+(act.frame_range[1]-act.frame_range[0])*i/4))
   dg=bpy.context.evaluated_depsgraph_get()
   assert all(math.isfinite(x) for o in meshes for pt in o.evaluated_get(dg).bound_box for x in pt)
 log[p.stem]='PASS'
file.write_text(json.dumps(log,indent=1))
