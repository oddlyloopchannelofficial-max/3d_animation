import os,sys,time
import numpy as np
from PIL import Image
sys.path.insert(0,'.')
from hybrid_render import build_items, ground_item
from engine2 import Renderer, Item, Environment
from geometry import mat_translate, mat_rot_x
items=build_items(os.path.expanduser("~/workspace/tools/assets-test/models/brake-disc-grab3d.glb"))
allp=np.vstack([it.mesh.pos for it in items]); print('brake bounds',allp.min(0).round(2),allp.max(0).round(2),'items',len(items))
r=Renderer(1080,1920,supersample=1.0); env=Environment(); env.shadow_radius=0.6
for i in range(3):
    t0=time.time(); img=r.render(items+[ground_item()],[],(0.45,0.35,-0.75),(0,0.05,0),40,env,0.0,shadow_center=(0,0,0)); print(round(time.time()-t0,2))
Image.fromarray(img).save('hybrid_brake_1080x1920.png')
