import bpy,numpy as np,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
out={}
for file in ['uv164','human169']:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(Path(file+'.glb').resolve()))
 r=out[file]=json.loads(Path(file+'169.json').read_text());assert len(bpy.data.actions)==6
 z=np.load(file+'169.npz');fa,fb=z['faces0'],z['faces1'];links=dict(z['pairs'])
 skip={(i,k) for i,f in enumerate(fa) for x in f if x in links for k in np.where((fb==links[x]).any(1))[0]}
 for name,stats in r['actions'].items():
  counts=[];bad=set()
  for a,b in zip(z[name+'0'],z[name+'1']):
   ta=BVHTree.FromPolygons(a,fa,all_triangles=True);tb=BVHTree.FromPolygons(b,fb,all_triangles=True)
   hits=set(ta.overlap(tb))-skip
   hip={(i,k) for i,k in tb.overlap(tb) if i<k and not set(fb[i]).intersection(fb[k]) and max(b[fb[i],1].max(),b[fb[k],1].max())>.3}
   bad.update(hip);counts.append([len(hits),len(hip)])
  stats['frames_with_crossings_shirt_pants_and_self']=np.count_nonzero(counts,axis=0).tolist()
  stats['self_pairs']=sorted(bad)
  print(file,name,stats['hip_edge_range'],stats['frames_with_crossings_shirt_pants_and_self'],stats['floor_min_max_mm'],flush=True)
 Path('review169.json').write_text(json.dumps(out,indent=2))
