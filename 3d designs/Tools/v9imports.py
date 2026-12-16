"""Run headless Blender from 3d designs with -- <staging-directory> <start> <end>."""
import bpy,sys,math,json,time
from pathlib import Path
root,low,high=sys.argv[sys.argv.index('--')+1:];root=Path(root)
for start in range(int(low),int(high),10):
 path=root/f'{start}.json'
 for attempt in range(90):
  if path.exists():break
  time.sleep(1)
 report={}
 for r in json.loads(path.read_text()):
  p=root/r['path'];bpy.ops.wm.read_factory_settings(use_empty=True)
  assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(p.resolve()))
  meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and (not r['bones'] or o.find_armature())];assert meshes
  assert sum(len(m.data.polygons) for m in meshes)==r['triangles'],p
  acts=list(bpy.data.actions);assert len(acts)>=len(r['clips']),p
  for a in acts:
   o=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
   o.animation_data_create().action=a
   for i in [0,.25,.5,.75,1]:
    bpy.context.scene.frame_set(round(a.frame_range[0]+(a.frame_range[1]-a.frame_range[0])*i))
    dg=bpy.context.evaluated_depsgraph_get()
    assert all(math.isfinite(v) for m in meshes for pt in m.evaluated_get(dg).bound_box for v in pt)
  report[r['id']]=[r['sha256'],len(acts)]
 (root/f'pass{start}.json').write_text(json.dumps(report))
