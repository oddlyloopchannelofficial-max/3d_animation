"""Uncontended multi-character world benchmark, optimized rasterizer.

Optimizations vs world_test.py:
- draw-call merging: static env (trees/houses/mountains/road) and sedan
  merged by material into single meshes with baked transforms
- instancing via merge (shared source geometry, one draw per material)
- HDRI equirect environment texture (sunny_country_road, CC0)
- shadow-map reuse every 2nd frame (cached shadow VP)
- frustum culling: bounding-sphere vs camera cone test per item
- alpha-test hair (fixed human GLBs)

Scene: 2 humans walking, dog walking, sedan driving, 46 trees, 8 houses,
5 mountains, birds, spidercam spline, slow-mo moment + yellow highlight/label.
120 frames 1080x1920 piped to ffmpeg libx264 (frame output included).
"""
import os, sys, time, math, subprocess, resource, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hybrid_render import build_items, ground_item, materials_from_glb
from skinning import SkinnedGLB
from engine2 import Renderer, Material, Item, Environment
from geometry import Mesh, mat_translate, mat_rot_y, mat_rot_z, mat_scale

HERE = os.path.dirname(os.path.abspath(__file__))
V6 = os.path.expanduser("~/workspace/3d_animation/production_system_v6")
SEDAN = os.path.expanduser("~/workspace/tools/assets-test/models/executive-sedan.glb")
DOG = f"{V6}/animals/assets/afk_dog.glb"
HUMANS = [f"{V6}/human_fixed/human_male_young_walk.glb",
          f"{V6}/human_fixed/human_female_middleage_walk.glb"]


def box_mesh(w, h, d, name="box"):
    x, y, z = w / 2, h / 2, d / 2
    faces = [((-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z), (0, 0, 1)),
             ((x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z), (0, 0, -1)),
             ((-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z), (0, 1, 0)),
             ((-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z), (0, -1, 0)),
             ((x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z), (1, 0, 0)),
             ((-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z), (-1, 0, 0))]
    pos, norm, uv, idx = [], [], [], []
    for a, b, c, dd, n in faces:
        base = len(pos)
        pos += [a, b, c, dd]; norm += [n] * 4
        uv += [(0, 0), (1, 0), (1, 1), (0, 1)]
        idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    return Mesh(np.array(pos, np.float32), np.array(norm, np.float32),
                np.array(uv, np.float32), np.array(idx, np.uint32), name)


def cone_mesh(r, h, seg=10, name="cone"):
    pos, norm, uv, idx = [(0, h, 0)], [(0, 1, 0)], [(0.5, 1)], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        pos.append((r * math.cos(a), 0, r * math.sin(a)))
        n = np.array([math.cos(a), r / h, math.sin(a)]); n /= np.linalg.norm(n)
        norm.append(tuple(n)); uv.append((i / seg, 0))
    for i in range(seg):
        idx += [0, 1 + (i + 1) % seg, 1 + i]
    return Mesh(np.array(pos, np.float32), np.array(norm, np.float32),
                np.array(uv, np.float32), np.array(idx, np.uint32), name)


def merge_items(items):
    """Merge items sharing a material object into one mesh (baked transforms)."""
    groups = {}
    for it in items:
        groups.setdefault(id(it.material), (it.material, []))[1].append(it)
    out = []
    for mat, group in groups.values():
        if len(group) == 1:
            out.append(group[0]); continue
        pos, norm, uv, idx, base = [], [], [], [], 0
        for it in group:
            M = it.matrix
            p = it.mesh.pos @ M[:3, :3].T + M[:3, 3]
            n = it.mesh.norm @ M[:3, :3].T
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            pos.append(p.astype(np.float32)); norm.append(n.astype(np.float32))
            uv.append(it.mesh.uv); idx.append(it.mesh.idx + base)
            base += len(p)
        mesh = Mesh(np.vstack(pos), np.vstack(norm), np.vstack(uv),
                    np.concatenate(idx).astype(np.uint32), "merged")
        out.append(Item(mesh, mat, np.eye(4),
                        cast_shadow=any(g.cast_shadow for g in group)))
    return out


# ---- static environment (merged)
trunk, canopy = box_mesh(0.18, 1.2, 0.18), cone_mesh(1.1, 2.6, 10)
house_body, house_roof = box_mesh(3.2, 2.2, 3.0), cone_mesh(2.6, 1.2, 4)
mountain = cone_mesh(16, 13, 9, "mountain")
m_trunk = Material(color="#5a4230", roughness=0.95)
m_leaf = Material(color="#3d6b35", roughness=0.9)
m_leaf2 = Material(color="#527a3a", roughness=0.9)
m_house = Material(color="#cfc4ae", roughness=0.85)
m_roof = Material(color="#8a4a3a", roughness=0.8)
m_road = Material(color="#3a3a3e", roughness=0.95)
m_mount = Material(color="#6b7a72", roughness=1.0)
m_bird = Material(color="#2c3540", roughness=0.8)
rng = np.random.default_rng(7)
env_raw = [Item(box_mesh(5.5, 0.04, 90), m_road, mat_translate(0, 0.02, 0), cast_shadow=False)]
for i in range(46):
    side = -1 if i % 2 == 0 else 1
    x, z, s = side * rng.uniform(4.5, 13), rng.uniform(-42, 42), rng.uniform(0.8, 1.7)
    env_raw.append(Item(trunk, m_trunk, mat_translate(x, 0.6 * s, z) @ mat_scale(s)))
    env_raw.append(Item(canopy, m_leaf if i % 3 else m_leaf2,
                        mat_translate(x, 1.1 * s, z) @ mat_scale(s)))
