"""Benchmark 8: living world — sedan driving, dog walking, human walking,
instanced trees/houses, spidercam spline, yellow highlight + label.
Reduced scope honestly: birds = simple flapping V shapes; houses/trees procedural instanced.
Also native 1080x1920 vs 720x1280+lanczos comparison frames."""
import os, sys, time, math, subprocess, resource
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hybrid_render import build_items, ground_item, materials_from_glb
from skinning import SkinnedGLB
from engine2 import Renderer, Material, Item, Environment
from geometry import Mesh, mat_translate, mat_rot_y, mat_scale

HERE = os.path.dirname(os.path.abspath(__file__))
SEDAN = os.path.expanduser("~/workspace/tools/assets-test/models/executive-sedan.glb")
DOG = os.path.expanduser("~/workspace/3d_animation/production_system_v6/animals/assets/afk_dog.glb")
HUMAN = f"{HERE}/human_walk.glb"

sedan_items = build_items(SEDAN)  # static, moved via matrix offset per frame
dog_sk = SkinnedGLB(DOG); dog_mats = materials_from_glb(DOG)
hum_sk = SkinnedGLB(HUMAN); hum_mats = materials_from_glb(HUMAN)
for i, m in enumerate(hum_mats):
    m.alpha = 0.85 if i in (6, 7, 11) else 1.0
hum_anim = hum_sk.g.animations[0].name


def box_mesh(w, h, d, name="box"):
    x, y, z = w/2, h/2, d/2
    faces = [((-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z),(0,0,1)),
             ((x,-y,-z),(-x,-y,-z),(-x,y,-z),(x,y,-z),(0,0,-1)),
             ((-x,y,z),(x,y,z),(x,y,-z),(-x,y,-z),(0,1,0)),
             ((-x,-y,-z),(x,-y,-z),(x,-y,z),(-x,-y,z),(0,-1,0)),
             ((x,-y,z),(x,-y,-z),(x,y,-z),(x,y,z),(1,0,0)),
             ((-x,-y,-z),(-x,-y,z),(-x,y,z),(-x,y,-z),(-1,0,0))]
    pos, norm, uv, idx = [], [], [], []
    for a, b, c, dd, n in faces:
        base = len(pos)
        pos += [a, b, c, dd]; norm += [n]*4
        uv += [(0,0),(1,0),(1,1),(0,1)]
        idx += [base, base+1, base+2, base, base+2, base+3]
    return Mesh(np.array(pos, np.float32), np.array(norm, np.float32),
                np.array(uv, np.float32), np.array(idx, np.uint32), name)


def cone_mesh(r, h, seg=10, name="cone"):
    pos, norm, uv, idx = [(0, h, 0)], [(0, 1, 0)], [(0.5, 1)], []
    for i in range(seg):
        a = 2*math.pi*i/seg
        pos.append((r*math.cos(a), 0, r*math.sin(a)))
        n = np.array([math.cos(a), r/h, math.sin(a)]); n /= np.linalg.norm(n)
        norm.append(tuple(n)); uv.append((i/seg, 0))
    for i in range(seg):
        idx += [0, 1+(i+1) % seg, 1+i]
    return Mesh(np.array(pos, np.float32), np.array(norm, np.float32),
                np.array(uv, np.float32), np.array(idx, np.uint32), name)


trunk = box_mesh(0.18, 1.2, 0.18, "trunk")
canopy = cone_mesh(1.1, 2.6, 10, "canopy")
house_body = box_mesh(3.2, 2.2, 3.0, "house")
house_roof = cone_mesh(2.6, 1.2, 4, "roof")
m_trunk = Material(color="#5a4230", roughness=0.95)
m_leaf = Material(color="#3d6b35", roughness=0.9)
m_house = Material(color="#cfc4ae", roughness=0.85)
m_roof = Material(color="#8a4a3a", roughness=0.8)
m_road = Material(color="#3a3a3e", roughness=0.95)
m_bird = Material(color="#2c3540", roughness=0.8)
road = Item(box_mesh(5.5, 0.04, 90, "road"), m_road, mat_translate(0, 0.02, 0), cast_shadow=False)

