"""Blender independent evaluated skin check. Run with -- file1.glb file2.glb ..."""
import bpy as b,sys,os,json
from mathutils import Vector
for path in sys.argv[sys.argv.index('--')+1:]:
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.import_scene.gltf(filepath=os.path.abspath(path))
 s=b.context.scene;rig=next(o for o in s.objects if o.type=='ARMATURE')
 for tr in rig.animation_data.nla_tracks:tr.mute=True
 action=next(a for a in b.data.actions if 'Inspect' in a.name)
 rig.animation_data.action=action
 objects=[o for o in s.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
 first,last=action.frame_range;results=[]
 for step in range(13):
  frame=first+(last-first)*step/12;s.frame_set(int(frame),subframe=frame%1)
  deps=b.context.evaluated_depsgraph_get();pts=[]
  for o in objects:
   ev=o.evaluated_get(deps);pts.extend(ev.matrix_world@v.co for v in ev.data.vertices)
  if not step:
   low=min(v.z for v in pts);ref={i:v for i,v in enumerate(pts) if v.z<low+.006}
  results.append(round(max((pts[i]-v).length for i,v in ref.items())*1000,5))
 print('CONTACT '+json.dumps(dict(file=os.path.basename(path),vertices=len(ref),max_mm=max(results),samples=results)))