for i in range(8):
    side = -1 if i % 2 == 0 else 1
    x, z = side * rng.uniform(9, 15), -35 + i * 9.5
    env_raw.append(Item(house_body, m_house, mat_translate(x, 1.1, z) @ mat_rot_y(rng.uniform(-0.3, 0.3))))
    env_raw.append(Item(house_roof, m_roof, mat_translate(x, 2.2, z) @ mat_rot_y(math.pi / 4)))
for i, (x, z, s) in enumerate([(-38, -55, 1.3), (30, -70, 1.7), (-15, -85, 2.0),
                               (45, -40, 1.0), (-48, -25, 0.9)]):
    env_raw.append(Item(mountain, m_mount, mat_translate(x, 0, z) @ mat_scale(s),
                        cast_shadow=False))
_gp = np.array([[-60,0,-60],[60,0,-60],[60,0,60],[-60,0,60]], np.float32)
_ground = Item(Mesh(_gp, np.tile([0,1,0],(4,1)).astype(np.float32),
                    np.array([[0,0],[1,0],[1,1],[0,1]],np.float32),
                    np.array([0,2,1,0,3,2],np.uint32), "ground"),
               Material(color="#5f7048", roughness=1.0), np.eye(4), cast_shadow=False)
env_items = [_ground] + merge_items(env_raw)

# ---- sedan merged by material (local space; moved per frame via matrix)
sedan_raw = build_items(SEDAN)
# group by material identity: build_items creates a Material per prim; merge by
# (color, roughness, texture name) signature instead
sig_groups = {}
for it in sedan_raw:
    m = it.material
    sig = (tuple(np.round(m.color, 3)), round(m.roughness, 2), round(m.metalness, 2),
           m.texture[0] if m.texture else None, round(m.alpha, 2), m.clearcoat)
    sig_groups.setdefault(sig, (m, []))[1].append(it)
sedan_items = []
for mat, group in sig_groups.values():
    sedan_items += merge_items([Item(g.mesh, mat, g.matrix) for g in group])
print(f"sedan draw items: {len(sedan_raw)} -> {len(sedan_items)}; env items: {len(env_raw)} -> {len(env_items)}")

dog_sk = SkinnedGLB(DOG); dog_mats = materials_from_glb(DOG)
humans = []
for path in HUMANS:
    sk = SkinnedGLB(path)
    humans.append((sk, materials_from_glb(path), sk.g.animations[0].name))
bird_wing = box_mesh(0.55, 0.03, 0.18)


def frame_items(t):
    items = list(env_items)
    sz = -14 + (t * 3.2) % 30
    sx = 1.3 + 0.15 * math.sin(t * 0.7)
    off = mat_translate(sx, 0, sz) @ mat_rot_y(math.pi)
    for it in sedan_items:
        hl = 0.4 if (it.material.clearcoat > 0 and 2.2 < t < 3.4) else 0.0
        items.append(Item(it.mesh, it.material, off @ it.matrix, highlight=hl))
    for pos, norm, uv, idx, mi in dog_sk.pose("Walk", t):
        items.append(Item(Mesh(pos, norm, uv, idx, "dog"), dog_mats[mi or 0],
                          mat_translate(-3.4, 0, -6 + t * 0.85) @ mat_rot_y(math.pi) @ mat_scale(0.32)))
    for k, (sk, mats, anim) in enumerate(humans):
        for pos, norm, uv, idx, mi in sk.pose(anim, t + k * 0.37):
            items.append(Item(Mesh(pos, norm, uv if uv is not None else np.zeros((len(pos), 2), np.float32),
                                   idx, "human"), mats[mi or 0],
                              mat_translate(3.6 - k * 1.1, 0, 8 - t * 0.95 + k * 1.6) @ mat_rot_y(0.0)))
    for b in range(5):
        a = t * 0.35 + b * 1.26
        cx, cy, cz = 9 * math.cos(a), 7.5 + math.sin(t + b), 9 * math.sin(a)
        flap = 0.7 * math.sin(t * 9 + b * 2)
        for sgn in (-1, 1):
            items.append(Item(bird_wing, m_bird,
                              mat_translate(cx + sgn * 0.28, cy, cz) @ mat_rot_y(-a) @ mat_rot_z(sgn * flap),
                              cast_shadow=False))
    return items


