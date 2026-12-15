"""Dog walk via CPU skinning in rasterizer: stills + 60-frame clip, timed."""
import os, sys, time, subprocess
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hybrid_render import load_glb, ground_item
from skinning import SkinnedGLB
from engine2 import Renderer, Material, Item, Environment
from geometry import Mesh, mat_rot_y

HERE = os.path.dirname(os.path.abspath(__file__))
DOG = os.path.expanduser("~/workspace/3d_animation/production_system_v6/animals/assets/afk_dog.glb")

# materials from static loader (first prim material)
static = load_glb(DOG)
dog_mat = static[0][1]
print("dog material tex:", bool(dog_mat.texture), "rough", dog_mat.roughness)

sk = SkinnedGLB(DOG)
print("anims:", [a.name for a in sk.g.animations])
dur = sk.animation_duration("Walk")
print("Walk duration", dur)

r = Renderer(540, 960, supersample=1.0); r.dynamic=True
env = Environment(); env.shadow_radius = 2.5
ground = ground_item()

frames = 60
times = []
proc = subprocess.Popen(
    ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", "540x960", "-r", "30", "-i", "-",
     "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
     f"{HERE}/hybrid_dog_walk_preview.mp4"], stdin=subprocess.PIPE)
for f in range(frames):
    t0 = time.time()
    posed = sk.pose("Walk", f / 30.0)
    items = []
    for pos, norm, uv, idx, _m in posed:
        mesh = Mesh(pos, norm, uv if uv is not None else np.zeros((len(pos), 2), np.float32), idx, "dog")
        items.append(Item(mesh, dog_mat, mat_rot_y(0.6) @ __import__("geometry").mat_scale(0.32)))
    items.append(ground)
    img = r.render(items, [], (1.7, 0.85, -2.3), (0, 0.42, 0), 40, env, f / 30.0,
                   shadow_center=(0, 0.3, 0))
    times.append(time.time() - t0)
    proc.stdin.write(img.tobytes())
    if f in (0, 15, 30, 45):
        Image.fromarray(img).save(f"{HERE}/hybrid_dog_walk_f{f:02d}.png")
proc.stdin.close(); proc.wait()
print(f"dog walk 540x960: avg {np.mean(times[3:]):.2f}s worst {np.max(times[3:]):.2f}s "
      f"(incl CPU skinning + encode pipe)")

# full-res still mid-stride
r2 = Renderer(1080, 1920, supersample=1.0); r2.dynamic=True
posed = sk.pose("Walk", 0.4)
items = [Item(Mesh(p, n, uv, idx, "dog"), dog_mat, mat_rot_y(0.6) @ __import__("geometry").mat_scale(0.32)) for p, n, uv, idx, _ in posed]
items.append(ground)
for i in range(3):
    t0 = time.time()
    img = r2.render(items, [], (1.7, 0.85, -2.3), (0, 0.42, 0), 40, env, 0.4, shadow_center=(0, 0.3, 0))
    print(f"dog 1080x1920 frame {i}: {time.time()-t0:.2f}s")
Image.fromarray(img).save(f"{HERE}/hybrid_dog_walk_1080x1920.png")
