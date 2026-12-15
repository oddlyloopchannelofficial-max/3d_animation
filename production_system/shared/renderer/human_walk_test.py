import os, sys, time, subprocess
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hybrid_render import ground_item, materials_from_glb
from skinning import SkinnedGLB
from engine2 import Renderer, Item, Environment
from geometry import Mesh, mat_rot_y

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = f"{HERE}/human_walk.glb"
mats = materials_from_glb(GLB)
for i,m in enumerate(mats):
    m.alpha = 0.85 if i in (6,7,11) else 1.0
sk = SkinnedGLB(GLB)
anim = sk.g.animations[0].name
dur = sk.animation_duration(anim)
posed = sk.pose(anim, 0.2)
allp = np.vstack([p for p, *_ in posed])
print("anim", anim, "dur", round(float(dur),2), "bounds", allp.min(0).round(2), allp.max(0).round(2))

def items_at(t):
    out = []
    for pos, norm, uv, idx, mi in sk.pose(anim, t):
        if mi == 8:  # low-poly proxy
            continue
        out.append(Item(Mesh(pos, norm, uv if uv is not None else np.zeros((len(pos),2),np.float32), idx, "human"),
                        mats[mi] if mi is not None else mats[0], mat_rot_y(0.5)))
    out.append(ground_item())
    return out

r = Renderer(540, 960, supersample=1.0); r.dynamic=True
env = Environment(); env.shadow_radius = 2.5
proc = subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","540x960",
    "-r","30","-i","-","-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p",
    f"{HERE}/hybrid_human_walk_preview.mp4"], stdin=subprocess.PIPE)
times=[]
for f in range(60):
    t0=time.time()
    img = r.render(items_at(f/30.0), [], (1.9,1.25,-3.1), (0,0.85,0), 42, env, f/30.0, shadow_center=(0,0.5,0))
    times.append(time.time()-t0)
    proc.stdin.write(img.tobytes())
    if f in (0,20,40):
        Image.fromarray(img).save(f"{HERE}/hybrid_human_walk_f{f:02d}.png")
proc.stdin.close(); proc.wait()
print(f"human walk 540x960 avg {np.mean(times[3:]):.2f}s worst {np.max(times[3:]):.2f}s")

r2 = Renderer(1080,1920,supersample=1.0); r2.dynamic=True
for i in range(3):
    t0=time.time()
    img = r2.render(items_at(0.5), [], (1.9,1.25,-3.1), (0,0.85,0), 42, env, 0.5, shadow_center=(0,0.5,0))
    print(f"human 1080x1920 frame {i}: {time.time()-t0:.2f}s")
Image.fromarray(img).save(f"{HERE}/hybrid_human_walk_1080x1920.png")