rng = np.random.default_rng(7)
env_items = [ground_item(), road]
for i in range(46):  # instanced trees (shared mesh/material, per-instance matrix)
    side = -1 if i % 2 == 0 else 1
    x = side * rng.uniform(4.5, 13); z = rng.uniform(-42, 42); s = rng.uniform(0.8, 1.7)
    env_items.append(Item(trunk, m_trunk, mat_translate(x, 0.6*s, z) @ mat_scale(s)))
    env_items.append(Item(canopy, m_leaf, mat_translate(x, 1.1*s, z) @ mat_scale(s)))
for i in range(8):
    side = -1 if i % 2 == 0 else 1
    x = side * rng.uniform(9, 15); z = -35 + i * 9.5
    env_items.append(Item(house_body, m_house, mat_translate(x, 1.1, z) @ mat_rot_y(rng.uniform(-0.3, 0.3))))
    env_items.append(Item(house_roof, m_roof, mat_translate(x, 2.2, z) @ mat_rot_y(math.pi/4)))

bird_wing = box_mesh(0.55, 0.03, 0.18, "wing")


def frame_items(t):
    items = list(env_items)
    # sedan driving along road (+z), slight weave
    sz = -14 + (t * 3.2) % 30
    sx = 1.3 + 0.15 * math.sin(t * 0.7)
    off = mat_translate(sx, 0, sz) @ mat_rot_y(math.pi)  # face +z travel
    for it in sedan_items:
        hl = 0.9 if (it.material.clearcoat > 0 and 2.2 < t < 3.4) else 0.0
        items.append(Item(it.mesh, it.material, off @ it.matrix, highlight=hl))
    # dog walking on verge
    for pos, norm, uv, idx, mi in dog_sk.pose("Walk", t):
        items.append(Item(Mesh(pos, norm, uv, idx, "dog"), dog_mats[mi or 0],
                          mat_translate(-3.4, 0, -6 + t * 0.85) @ mat_rot_y(math.pi) @ mat_scale(0.32)))
    # human walking opposite verge
    for pos, norm, uv, idx, mi in hum_sk.pose(hum_anim, t):
        if mi == 8:
            continue
        items.append(Item(Mesh(pos, norm, uv if uv is not None else np.zeros((len(pos),2),np.float32), idx, "human"),
                          hum_mats[mi or 0],
                          mat_translate(3.6, 0, 8 - t * 0.95) @ mat_rot_y(0.0)))
    # birds: two flapping wings each, circling
    for b in range(5):
        a = t * 0.35 + b * 1.26
        cx, cy, cz = 9*math.cos(a), 7.5 + math.sin(t + b), 9*math.sin(a)
        flap = 0.7 * math.sin(t * 9 + b * 2)
        for sgn in (-1, 1):
            from geometry import mat_rot_z
            items.append(Item(bird_wing, m_bird,
                              mat_translate(cx + sgn*0.28, cy, cz) @ mat_rot_y(-a) @ mat_rot_z(sgn*flap),
                              cast_shadow=False))
    return items


def spidercam(t, dur=4.0):
    """Wide -> sedan close -> dog/human, smoothstep speed ramping."""
    keys = [(0.0, (13, 7.5, -17), (0, 0.8, 0)),
            (1.4, (5.2, 1.6, -8), (1.3, 0.6, -9.5)),
            (2.6, (4.4, 1.3, -3.2), (1.3, 0.6, -5.6)),
            (4.0, (-1.5, 1.7, 3.5), (0.2, 0.7, 4.5))]
    tt = min(t, dur)
    for (t0, p0, g0), (t1, p1, g1) in zip(keys, keys[1:]):
        if t0 <= tt <= t1:
            f = (tt - t0) / (t1 - t0)
            f = f*f*(3 - 2*f)
            p = tuple(np.array(p0)*(1-f) + np.array(p1)*f)
            g = tuple(np.array(g0)*(1-f) + np.array(g1)*f)
            return p, g
    return keys[-1][1], keys[-1][2]