def spidercam(t, dur=4.0):
    keys = [(0.0, (13, 7.5, -17), (0, 0.8, 0)),
            (1.4, (5.2, 1.6, -8), (1.3, 0.6, -9.5)),
            (2.6, (4.4, 1.3, -3.2), (1.3, 0.6, -5.6)),
            (4.0, (-1.5, 1.7, 3.5), (0.2, 0.7, 4.5))]
    tt = min(t, dur)
    for (t0, p0, g0), (t1, p1, g1) in zip(keys, keys[1:]):
        if t0 <= tt <= t1:
            f = (tt - t0) / (t1 - t0); f = f * f * (3 - 2 * f)
            return (tuple(np.array(p0) * (1 - f) + np.array(p1) * f),
                    tuple(np.array(g0) * (1 - f) + np.array(g1) * f))
    return keys[-1][1], keys[-1][2]


def cull(items, cam, tgt, fov_deg=44, aspect=1080 / 1920):
    """Bounding-sphere vs camera cone (conservative). Returns kept items."""
    cam = np.asarray(cam, float)
    fwd = np.asarray(tgt, float) - cam; fwd /= np.linalg.norm(fwd)
    half = math.radians(fov_deg / 2) + math.atan(aspect * math.tan(math.radians(fov_deg / 2))) + 0.15
    cos_half = math.cos(min(half, math.pi))
    kept, culled = [], 0
    for it in items:
        c = it.matrix[:3, 3]
        # merged/static meshes have baked world coords: use mesh centroid approx via bounds
        if np.allclose(it.matrix, np.eye(4)):
            c = (it.mesh.pos.min(0) + it.mesh.pos.max(0)) / 2
            radius = np.linalg.norm(it.mesh.pos.max(0) - it.mesh.pos.min(0)) / 2
        else:
            radius = 3.0
        d = c - cam; dist = np.linalg.norm(d)
        if dist < radius + 1.0 or np.dot(d / max(dist, 1e-9), fwd) > cos_half - radius / max(dist, 1.0):
            kept.append(it)
        else:
            culled += 1
    return kept, culled


def add_label(img, text):
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", im.width // 18)
    tw = d.textlength(text, font=font)
    x, y = (im.width - tw) / 2, im.height - im.height // 7
    d.rounded_rectangle([x - 18, y - 10, x + tw + 18, y + font.size + 14], 12, fill=(20, 20, 24))
    d.rectangle([x - 18, y - 10, x - 10, y + font.size + 14], fill=(255, 212, 0))
    d.text((x, y), text, font=font, fill=(255, 255, 255))
    return np.asarray(im)


def main(frames=120, fps=30):
    W, H = 1080, 1920
    r = Renderer(W, H, supersample=1.0); r.dynamic = True; r.shadow_every = 2
    env_arr = np.asarray(Image.open(f"{HERE}/env_equirect_1024.png").convert("RGBA"))
    r.set_env_texture("hdri_env", env_arr)
    env = Environment(); env.shadow_radius = 16.0; env.fog_density = 0.008
    out = f"{HERE}/benchmark_world_1080x1920.mp4"
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                             "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    times, tris, culled_total, items_n = [], 0, 0, 0
    t_start = time.time()
    for f in range(frames):
        t = f / fps
        st = t if t < 2.2 else 2.2 + (t - 2.2) * 0.35 if t < 3.4 else 2.62 + (t - 3.4)
        t0 = time.time()
        items = frame_items(st)
        cam, tgt = spidercam(st)
        items, culled = cull(items, cam, tgt)
        culled_total += culled; items_n = len(items)
        tris = sum(it.mesh.tri_count for it in items)
        img = r.render(items, [], cam, tgt, 44, env, st, shadow_center=tgt)
        if 2.2 < t < 3.4:
            img = add_label(img, "SEDAN")
        proc.stdin.write(img.tobytes())
        times.append(time.time() - t0)
        if f in (15, 75, 110):
            Image.fromarray(img).save(f"{HERE}/benchmark_world_f{f:03d}_1080x1920.png")
    proc.stdin.close(); proc.wait()
    total = time.time() - t_start
    steady = times[5:]
    result = dict(frames=frames, res=f"{W}x{H}", items=items_n, tris=int(tris),
                  culled_per_frame=round(culled_total / frames, 1),
                  avg_s=round(float(np.mean(steady)), 3), worst_s=round(float(np.max(steady)), 3),
                  avg_all_s=round(float(np.mean(times)), 3), total_s=round(total, 1),
                  peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
                  load_avg=os.getloadavg())
    print(json.dumps(result, indent=1))
    json.dump(result, open(f"{HERE}/benchmark_world_result.json", "w"), indent=1)


if __name__ == "__main__":
    main()
