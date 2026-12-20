"""Offline use of the owner's Studio V14 search, V12 loader and renderer. Requires pinned modules on PYTHONPATH."""
import sys,json,hashlib,functools,gc
from pathlib import Path
import numpy as np,moderngl,asset_manager,renderer_v3 as renderer,glb_loader_v3 as loader
from PIL import Image
D=Path(__file__).resolve().parent
for module,h in [(asset_manager,'5912b02c153ba992d8f10f1530ff5dbad1913dc65e44dfedb6e1279c3625afaa'),(renderer,'1a4395ec8036df9ba267929c6aaeb90853e5e6b4e714700a24f3156e032edd71'),(loader,'4762c3540bc1e73ecad976de4097bb661b56d00750374f0b2d4c1f40e92fdedb')]:
 assert hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()==h
root=Path(sys.argv[1]);index=json.loads((D/'MASTER_ASSET_INDEX.json').read_text())
moderngl.create_standalone_context=functools.partial(moderngl.create_standalone_context,backend='egl')
r=renderer.Renderer(360,400,1,512)
out=D/'Studio';out.mkdir(exist_ok=True)
with (D/'studio_render_checks.jsonl').open('w') as log:
 for a in index:
  key=a['id'];p=root/a['repo']/a['path']
  if p.suffix not in ('.glb','.gltf'):continue
  if not (out/(key+'.jpg')).exists():continue
  try:
   assert asset_manager.search(index,asset_id=key)==[a]
   model=loader.load_glb_v3(str(p));items=model.static_items();assert len(items)>0
   result=dict(id=key,items=len(items),materials=len(model.materials),rendered=False)
   if key in ('V21-MINT-INDIAN-MAHARAJA-KING','V20-MINT-SOUTH-INDIAN-MAN-IN-DHOTI','V20-PH-ARMCHAIR_01','V24-MINT-ASIATIC-LION','V24-MINT-GREAT-HORNBILL','V20-MINT-INDIAN-VILLAGE-HOUSE','V20-MINT-AC-GENERATOR-MODEL','V24-MINT-RICE-PLANT','V20-MINT-RED-SILK-SAREE','V24-MINT-SPINNER-DOLPHIN','V20-MINT-INDIAN-FARMER-CHARACTER','V21-MINT-INDIAN-MAHARANI-QUEEN'):
    pts=np.vstack([i.mesh.pos@i.matrix[:3,:3].T+i.matrix[:3,3] for i in items]);center=(pts.min(0)+pts.max(0))/2
    span=np.ptp(pts,axis=0).max()
    # Studio V3 flips pixels on texture upload. Convert glTF UV origin once.
    for item in items:item.mesh.uv[:,1]=1-item.mesh.uv[:,1]
    frame=r.render(items,[],center+span*np.array([.54,.16,1.97]),center,36,renderer.Environment(shadow_radius=span*1.2,fog_density=0,exposure=.78,bloom_strength=.06),0,near=span*.01,far=span*20)
    assert r.stats['triangles']>0
    Image.fromarray(frame).save(out/(key+'.jpg'),quality=92)
    result.update(rendered=True,draws=r.stats['draw_calls'])
   del items,model
  except Exception as exc:result=dict(id=key,error=repr(exc))
  print(json.dumps(result),file=log,flush=True)
  if len(key)%7==0:gc.collect()
