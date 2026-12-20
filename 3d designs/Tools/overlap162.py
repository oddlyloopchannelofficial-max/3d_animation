import bpy, numpy as np, json
from mathutils.bvhtree import BVHTree
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(Path('seam162.glb').resolve()))
r=json.loads(Path('seam162.json').read_text())
r['blender']=bpy.app.version_string
r['actions_imported']=[a.name for a in bpy.data.actions]
assert len(r['actions_imported'])==6
z=np.load('poses.npz')
fa,fb=z['faces0'],z['faces1']
links=dict(z['pairs'])
skip={(i,k) for i,f in enumerate(fa) for x in f if x in links for k in np.where((fb==links[x]).any(1))[0]}
for name,stats in r['actions'].items():
 count=[]
 for a,b in zip(z[name+'0'],z[name+'1']):
  ta=BVHTree.FromPolygons(a,fa,all_triangles=True)
  tb=BVHTree.FromPolygons(b,fb,all_triangles=True)
  hits=set(ta.overlap(tb))-skip
  if name=="SitStand" and len(count)==53:print("hits",[(fa[i].tolist(),fb[k].tolist()) for i,k in hits])
  count.append(len(hits))
 stats['nonadjacent_crossings_by_key']={i:c for i,c in enumerate(count) if c}
 print(name,len(count),sum(x>0 for x in count),max(count),stats['hip_edge_range'],flush=True)
Path('seam162.json').write_text(json.dumps(r,indent=2))
