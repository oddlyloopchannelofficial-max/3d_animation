import time, os
from hybrid_render import build_items, ground_item
import sys
sys.path.insert(0, os.path.expanduser("~/workspace/3d_animation/projects/004_abs_braking_realistic_cinematic_50s/src"))
from engine import Renderer, Environment
sedan=os.path.expanduser("~/workspace/tools/assets-test/models/executive-sedan.glb")
items=build_items(sedan,rot_y=0.35)+[ground_item()]
for ss in (1.25,1.0):
    r=Renderer(1080,1920,supersample=ss); env=Environment(); env.shadow_radius=7.0
    ts=[]
    for i in range(4):
        t0=time.time(); r.render(items,[],(4.6,1.35,-5.2),(0,0.55,0.2),40,env,0.0,shadow_center=(0,0.4,0)); ts.append(time.time()-t0)
    print(f"ss={ss} frames={[round(t,2) for t in ts]}")
