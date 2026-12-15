import time, os, sys
sys.path.insert(0,'.')
from hybrid_render import build_items, ground_item
from engine2 import Renderer, Environment
sedan=os.path.expanduser("~/workspace/tools/assets-test/models/executive-sedan.glb")
items=build_items(sedan,rot_y=0.35)+[ground_item()]
print('draw items',len(items))
r=Renderer(1080,1920,supersample=1.0); env=Environment(); env.shadow_radius=7.0
for i in range(5):
    t0=time.time(); img=r.render(items,[],(4.6,1.35,-5.2),(0,0.55,0.2),40,env,0.0,shadow_center=(0,0.4,0)); print(round(time.time()-t0,2))
from PIL import Image; Image.fromarray(img).save('hybrid_sedan_opt.png')
