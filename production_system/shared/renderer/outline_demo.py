"""Yellow-outline demo: sedan + dog + human, selective + all, timed.

Stills 1080x1920 (ss=1.25, production setting) for: none / sedan / dog /
human / all.  Benchmarks each condition on the identical posed scene
(median of 5 after warmup).  Clip 540x960, 120f @30fps: outline cycles
dog -> human -> sedan -> all while dog/human walk (skinned tracking proof).

Run: xvfb-run -a ~/workspace/tools/renderer-venv/bin/python outline_demo.py [--clip]
"""
import os, sys, time, json, subprocess
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hybrid_render import build_items, load_glb, ground_item, materials_from_glb
from skinning import SkinnedGLB
from engine2 import Renderer, Item, Environment
from geometry import Mesh, mat_translate, mat_rot_y, mat_scale
from outline import OutlinePass, OutlineTarget

SEDAN = os.path.expanduser("~/workspace/tools/assets-test/models/executive-sedan.glb")
DOG = os.path.expanduser("~/workspace/3d_animation/production_system_v6/animals/assets/afk_dog.glb")
HUMAN = os.path.expanduser("~/workspace/3d_animation/production_system_v6/human_fixed/human_male_young_walk.glb")

CAM, TARGET, FOV = (6.3, 2.6, -9.6), (-0.2, 0.45, 0.1), 42

# ---------------------------------------------------------------- scene
_sedan = build_items(SEDAN, rot_y=0.35)
_off = mat_translate(0.15, 0, 0.9)
SEDAN_ITEMS = [Item(it.mesh, it.material, _off @ it.matrix) for it in _sedan]
GROUND = ground_item()

_dog_sk = SkinnedGLB(DOG)
_dog_mat = load_glb(DOG)[0][1]
_hum_sk = SkinnedGLB(HUMAN)
_hum_mats = materials_from_glb(HUMAN)
_hum_anim = _hum_sk.g.animations[0].name


def dog_items(t):
    m = mat_translate(0.55, 0, -2.85) @ mat_rot_y(1.05) @ mat_scale(0.32)
    return [Item(Mesh(p, n, uv if uv is not None else np.zeros((len(p), 2), np.float32),
                      idx, "dog"), _dog_mat, m)
            for p, n, uv, idx, _ in _dog_sk.pose("Walk", t)]


def human_items(t):
    m = mat_translate(2.25, 0, -2.3) @ mat_rot_y(0.55) @ mat_scale(1.15)
    return [Item(Mesh(p, n, uv if uv is not None else np.zeros((len(p), 2), np.float32),
                      idx, "human"),
                 _hum_mats[mi] if mi is not None else _hum_mats[0], m)
            for p, n, uv, idx, mi in _hum_sk.pose(_hum_anim, t)]


def scene(t=0.45):
    dog, hum = dog_items(t), human_items(t)
    return SEDAN_ITEMS + dog + hum + [GROUND], dog, hum


def targets(cond, dog, hum, px):
    """px = outline width in supersampled pixels."""
    t = []
    if cond in ("sedan", "all"):
        t += [OutlineTarget(it, width=px * 0.72) for it in SEDAN_ITEMS]
    if cond in ("dog", "all"):
        t += [OutlineTarget(it, width=px, dynamic=True) for it in dog]
    if cond in ("human", "all"):
        t += [OutlineTarget(it, width=px, dynamic=True) for it in hum]
    return t


