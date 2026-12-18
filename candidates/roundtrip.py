"""Blender background verification of the catalogue's final GLB files."""
from pathlib import Path
import bpy,json,math,hashlib,sys
for r in json.load(open('catalogue.json')):
 if "--" in sys.argv and r["id"] not in sys.argv:continue
 p=Path(r['glb']);digest=hashlib.sha256(p.read_bytes()).hexdigest()
 assert digest==r['glb_sha256']
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(p.resolve()))
 obs=list(bpy.context.scene.objects);assert obs and all(o.type=='MESH' for o in obs)
 pts=[o.matrix_world@v.co for o in obs for v in o.data.vertices]
 assert all(math.isfinite(q) for pt in pts for q in pt)
 bounds=[[fn(pt[j] for pt in pts) for j in range(3)] for fn in (min,max)]
 assert abs(bounds[0][2])<.0001,(p,bounds)
 tris=sum(len(o.data.loop_triangles) for o in obs)
 v=json.load(open(r['validation']))
 assert tris==v['info']['totalTriangleCount'],(p,tris)
 assert all(min(im.size)>0 and im.has_data for im in bpy.data.images if im.source=='FILE' and im.users)
 evidence=dict(sha256=digest,blender=bpy.app.version_string,bounds_blender_xyz_m=bounds,triangles=tris,objects=len(obs))
 (p.parent/'import.json').write_text(json.dumps(evidence,indent=2))
 print('PASS',r['id'])
