import bpy,json,numpy as np
from mathutils.bvhtree import BVHTree as B
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(Path('coat170.glb').resolve()))
z=np.load('coat170.npz');r={'host':'HUM_IND_013','actions_imported':[a.name for a in bpy.data.actions]}
for name in ['Observe','Walk','Greet','Inspect','Bend']:
 counts=[]
 for p,a,c in zip(z['host'+name],z['base'+name],z['trial'+name]):
  orig=B.FromPolygons(a,z['basefaces'],all_triangles=True);trial=B.FromPolygons(c,z['trialfaces'],all_triangles=True)
  full=B.FromPolygons(p,z['whole'],all_triangles=True);vis=B.FromPolygons(p,z['visible'],all_triangles=True)
  counts.append([len(full.overlap(orig)),len(vis.overlap(orig)),len(vis.overlap(trial)),len(full.overlap(trial))])
 r[name]=dict(keys=len(counts),frames_with_crossings=np.count_nonzero(counts,axis=0).tolist(),pairs_total=np.sum(counts,axis=0).tolist())
 print(name,r[name],flush=True)
r['column_order']=['full original','masked original','masked trial','full trial']
r['scope']='Lower coat and edging versus host trousers only. Mask excludes faces with all rest vertices at Y >= 0.69 m. Native coat clips Observe and Walk. Greet, Inspect and Bend use compatible host transforms.'
Path('crossing170.json').write_text(json.dumps(r,indent=2))