# ---------------------------------------------------------------- stills + bench
def stills_and_bench():
    items, dog, hum = scene()
    tris = sum(it.mesh.tri_count for it in items)
    print(f"scene items={len(items)} tris={tris}")
    r = Renderer(1080, 1920, supersample=1.25)
    env = Environment(); env.shadow_radius = 8.0; env.fog_density = 0.004
    outline = OutlinePass(mode="pixels", width=6).attach(r)
    results = {}
    imgs = {}
    # interleaved rounds so machine-load drift hits every condition equally
    conds = ("none", "sedan", "dog", "human", "all")
    times = {c: [] for c in conds}
    for rnd in range(7):
        for cond in conds:
            outline.set_items(targets(cond, dog, hum, px=6))
            t0 = time.perf_counter()
            img = r.render(items, [], CAM, TARGET, FOV, env, 0.45,
                           shadow_center=(0, 0.4, 0))
            if rnd >= 2:
                times[cond].append(time.perf_counter() - t0)
            imgs[cond] = img
    for cond in conds:
        med = float(np.median(times[cond]))
        results[cond] = med
        out = f"{HERE}/outline_{cond}_1080x1920.png"
        Image.fromarray(imgs[cond]).save(out)
        print(f"{cond:6s} median {med:.3f}s/frame  -> {os.path.basename(out)}")
    base = results["none"]
    for cond in ("sedan", "dog", "human", "all"):
        d = results[cond] - base
        print(f"added cost {cond:6s}: {d*1000:+.1f} ms/frame ({d/base*100:+.1f}%)")

    # colour preservation: interior must be untouched, ring near #FFD400
    a = imgs["none"].astype(int); b = imgs["all"].astype(int)
    changed = (np.abs(a - b).max(axis=2) > 12)
    yellow = (b[:, :, 0] > 200) & (b[:, :, 1] > 150) & (b[:, :, 1] < 245) & (b[:, :, 2] < 90)
    med_col = np.median(b[yellow], axis=0).tolist() if yellow.any() else None
    core = b[yellow]; sat = core[:, 0] - core[:, 1]
    core_col = np.median(core[sat >= np.percentile(sat, 75)], axis=0).tolist()
    print(f"pixels changed by outline(all): {changed.mean()*100:.2f}%  "
          f"strong-yellow px: {int(yellow.sum())}  median ring colour RGB={med_col} "
          f"core ring RGB={core_col} (target #FFD400 = 255,212,0; median incl. bloom halo)")
    json.dump({"tris": tris, "median_s_per_frame_1080x1920_ss1.25": results,
               "added_ms": {k: (v - base) * 1000 for k, v in results.items()},
               "changed_pct_all": float(changed.mean() * 100),
               "ring_median_rgb": med_col, "ring_core_rgb": core_col},
              open(f"{HERE}/outline_benchmark.json", "w"), indent=1)


# ---------------------------------------------------------------- clip
def clip():
    r = Renderer(540, 960, supersample=1.0); r.dynamic = True
    env = Environment(); env.shadow_radius = 8.0; env.fog_density = 0.004
    outline = OutlinePass(mode="pixels", width=5).attach(r)
    conds = ["dog", "human", "sedan", "all"]
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", "540x960", "-r", "30", "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         f"{HERE}/outline_demo_540x960.mp4"], stdin=subprocess.PIPE)
    times = []
    for f in range(120):
        t = f / 30.0
        items, dog, hum = scene(t)
        cond = conds[f // 30]
        outline.set_items(targets(cond, dog, hum, px=5))
        t0 = time.perf_counter()
        img = r.render(items, [], CAM, TARGET, FOV, env, t,
                       shadow_center=(0, 0.4, 0))
        times.append(time.perf_counter() - t0)
        im = Image.fromarray(img)
        d = ImageDraw.Draw(im)
        d.rectangle([8, 8, 8 + 11 * len(cond) + 16, 34], fill=(0, 0, 0))
        d.text((16, 13), f"OUTLINE: {cond.upper()}", fill=(255, 212, 0))
        proc.stdin.write(np.asarray(im).tobytes())
        if f in (15, 45, 75, 105):
            im.save(f"{HERE}/outline_clip_f{f:03d}.png")
    proc.stdin.close(); proc.wait()
    print(f"clip 540x960: render median {np.median(times[3:])*1000:.0f} ms/frame "
          f"(excl. skinning/encode)")


if __name__ == "__main__":
    stills_and_bench()
    if "--clip" in sys.argv:
        clip()