def add_label(img, text):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", max(20, im.width//18))
    except Exception:
        font = ImageFont.load_default()
    tw = d.textlength(text, font=font)
    x, y = (im.width - tw)/2, im.height - im.height//7
    d.rounded_rectangle([x-18, y-10, x+tw+18, y+font.size+14], 12, fill=(20, 20, 24))
    d.rectangle([x-18, y-10, x-10, y+font.size+14], fill=(255, 212, 0))
    d.text((x, y), text, font=font, fill=(255, 255, 255))
    return np.asarray(im)


def render_clip(w, h, frames=90, fps=30, out="hybrid_world_preview.mp4", label=True):
    r = Renderer(w, h, supersample=1.0); r.dynamic = True
    env = Environment(); env.shadow_radius = 16.0; env.fog_density = 0.008
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                             "-pix_fmt", "yuv420p", f"{HERE}/{out}"], stdin=subprocess.PIPE)
    times, tris = [], 0
    for f in range(frames):
        # slow-motion moment 2.2-3.4s: scene time advances at 0.35x
        t = f / fps
        st = t if t < 2.2 else 2.2 + (t - 2.2) * 0.35 if t < 3.4 else 2.62 + (t - 3.4)
        t0 = time.time()
        items = frame_items(st)
        tris = sum(it.mesh.tri_count for it in items)
        cam, tgt = spidercam(st)
        img = r.render(items, [], cam, tgt, 44, env, st, shadow_center=tgt)
        if label and 2.2 < t < 3.4:
            img = add_label(img, "SEDAN")
        times.append(time.time() - t0)
        proc.stdin.write(img.tobytes())
        if f in (10, 45, 80):
            Image.fromarray(img).save(f"{HERE}/hybrid_world_f{f:02d}_{w}x{h}.png")
    proc.stdin.close(); proc.wait()
    print(f"world {w}x{h}: items={len(items)} tris={tris} avg {np.mean(times[5:]):.2f}s "
          f"worst {np.max(times[5:]):.2f}s peakRSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024}MB")
    return np.mean(times[5:])


if __name__ == "__main__":
    render_clip(540, 960)
    # native vs upscale comparison: same frame t=2.8
    for (w, h, tag) in [(1080, 1920, "native"), (720, 1280, "720")]:
        r = Renderer(w, h, supersample=1.0); r.dynamic = True
        env = Environment(); env.shadow_radius = 16.0; env.fog_density = 0.008
        items = frame_items(2.8)
        cam, tgt = spidercam(2.8)
        ts = []
        for i in range(4):
            t0 = time.time()
            img = r.render(items, [], cam, tgt, 44, env, 2.8, shadow_center=tgt)
            ts.append(time.time() - t0)
        Image.fromarray(img).save(f"{HERE}/hybrid_world_{tag}.png")
        print(f"world still {tag} {w}x{h}: {[round(x,2) for x in ts]}")
    t0 = time.time()
    im = Image.open(f"{HERE}/hybrid_world_720.png").resize((1080, 1920), Image.LANCZOS)
    im.save(f"{HERE}/hybrid_world_720_upscaled.png")
    print(f"lanczos upscale: {time.time()-t0:.2f}s")
    # side-by-side crop
    nat = Image.open(f"{HERE}/hybrid_world_native.png").crop((240, 700, 840, 1300))
    up = im.crop((240, 700, 840, 1300))
    side = Image.new("RGB", (1200, 600))
    side.paste(nat, (0, 0)); side.paste(up, (600, 0))
    side.save(f"{HERE}/hybrid_world_native_vs_upscale_crop.png")
