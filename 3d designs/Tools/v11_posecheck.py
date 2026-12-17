"""Inspect imported armature and clips in Blender; measure finite evaluated mesh at representative sampled frames.
Not a garment fitting or natural-motion approval."""
import bpy as b,sys,os,json
from mathutils import Vector
from pathlib import Path
from math import isfinite
for p in sys.argv[sys.argv.index('--')+1:]:
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.import_scene.gltf(filepath=os.path.abspath(p))
 s=b.context.scene; rig=next(o for o in s.objects if o.type=='ARMATURE')
 mesh=[o for o in s.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)];acts=list(b.data.actions)
 records=[]
 for action in acts:
  for tr in rig.animation_data.nla_tracks:tr.mute=True
  rig.animation_data.action=action
  lo,hi=action.frame_range
  frame_list=sorted(set(int(lo+(hi-lo)*t) for t in (0,.25,.5,.75,1)))
  samples=[]
  for frame in frame_list:
   s.frame_set(frame);deps=b.context.evaluated_depsgraph_get();pts=[]
   for o in mesh:
    ev=o.evaluated_get(deps);m=ev.to_mesh();pts.extend(ev.matrix_world@v.co for v in m.vertices);ev.to_mesh_clear()
   assert pts and all(isfinite(c) for v in pts for c in v)
   low=[min(v[i] for v in pts) for i in range(3)];high=[max(v[i] for v in pts) for i in range(3)]
   samples.append(dict(frame=frame,bounds=[low,high],vertices=len(pts)))
  records.append(dict(action=action.name,samples=samples))
 assert len(rig.data.bones)==20 and len(records)>=2
 print('POSECHECK:'+json.dumps(dict(asset=Path(p).stem,bones=len(rig.data.bones),actions=records,limitations='Finite evaluated vertices at sampled frames; host collision, foot sliding and natural fit untested.')))
