"""Quality V2 assets for Project 005 Yakhchal validation tests.
Procedural textures/geometry + articulated MPFB2 human with historical clothing.
Reuses prod.py geometry/human loader and env_assets mountains; renderer_v2 shading.
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.expanduser("~/workspace/3d_animation/projects/shared_prod"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prod import *          # geometry helpers, Human, merge_items, synth_sfx, Mesh, Item...
import env_assets
from renderer_v2 import Renderer as RendererV2, Environment as EnvV2
from skinning import slerp, sample_track, trs_matrix

# ---------------------------------------------------------------- textures
def _smooth_noise(S, cells, rng, amp=1.0):
    small = rng.normal(0, amp, (cells, cells)).astype(np.float32)
    im = Image.fromarray(((small - small.min()) / (np.ptp(small) + 1e-9) * 255).astype(np.uint8))
    im = im.resize((S, S), Image.BICUBIC).filter(ImageFilter.GaussianBlur(S / cells * 0.35))
    return (np.asarray(im, np.float32) / 255.0 - 0.5) * 2 * amp

def _fbm(S, rng, octaves=((4, 1.0), (8, 0.55), (16, 0.3), (32, 0.16), (64, 0.08))):
    out = np.zeros((S, S), np.float32)
    for cells, amp in octaves:
        out += _smooth_noise(S, cells, rng, amp)
    return out

def _tex(name, arr):
    return (name, np.ascontiguousarray(np.clip(arr, 0, 255).astype(np.uint8)))

def brick_v2(name="brick_v2", base=(206, 172, 124), mortar=(168, 138, 100), seed=7, S=1024):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = mortar; img[..., 3] = 255
    bh, bw = 46, 128
    for row in range(S // bh + 1):
        off = (row % 2) * bw // 2
        for col in range(-1, S // bw + 2):
            x0, y0 = col * bw + off, row * bh
            tone = rng.uniform(0.92, 1.05)
            c = np.array(base, float) * tone * rng.uniform(0.97, 1.03, 3)
            # slight hue drift: some bricks redder / greyer
            c[0] *= rng.uniform(0.985, 1.03); c[2] *= rng.uniform(0.96, 1.02)
            xa, xb = max(x0 + 4, 0), min(x0 + bw - 4, S)
            ya, yb = max(y0 + 4, 0), min(y0 + bh - 4, S)
            if xb <= xa or yb <= ya: continue
            img[ya:yb, xa:xb, :3] = c
            img[ya:ya+3, xa:xb, :3] *= 1.10          # top edge light (fake AO/bevel)
            img[yb-4:yb, xa:xb, :3] *= 0.82          # bottom shadow
            img[ya:yb, xa:xa+3, :3] *= 1.04
            img[ya:yb, xb-3:xb, :3] *= 0.90
    # large-scale staining + fine grain + pitting + straw
    img[..., :3] *= (1 + _fbm(S, rng, ((3, .10), (6, .07), (12, .04)))[..., None])
    img[..., :3] += rng.normal(0, 6, (S, S, 1))
    img[..., :3] += _fbm(S, rng, ((64, 7), (128, 4)))[..., None]
    for _ in range(9000):
        x, y = rng.integers(0, S, 2)
        img[y, x, :3] *= rng.uniform(0.62, 1.28)
    for _ in range(700):  # straw flecks
        x, y = rng.integers(0, S, 2); ln = rng.integers(4, 14)
        img[y, x:min(x+ln, S), :3] = img[y, x, :3] * 0.55 + np.array([232, 204, 140]) * 0.45
    for _ in range(26):   # hairline cracks
        x, y = rng.uniform(0, S, 2); ang = rng.uniform(0, 6.28)
        for _ in range(rng.integers(30, 110)):
            ang += rng.normal(0, 0.3); x += math.cos(ang) * 2.4; y += math.sin(ang) * 2.4
            img[int(y) % S, int(x) % S, :3] *= 0.72
    return _tex(name, img)

def sand_v2(name="sand_v2", base=(222, 192, 142), seed=4, S=1024):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = base; img[..., 3] = 255
    warp = _fbm(S, rng, ((4, 26), (8, 12))) 
    yy, xx = np.mgrid[0:S, 0:S]
    ripple = np.sin((yy + warp) * 0.55) * 0.5 + np.sin((yy + warp) * 0.16 + 1.7) * 0.5
    img[..., :3] *= (1 + ripple[..., None] * 0.028)
    img[..., :3] *= (1 + _fbm(S, rng, ((3, .09), (7, .06), (18, .035), (48, .02)))[..., None])
    img[..., :3] += rng.normal(0, 7, (S, S, 1))
    for _ in range(2600):  # pebbles / dark grains
        x, y = rng.integers(0, S, 2); r = rng.integers(1, 4)
        img[max(y-r,0):y+r, max(x-r,0):x+r, :3] *= rng.uniform(0.78, 1.12)
    return _tex(name, img)

def earth_v2(name="earth_v2", base=(198, 166, 120), seed=6, S=1024):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = base; img[..., 3] = 255
    img[..., :3] *= (1 + _fbm(S, rng, ((3, .13), (6, .09), (14, .05), (40, .03)))[..., None])
    img[..., :3] += rng.normal(0, 8, (S, S, 1))
    for _ in range(160):  # embedded stones with highlight/shadow
        x, y = rng.integers(6, S-6, 2); r = rng.integers(3, 11)
        img[y-r:y+r, x-r:x+r, :3] *= rng.uniform(0.78, 1.12)
        img[y-r:y-r+2, x-r:x+r, :3] *= 1.12; img[y+r-2:y+r, x-r:x+r, :3] *= 0.8
    for _ in range(60):   # dry cracks
        x, y = rng.uniform(0, S, 2); ang = rng.uniform(0, 6.28)
        for _ in range(rng.integers(20, 80)):
            ang += rng.normal(0, 0.45); x += math.cos(ang) * 3; y += math.sin(ang) * 3
            img[int(y) % S, int(x) % S, :3] *= 0.7
    return _tex(name, img)

def stone_v2(name="stone_v2", base=(178, 166, 148), seed=8, S=512):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = base; img[..., 3] = 255
    img[..., :3] *= (1 + _fbm(S, rng, ((4, .12), (10, .08), (28, .045), (70, .025)))[..., None])
    img[..., :3] += rng.normal(0, 7, (S, S, 1))
    for _ in range(2400):
        x, y = rng.integers(0, S, 2); img[y, x, :3] *= rng.uniform(0.7, 1.2)
    return _tex(name, img)

def fabric_v2(name, base, seed=3, S=512, trim=None):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = base; img[..., 3] = 255
    yy, xx = np.mgrid[0:S, 0:S]
    weave = (np.sin(xx * 3.1) + np.sin(yy * 3.1)) * 0.022
    folds = np.sin(xx / S * math.pi * 2 * 7 + _fbm(S, rng, ((3, 1.2),))) * 0.075
    img[..., :3] *= (1 + weave[..., None] + folds[..., None])
    img[..., :3] *= (1 + _fbm(S, rng, ((5, .05), (16, .03)))[..., None])
    img[..., :3] += rng.normal(0, 4, (S, S, 1))
    # woven trim bands near hem (optional)
    for band_y in ((S-46, S-30) if trim else ()):
        img[band_y:band_y+7, :, :3] = trim
        for x in range(0, S, 32):
            img[band_y-8:band_y, x:x+10, :3] = np.array(trim) * 0.85
    return _tex(name, img)

def ice_v2(name="ice_v2", seed=11, S=1024):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., 3] = 255
    depth = _fbm(S, rng, ((3, .5), (6, .35), (12, .22), (28, .12)))
    deep = np.array([116, 176, 214], float); pale = np.array([224, 244, 252], float)
    f = np.clip(0.5 + depth, 0, 1)[..., None]
    img[..., :3] = deep * (1 - f) + pale * f
    # cloudy white inclusions
    cloud = np.clip(_fbm(S, rng, ((5, .8), (11, .5))) - 0.25, 0, 1)
    img[..., :3] = img[..., :3] * (1 - cloud[..., None] * .55) + 248 * cloud[..., None] * .55
    # internal fracture planes: bright branching walks + dark shadow line beside
    for _ in range(90):
        x, y = rng.uniform(0, S, 2); ang = rng.uniform(0, 6.28)
        wdt = rng.choice([1, 1, 2])
        for _ in range(rng.integers(40, 220)):
            ang += rng.normal(0, 0.22); x += math.cos(ang) * 2.6; y += math.sin(ang) * 2.6
            xi, yi = int(x) % S, int(y) % S
            img[yi:yi+wdt, xi:xi+wdt, :3] = img[yi:yi+wdt, xi:xi+wdt, :3] * .25 + np.array([245,252,255]) * .75
            img[(yi+2) % S, xi, :3] *= 0.78
    # trapped bubbles
    for _ in range(2600):
        x, y = rng.integers(2, S-2, 2); r = rng.integers(1, 4)
        img[y-r:y+r, x-r:x+r, :3] = img[y-r:y+r, x-r:x+r, :3] * .4 + 250 * .6
    img[..., :3] += rng.normal(0, 3.5, (S, S, 1))
    return _tex(name, img)

def frost_v2(name="frost_v2", seed=13, S=1024):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., 3] = 255
    base = np.array([198, 228, 244], float)
    img[..., :3] = base
    img[..., :3] *= (1 + _fbm(S, rng, ((4, .07), (10, .05), (30, .03)))[..., None])
    # fern-like crystal growths
    for _ in range(240):
        x, y = rng.uniform(0, S, 2); ang = rng.uniform(0, 6.28)
        for step in range(rng.integers(24, 90)):
            ang += rng.normal(0, 0.16); x += math.cos(ang) * 2.0; y += math.sin(ang) * 2.0
            xi, yi = int(x) % S, int(y) % S
            img[yi, xi, :3] = (250, 253, 255)
            if step % 6 == 0:  # side branches
                for sgn in (-1, 1):
                    bx, by = x, y; ba = ang + sgn * 0.9
                    for _ in range(rng.integers(4, 14)):
                        bx += math.cos(ba) * 1.8; by += math.sin(ba) * 1.8
                        img[int(by) % S, int(bx) % S, :3] = (242, 250, 255)
    for _ in range(9000):
        x, y = rng.integers(0, S, 2); img[y, x, :3] = (255, 255, 255)
    return _tex(name, img)

def palm_leaf_v2(name="palm_leaf_v2", seed=5, S=512):
    """Alpha frond texture: central rib along +x, leaflets angled toward tip."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cy = S // 2
    for i in range(46):
        x = 14 + i * (S - 30) / 46
        frac = i / 46
        ln = (S * 0.46) * math.sin(math.pi * min(0.12 + frac * 0.95, 1.0)) * rng.uniform(0.85, 1.05)
        for sgn in (-1, 1):
            tipx = x + ln * 0.52; tipy = cy + sgn * ln * 0.86
            g = int(rng.uniform(68, 108)); col = (int(g * 0.58), g, int(g * 0.46), 255)
            d.line([(x, cy), (tipx, tipy)], fill=col, width=max(2, int(7 * (1 - frac * 0.6))))
            # lighter midrib of leaflet
            d.line([(x, cy), (tipx, tipy)], fill=(col[0]+26, col[1]+30, col[2]+18, 200), width=1)
    d.line([(0, cy), (S, cy)], fill=(112, 96, 58, 255), width=9)
    d.line([(0, cy-3), (S, cy-3)], fill=(146, 128, 82, 255), width=3)
    return (name, np.ascontiguousarray(np.asarray(im).astype(np.uint8)))

def trunk_v2(name="trunk_v2", seed=9, S=512):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = (128, 102, 72); img[..., 3] = 255
    yy, xx = np.mgrid[0:S, 0:S]
    rings = np.sin(yy * 0.62 + _fbm(S, rng, ((4, 2.0),))) 
    img[..., :3] *= (1 + rings[..., None] * 0.16)
    # diamond leaf-scar pattern
    dia = (np.abs(((xx + yy) % 64) - 32) + np.abs(((xx - yy) % 64) - 32)) < 26
    img[dia, :3] *= 0.86
    img[..., :3] *= (1 + _fbm(S, rng, ((5, .1), (18, .05)))[..., None])
    img[..., :3] += rng.normal(0, 8, (S, S, 1))
    return _tex(name, img)

def wood_v2(name="wood_v2", seed=9, S=512):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = (122, 88, 56); img[..., 3] = 255
    yy, xx = np.mgrid[0:S, 0:S]
    grain = np.sin(xx * 0.9 + _fbm(S, rng, ((3, 6.0), (8, 2.5))) * 3.0)
    img[..., :3] *= (1 + grain[..., None] * 0.13)
    img[..., :3] *= (1 + _fbm(S, rng, ((4, .08), (14, .04)))[..., None])
    img[..., :3] += rng.normal(0, 6, (S, S, 1))
    for _ in range(12):  # knots
        x, y = rng.integers(10, S-10, 2)
        for r in range(9, 0, -2):
            img[y-r:y+r, x-r:x+r, :3] *= 0.93
    return _tex(name, img)

def clay_v2(name="clay_v2", base=(168, 102, 64), seed=15, S=512):
    rng = np.random.default_rng(seed)
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = base; img[..., 3] = 255
    yy, xx = np.mgrid[0:S, 0:S]
    img[..., :3] *= (1 + np.sin(yy * 1.4)[..., None] * 0.035)   # throwing rings
    img[..., :3] *= (1 + _fbm(S, rng, ((4, .09), (12, .05), (36, .025)))[..., None])
    img[..., :3] += rng.normal(0, 6, (S, S, 1))
    # painted band
    img[int(S*.30):int(S*.30)+16, :, :3] = (96, 52, 40)
    img[int(S*.30)+22:int(S*.30)+28, :, :3] = (224, 196, 150)
    return _tex(name, img)

def blob_tex(name="blob_shadow", S=256):
    yy, xx = np.mgrid[0:S, 0:S]
    d = np.sqrt(((xx - S/2) / (S/2))**2 + ((yy - S/2) / (S/2))**2)
    a = np.clip(1 - d, 0, 1) ** 1.7 * 255
    img = np.zeros((S, S, 4), np.uint8); img[..., 3] = a.astype(np.uint8)
    return (name, np.ascontiguousarray(img))

def MAT(color, tex=None, rep=(1, 1), rough=0.9, bump=0.0, fresnel=1.0, translucency=0.0,
        spec=1.0, ripple=0.0, reflect=1.0, **kw):
    m = Material(color=color, roughness=rough, texture=tex, tex_repeat=rep, **kw)
    m.bump_strength = bump; m.fresnel_strength = fresnel; m.translucency = translucency
    m.spec_boost = spec; m.ripple = ripple; m.reflect_strength = reflect
    return m

TEX = {}
def tex(key):
    if key not in TEX:
        TEX[key] = {
            "brick": brick_v2(base=(202, 174, 132), mortar=(176, 150, 114)), "brick_d": brick_v2("brick_v2d", (188, 158, 118), (162, 134, 100), 17),
            "plaster": brick_v2("plaster_v2", (222, 198, 158), (206, 182, 140), 23),
            "sand": sand_v2(), "earth": earth_v2(), "stone": stone_v2(),
            "ice": ice_v2(), "frost": frost_v2(), "leaf": palm_leaf_v2(),
            "trunk": trunk_v2(), "wood": wood_v2(), "clay": clay_v2(),
            "clay2": clay_v2("clay_v2b", (146, 88, 58), 19), "blob": blob_tex(),
        }[key]
    return TEX[key]

# ---------------------------------------------------------------- geometry v2
def _smooth_normals(mesh):
    n = np.zeros_like(mesh.pos)
    tri_idx = mesh.idx.reshape(-1, 3)
    tri = mesh.pos[tri_idx]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for k in range(3):
        np.add.at(n, tri_idx[:, k], fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
    mesh.norm = (n / ln).astype(np.float32)
    return mesh

def grid_box(w, h, d, nx=7, ny=5, nz=5, jitter=0.0, chamfer=0.0, seed=2, name="gridbox"):
    """Subdivided box, vertices pulled in near edges (chamfer) + noise jitter.
    Smooth normals => rounded/chipped read instead of razor primitive."""
    rng = np.random.default_rng(seed)
    pos, uv, idx = [], [], []
    faces = [  # (normal axis, sign, u axis, v axis, nu, nv, size_u, size_v, depth)
        (2, 1, 0, 1, nx, ny, w, h, d/2), (2, -1, 0, 1, nx, ny, w, h, d/2),
        (0, 1, 2, 1, nz, ny, d, h, w/2), (0, -1, 2, 1, nz, ny, d, h, w/2),
        (1, 1, 0, 2, nx, nz, w, d, h/2), (1, -1, 0, 2, nx, nz, w, d, h/2)]
    for axis, sign, ua, va, nu, nv, su, sv, depth in faces:
        base = len(pos)
        for j in range(nv + 1):
            for i in range(nu + 1):
                fu, fv = i / nu, j / nv
                p = np.zeros(3)
                p[ua] = (fu - 0.5) * su; p[va] = (fv - 0.5) * sv; p[axis] = sign * depth
                # chamfer: pull depth in near u/v borders
                eu = min(fu, 1 - fu) * su; ev = min(fv, 1 - fv) * sv
                e = min(eu, ev)
                if chamfer > 0 and e < chamfer:
                    p[axis] -= sign * (chamfer - e) * 0.85
                    p[ua] *= 1 - (chamfer - e) / max(su, 1e-6) * 0.5
                    p[va] *= 1 - (chamfer - e) / max(sv, 1e-6) * 0.5
                if jitter > 0 and 0 < i < nu and 0 < j < nv:
                    p[axis] += sign * rng.normal(0, jitter)
                pos.append(tuple(p)); uv.append((fu, fv))
        for j in range(nv):
            for i in range(nu):
                a = base + j * (nu + 1) + i; b = a + nu + 1
                if sign > 0: idx += [a, a+1, b, a+1, b+1, b]
                else: idx += [a, b, a+1, a+1, b, b+1]
    m = Mesh(np.array(pos, np.float32), np.zeros((len(pos), 3), np.float32),
             np.array(uv, np.float32), np.array(idx, np.uint32), name)
    return _smooth_normals(m)

def displaced_ground(size=170, seg=72, amp=1.5, flat_r=24.0, seed=8, name="ground"):
    rng = np.random.default_rng(seed)
    h_small = rng.normal(0, 1, (13, 13)).astype(np.float32)
    him = Image.fromarray(((h_small - h_small.min()) / np.ptp(h_small) * 255).astype(np.uint8))
    him = him.resize((seg + 1, seg + 1), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    hgt = (np.asarray(him, np.float32) / 255 - 0.5) * 2
    pos, uv, idx = [], [], []
    for j in range(seg + 1):
        for i in range(seg + 1):
            x = (i / seg - 0.5) * size; z = (j / seg - 0.5) * size
            r = math.hypot(x, z + 2)
            f = np.clip((r - flat_r) / 26.0, 0, 1) ** 1.6
            y = hgt[j, i] * amp * f - 0.02
            pos.append((x, y, z)); uv.append((i / seg, j / seg))
    for j in range(seg):
        for i in range(seg):
            a = j * (seg + 1) + i; b = a + seg + 1
            idx += [a, b, a+1, a+1, b, b+1]
    m = Mesh(np.array(pos, np.float32), np.zeros((len(pos), 3), np.float32),
             np.array(uv, np.float32), np.array(idx, np.uint32), name)
    return _smooth_normals(m)

def ribbon(points, widths, name="ribbon"):
    """Double-sided ribbon along 3D points; uv.x along length."""
    pts = [np.asarray(p, float) for p in points]
    pos, uv, idx = [], [], []
    for i, p in enumerate(pts):
        if i == 0: tang = pts[1] - pts[0]
        elif i == len(pts) - 1: tang = pts[-1] - pts[-2]
        else: tang = pts[i+1] - pts[i-1]
        tang /= max(np.linalg.norm(tang), 1e-9)
        side = np.cross(tang, [0, 1, 0])
        if np.linalg.norm(side) < 1e-6: side = np.array([1, 0, 0.])
        side /= np.linalg.norm(side)
        # droop the leaflet plane: tilt side vector downward at edges handled by width
        w = widths[i] / 2
        pos += [tuple(p - side * w), tuple(p + side * w)]
        u = i / (len(pts) - 1)
        uv += [(u, 0), (u, 1)]
    for i in range(len(pts) - 1):
        a = i * 2
        idx += [a, a+1, a+2, a+1, a+3, a+2, a, a+2, a+1, a+1, a+2, a+3]
    m = Mesh(np.array(pos, np.float32), np.zeros((len(pos), 3), np.float32),
             np.array(uv, np.float32), np.array(idx, np.uint32), name)
    m.norm[:] = (0, 1, 0)
    return m

def blob_shadow(rx, rz, opacity=0.42):
    m = MAT("#1a140e", tex("blob"), rough=1.0, alpha=opacity)
    return Item(plane(rx * 2, rz * 2), m, T(0, 0.025, 0), cast_shadow=False, depth_write=False)

def place2(items, matrix):
    return [Item(it.mesh, it.material, matrix @ it.matrix, cast_shadow=it.cast_shadow,
                 transparent=it.transparent, depth_write=it.depth_write) for it in items]

# ---------------------------------------------------------------- ice / water
_m_ice = None; _m_ice_core = None; _m_frost_top = None
def ice_materials():
    global _m_ice, _m_ice_core, _m_frost_top
    if _m_ice is None:
        _m_ice = MAT("#e8f6fd", tex("ice"), rough=0.16, bump=0.55, fresnel=1.6,
                     translucency=0.85, spec=2.2, reflect=2.2, alpha=0.975, clearcoat=0.7,
                     emissive="#7fb8d8", emissive_strength=0.05)
        _m_ice_core = MAT("#a8d8f2", tex("ice"), rough=0.4, translucency=0.9, alpha=0.34,
                          emissive="#6fb4dc", emissive_strength=0.22)
        _m_frost_top = MAT("#ffffff", tex("frost"), rough=0.62, bump=0.8, translucency=0.5,
                           spec=1.2, alpha=0.97)
    return _m_ice, _m_ice_core, _m_frost_top

_ice_mesh_cache = {}
def ice_block_v2(w=0.66, h=0.44, d=0.44, seed=2):
    key = (w, h, d, seed)
    if key not in _ice_mesh_cache:
        _ice_mesh_cache[key] = grid_box(w, h, d, 8, 6, 6, jitter=0.006, chamfer=0.075, seed=seed)
    m_ice, m_core, m_frost = ice_materials()
    items = [Item(_ice_mesh_cache[key], m_ice, np.eye(4)),
             Item(grid_box(w*.78, h*.7, d*.78, 5, 4, 4, jitter=0.01, chamfer=0.06, seed=seed+9),
                  m_core, np.eye(4), cast_shadow=False),
             # frosted top cap, slightly domed by jitter
             Item(grid_box(w*.94, 0.03, d*.94, 7, 1, 5, jitter=0.005, chamfer=0.04, seed=seed+4),
                  m_frost, T(0, h/2 + 0.004, 0), cast_shadow=False)]
    return items

def water_material():
    return MAT("#8fb8c8", None, rough=0.12, fresnel=1.9, translucency=0.25, spec=2.6,
               ripple=0.34, reflect=1.9, alpha=0.92, clearcoat=0.8)

def ice_sheet(w, d, seed=3):
    """Frost sheet with crystalline texture; alpha edge via frost tex on plane grid."""
    m = MAT("#ffffff", tex("frost"), rep=(3.0, 2.0), rough=0.24, bump=1.0, fresnel=1.3,
            translucency=0.7, spec=1.8, reflect=1.7, alpha=0.96, clearcoat=0.4)
    # subdivided plane with slight height noise
    seg_x, seg_z = 26, 14
    rng = np.random.default_rng(seed)
    pos, uv, idx = [], [], []
    for j in range(seg_z + 1):
        for i in range(seg_x + 1):
            x = (i / seg_x - .5) * w; z = (j / seg_z - .5) * d
            y = rng.normal(0, 0.006) + 0.012 * math.sin(i * 1.7) * math.cos(j * 2.3)
            pos.append((x, y, z)); uv.append((i / seg_x, j / seg_z))
    for j in range(seg_z):
        for i in range(seg_x):
            a = j * (seg_x + 1) + i; b = a + seg_x + 1
            idx += [a, b, a+1, a+1, b, b+1]
    mesh = Mesh(np.array(pos, np.float32), np.zeros((len(pos), 3), np.float32),
                np.array(uv, np.float32), np.array(idx, np.uint32), "ice_sheet")
    _smooth_normals(mesh)
    return [Item(mesh, m, np.eye(4), cast_shadow=False)]

# ---------------------------------------------------------------- palm v2
_leaf_mat = None; _leaf_mat2 = None; _trunk_mat = None
def palm_v2(x, z, h=6.0, seed=1, sway=0.0):
    global _leaf_mat, _leaf_mat2, _trunk_mat
    if _leaf_mat is None:
        _leaf_mat = MAT("#ffffff", tex("leaf"), rough=0.85, alpha_test=0.32,
                        translucency=0.55, bump=0.3)
        _leaf_mat2 = MAT("#d8e8c8", tex("leaf"), rough=0.85, alpha_test=0.32,
                         translucency=0.55, bump=0.3)
        _trunk_mat = MAT("#c8b096", tex("trunk"), rep=(2, 5), rough=1.0, bump=0.9)
    rng = np.random.default_rng(seed)
    items = []
    lean = rng.uniform(0.35, 0.85); la = rng.uniform(0, 6.28)
    pts = []
    for i in range(7):
        f = i / 6
        pts.append(np.array([x + math.cos(la) * lean * f * f, h * f,
                             z + math.sin(la) * lean * f * f]))
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        r0 = 0.21 - i * 0.016
        items.append(Item(tube(tuple(a), tuple(b), r0, 9), _trunk_mat, np.eye(4)))
    # root flare
    items.append(Item(cyl(0.34, 0.20, 0.5, 9), _trunk_mat, T(x, 0, z)))
    top = pts[-1]
    # crown bulb + dead frond skirt
    items.append(Item(sphere(0.30, 12, 9), _trunk_mat, T(*top) @ S(1, 0.8, 1)))
    for k in range(9):
        a = k / 9 * 2 * math.pi + rng.uniform(-.1, .1)
        d = np.array([math.cos(a), 0, math.sin(a)])
        p = [top + np.array([0, -0.05, 0]), top + d * 0.8 + [0, -0.55, 0],
             top + d * 1.25 + [0, -1.25, 0]]
        items.append(Item(ribbon(p, [0.5, 0.62, 0.3]), MAT("#a8894e", tex("leaf"), rough=1.0, alpha_test=0.32), np.eye(4), cast_shadow=False))
    n_frond = 19
    for k in range(n_frond):
        a = k / n_frond * 2 * math.pi + rng.uniform(-0.14, 0.14)
        tier = k % 3
        lift = [0.95, 0.55, 0.18][tier] * rng.uniform(0.85, 1.15)
        length = rng.uniform(2.5, 3.1)
        d = np.array([math.cos(a), 0, math.sin(a)])
        sw = math.sin(sway * 1.3 + k * 1.7) * 0.05
        pts_f = []
        for i in range(6):
            f = i / 5
            pts_f.append(top + np.array([0, 0.16, 0]) + d * (length * f)
                         + np.array([0, lift * math.sin(f * math.pi * 0.72) - 1.15 * f * f + sw * f, 0]))
        widths = [0.16, 0.85, 1.15, 1.05, 0.72, 0.22]
        items.append(Item(ribbon(pts_f, widths), _leaf_mat if k % 2 else _leaf_mat2, np.eye(4)))
    # date clusters: many small spheres merged
    date_items = []
    m_date = MAT("#c47c2c", None, rough=0.55, spec=1.3)
    for c in range(2):
        a = rng.uniform(0, 6.28)
        cen = top + np.array([0.38 * math.cos(a), -0.42, 0.38 * math.sin(a)])
        for i in range(22):
            off = np.array([rng.normal(0, .11), -abs(rng.normal(0, .20)), rng.normal(0, .11)])
            date_items.append(Item(sphere(0.055, 7, 6), m_date, T(*(cen + off)) @ S(1, 1.35, 1)))
    items += merge_items(date_items)
    items.append(place2([blob_shadow(1.7, 1.7, 0.34)], T(x, 0, z))[0])
    return items

def grass_tufts(spots, seed=4):
    rng = np.random.default_rng(seed)
    m = MAT("#b8a86a", tex("leaf"), rough=1.0, alpha_test=0.3, translucency=0.4)
    items = []
    for (x, z) in spots:
        for k in range(3):
            a = rng.uniform(0, 6.28); s = rng.uniform(0.35, 0.62)
            d = np.array([math.cos(a), 0, math.sin(a)])
            pts = [np.array([x, 0, z]), np.array([x, s * .7, z]) + d * .12,
                   np.array([x, s, z]) + d * .30]
            items.append(Item(ribbon(pts, [0.30, 0.42, 0.10]), m, np.eye(4), cast_shadow=False))
    return items

def rock_v2(x, z, s, seed=1):
    rng = np.random.default_rng(seed)
    mesh = sphere(1.0, 13, 10)
    p = mesh.pos.copy()
    n = 1 + 0.20 * np.sin(p[:, 0] * 4.1 + seed) * np.cos(p[:, 1] * 3.3) \
        + 0.13 * np.sin(p[:, 2] * 5.7 + seed * 2)
    mesh.pos = (p * n[:, None]).astype(np.float32)
    _smooth_normals(mesh)
    m = MAT("#cbbca4", tex("stone"), rep=(2, 1), rough=0.98, bump=0.8)
    return [Item(mesh, m, T(x, s * 0.32, z) @ RY(rng.uniform(0, 6.28)) @ S(s, s * 0.68, s * 0.85))]

def vessel_v2(s=1.0, variant=0):
    prof = [(0.02, 0), (0.20, 0.03), (0.31, 0.20), (0.33, 0.38), (0.26, 0.55),
            (0.165, 0.66), (0.20, 0.74), (0.185, 0.78)]
    m = MAT("#ffffff", tex("clay" if variant == 0 else "clay2"), rep=(2, 1), rough=0.82, bump=0.45, spec=1.1)
    items = [Item(lathe(prof, 22), m, S(s)),
             Item(cyl(0.155, 0.155, 0.025, 18), water_material(), T(0, 0.735 * s, 0) @ S(s), cast_shadow=False),
             Item(cyl(0.20, 0.20, 0.045, 22), m, T(0, 0.755 * s, 0) @ S(s))]
    return items

# ---------------------------------------------------------------- human v2
def _quat_axis(axis, ang):
    axis = np.asarray(axis, float); axis /= np.linalg.norm(axis)
    return np.array([axis[0] * math.sin(ang/2), axis[1] * math.sin(ang/2),
                     axis[2] * math.sin(ang/2), math.cos(ang/2)])
def _quat_mul(a, b):
    x1, y1, z1, w1 = a; x2, y2, z2, w2 = b
    return np.array([w1*x2 + x1*w2 + y1*z2 - z1*y2,
                     w1*y2 - x1*z2 + y1*w2 + z1*x2,
                     w1*z2 + x1*y2 - y1*x2 + z1*w2,
                     w1*w2 - x1*x2 - y1*y2 - z1*z2])

HIDE_MATS = {10, 11}   # teeth, tongue (suit=robe base, shoes=leather, hair under turban)

class HumanV2:
    """MPFB2 skinned human, pose overrides for carrying, procedural historical dress."""
    def __init__(self, kind="male", robe=(52, 74, 104), sash=(146, 52, 44),
                 trouser=(198, 180, 148), turban=(216, 204, 178), seed=1):
        self.kind = kind
        self.base = Human(kind)
        self.sk = self.base.sk
        self.mats = []
        for i, m in enumerate(self.base.mats):
            mm = m.copy()
            mm.roughness = 0.52 if i == 0 else 0.7
            mm.bump_strength = 0.12 if i == 0 else 0.0
            mm.translucency = 0.18 if i == 0 else 0.0
            mm.spec_boost = 0.75
            mm.fresnel_strength = 0.8
            mm.reflect_strength = 0.7
            mm.ripple = 0.0
            self.mats.append(mm)
        if len(self.mats) > 9:
            self.mats[6] = MAT("#2a1c12", None, rough=0.25, spec=1.6)          # eyes dark
            self.mats[7] = MAT("#ffffff", fabric_v2(f"suit_{kind}_{seed}_{robe[0]}", robe, seed + 1),
                               rep=(2, 2), rough=0.94, bump=0.6, translucency=0.10)  # suit as robe
            self.mats[8] = MAT("#6e4a2c", tex("wood"), rough=0.85, bump=0.4)   # leather shoes
            self.mats[9] = MAT("#241a12", None, rough=0.95)                    # hair
        self.anim = self.base.anim
        self.node_idx = {n.name: i for i, n in enumerate(self.sk.g.nodes)}
        self._cache = {}
        robe_name = f"robe_{kind}_{seed}_{robe[0]}"
        self.m_robe = MAT("#ffffff", fabric_v2(robe_name, tuple(int(c*0.88) for c in robe), seed, trim=(120,96,64)), rep=(1, 1),
                          rough=0.94, bump=0.65, translucency=0.12)
        self.m_sash = MAT("#ffffff", fabric_v2(f"sash_{seed}_{sash[0]}", sash, seed + 2), rough=0.92, bump=0.5)
        self.m_trouser = MAT("#ffffff", fabric_v2(f"trou_{seed}_{trouser[0]}", trouser, seed + 4), rough=0.96, bump=0.55)
        self.m_turban = MAT("#ffffff", fabric_v2(f"turb_{seed}", turban, seed + 6), rough=0.94, bump=0.6)
        self.m_leather = MAT("#7a5230", tex("wood"), rough=0.85, bump=0.4)
        self.m_beard = MAT("#2e2018", None, rough=0.98, bump=0.3)
        self.scale = 1.16 if kind == "male" else 1.02

    def pose(self, t, overrides=None):
        """overrides: {node_name: quat} applied as local rotation replacement blend.
        Returns (prims, joints{name:pos}) in GLB local space."""
        g = self.sk.g
        trs = {i: [v[0].copy(), v[1].copy(), v[2].copy()] for i, v in self.sk.base_trs.items()}
        anim = next(a for a in g.animations if a.name == self.anim)
        dur = self.sk.animation_duration(self.anim)
        tt = t % dur if dur > 0 else 0
        for ch in anim.channels:
            samp = anim.samplers[ch.sampler]
            times = self._acc(samp.input).reshape(-1).astype(np.float64)
            vals = self._acc(samp.output).astype(np.float64)
            node = ch.target.node
            if ch.target.path == "translation": trs[node][0] = sample_track(times, vals, tt)
            elif ch.target.path == "rotation": trs[node][1] = sample_track(times, vals, tt, is_rot=True)
            elif ch.target.path == "scale": trs[node][2] = sample_track(times, vals, tt)
        if overrides:
            for name, (quat, blend) in overrides.items():
                ni = self.node_idx[name]
                trs[ni][1] = slerp(trs[ni][1], quat, blend)
        world = {}
        def compute(i):
            if i in world: return world[i]
            local = trs_matrix(*trs[i])
            p = self.sk.parents.get(i)
            world[i] = compute(p) @ local if p is not None else local
            return world[i]
        for i in range(len(g.nodes)): compute(i)
        joints = {name: world[i][:3, 3].copy() for name, i in self.node_idx.items()}
        out = []
        for prim in self.sk.prims:
            if prim["material"] in HIDE_MATS: continue
            joint_mats = np.array([world[j] @ prim["ibm"][k] for k, j in enumerate(prim["joints"])])
            sm = np.einsum("vk,vkij->vij", prim["jw"], joint_mats[prim["jidx"]])
            pos_h = np.hstack([prim["pos"], np.ones((len(prim["pos"]), 1))])
            pos = np.einsum("vij,vj->vi", sm, pos_h)[:, :3]
            norm = np.einsum("vij,vj->vi", sm[:, :3, :3], prim["norm"])
            norm /= np.maximum(np.linalg.norm(norm, axis=1, keepdims=True), 1e-9)
            uv = prim["uv"] if prim["uv"] is not None else np.zeros((len(pos), 2), np.float32)
            out.append((Mesh(pos.astype(np.float32), norm.astype(np.float32), uv, prim["idx"], "human"),
                        prim["material"]))
        return out, joints

    def _acc(self, idx):
        from hybrid_render import accessor_data
        return accessor_data(self.sk.g, idx)

    # ---- clothing in GLB local space (forward +Z approx; verified in previews)
    def _tunic_mesh(self, joints):
        pelvis = joints.get("spine05", np.array([0, 0.95, 0.]))
        # profile: (y, rx, rz) hem -> neck
        prof = [(0.58, 0.272, 0.215), (0.70, 0.250, 0.200), (0.84, 0.228, 0.188),
                (0.96, 0.220, 0.184), (1.07, 0.228, 0.190), (1.15, 0.230, 0.190),
                (1.21, 0.205, 0.172), (1.26, 0.140, 0.125), (1.295, 0.088, 0.080)]
        seg = 36
        pos, uv, idx = [], [], []
        for j, (y, rx, rz) in enumerate(prof):
            fold_amp = 0.016 * (1.15 - j / len(prof)) + 0.004
            for i in range(seg + 1):
                a = i / seg * 2 * math.pi
                fold = 1 + fold_amp / max(rx, .01) * math.sin(a * 9 + y * 3.1) \
                       + 0.35 * fold_amp / max(rx, .01) * math.sin(a * 17 - y * 5.0)
                x = math.cos(a) * rx * fold + pelvis[0] * 0.55
                z = math.sin(a) * rz * fold + pelvis[2] * 0.55
                pos.append((x, y, z)); uv.append((i / seg, j / (len(prof) - 1)))
        for j in range(len(prof) - 1):
            for i in range(seg):
                a = j * (seg + 1) + i; b = a + seg + 1
                idx += [a, b, a+1, a+1, b, b+1]
        m = Mesh(np.array(pos, np.float32), np.zeros((len(pos), 3), np.float32),
                 np.array(uv, np.float32), np.array(idx, np.uint32), "tunic")
        return _smooth_normals(m)

    def dress_items(self, joints, headwear="turban", beard=True):
        items = []
        J = joints
        items.append(Item(self._tunic_mesh(J), self.m_robe, np.eye(4)))
        # sash: elliptical ring at waist + knot + hanging ends
        sash_prof = [(0.226, 0.0), (0.240, 0.045), (0.226, 0.09)]
        sash = lathe(sash_prof, 44)
        items.append(Item(sash, self.m_sash, T(0, 0.935, 0) @ S(1.0, 1.0, 0.84)))
        items.append(Item(grid_box(0.11, 0.10, 0.07, 3, 3, 3, chamfer=0.03), self.m_sash,
                          T(0.10, 1.0, 0.185) @ RY(0.4)))
        for dx, rz_ in [(0.07, 0.10), (0.15, -0.07)]:
            items.append(Item(box(0.06, 0.28, 0.022), self.m_sash,
                              T(dx, 0.83, 0.20) @ RZ(rz_) @ RX(0.06)))
        # sleeves + trousers following joints
        for side in ("L", "R"):
            sh = J.get(f"upperarm01.{side}"); el = J.get(f"lowerarm01.{side}")
            wr = J.get(f"wrist.{side}")
            if sh is not None and el is not None:
                items.append(Item(tube(tuple(sh), tuple(el), 0.082, 11), self.m_robe, np.eye(4)))
                items.append(Item(sphere(0.086, 11, 9), self.m_robe, T(*sh)))
            if el is not None:
                items.append(Item(sphere(0.076, 11, 9), self.m_robe, T(*el)))
            if el is not None and wr is not None:
                mid = el + (wr - el) * 0.62
                items.append(Item(tube(tuple(el), tuple(mid), 0.070, 11), self.m_robe, np.eye(4)))
            hip = J.get(f"upperleg01.{side}"); knee = J.get(f"lowerleg01.{side}")
            ank = J.get(f"foot.{side}")
            if hip is not None and knee is not None:
                items.append(Item(tube(tuple(hip + [0, 0.10, 0]), tuple(knee), 0.098, 11),
                                  self.m_trouser, np.eye(4)))
            if knee is not None:
                items.append(Item(sphere(0.090, 11, 9), self.m_trouser, T(*knee)))
            if knee is not None and ank is not None:
                items.append(Item(tube(tuple(knee), tuple(ank + [0, 0.06, 0]), 0.078, 11),
                                  self.m_trouser, np.eye(4)))
        # headwear + beard
        head = J.get("head"); neck = J.get("neck01")
        if head is not None:
            hc = head + np.array([0, 0.132, 0.0])
            if headwear == "turban":
                for i, (r, y, tilt) in enumerate([(0.121, 0.0, 0.10), (0.125, 0.042, -0.07),
                                                  (0.114, 0.082, 0.14)]):
                    ring = lathe([(r * 0.82, -0.032), (r, 0.0), (r * 0.86, 0.034)], 24)
                    items.append(Item(ring, self.m_turban,
                                      T(*(hc + [0, y, 0])) @ RX(tilt) @ RZ(tilt * 0.6) @ S(1, 1, 1.06)))
                items.append(Item(sphere(0.095, 16, 12), self.m_turban,
                                  T(*(hc + [0, 0.092, -0.01])) @ S(1, 0.72, 1.05)))
                # tail down the back
                items.append(Item(box(0.10, 0.30, 0.025), self.m_turban,
                                  T(*(hc + [0.05, -0.20, -0.135])) @ RX(0.10) @ RZ(0.08)))
            elif headwear == "scarf":
                items.append(Item(sphere(0.155, 18, 14), self.m_sash,
                                  T(*(hc + [0, 0.02, -0.015])) @ S(1, 1.02, 1.08)))
                items.append(Item(box(0.27, 0.46, 0.03), self.m_sash,
                                  T(*(hc + [0, -0.27, -0.14])) @ RX(0.08)))
            if beard and self.kind == "male":
                items.append(Item(sphere(0.076, 16, 12), self.m_beard,
                                  T(*(hc + [0, -0.125, 0.048])) @ S(0.9, 1.2, 0.72)))
                items.append(Item(sphere(0.048, 12, 9), self.m_beard,
                                  T(*(hc + [0, -0.068, 0.088])) @ S(1.2, 0.5, 0.55)))
        return items

    def items(self, pos, rot_y=0.0, walk_t=0.0, phase=0.0, carry=False,
              headwear="turban", beard=True, scale=None, pitch=0.0):
        """Returns (items, wrist_world_L, wrist_world_R, head_world)."""
        bucket = round(((walk_t + phase) % 1.0) * 60)
        key = (carry, headwear, beard, bucket)
        if key in self._cache:
            local, joints = self._cache[key]
        else:
            overrides = carry_overrides(math.sin((walk_t + phase) * 2 * math.pi * 2) * 0.035) if carry else None
            prims, joints = self.pose(walk_t + phase, overrides)
            local = [Item(mesh, self.mats[mi or 0], np.eye(4)) for mesh, mi in prims]
            local += self.dress_items(joints, headwear, beard)
            if len(self._cache) > 240: self._cache.clear()
            self._cache[key] = (local, joints)
        s = scale or self.scale
        base = T(*pos) @ RY(rot_y) @ RX(pitch) @ S(s)
        items = [Item(it.mesh, it.material, base @ it.matrix, cast_shadow=it.cast_shadow)
                 for it in local]
        def to_world(p):
            return (base @ np.array([p[0], p[1], p[2], 1.0]))[:3]
        return (items, to_world(joints["wrist.L"]), to_world(joints["wrist.R"]),
                to_world(joints["head"]))

def carry_overrides(bob=0.0):
    """Both arms forward, elbows bent, palms up under a block.
    Angles tuned numerically: wrists at (+-0.25, 0.98, 0.36) local, stable
    across the 1s walk cycle (verified in tuning script)."""
    ua, la, uaz = 0.85 + bob, 0.25, -0.42
    def q(ax, ang): return _quat_axis(ax, ang)
    return {
        "upperarm01.L": (_quat_mul(q((0,0,1), uaz), q((1,0,0), ua)), 1.0),
        "upperarm01.R": (_quat_mul(q((0,0,1), -uaz), q((1,0,0), ua)), 1.0),
        "lowerarm01.L": (q((1,0,0), la), 1.0),
        "lowerarm01.R": (q((1,0,0), la), 1.0),
        "wrist.L": (q((1,0,0), 0.35), 0.85),
        "wrist.R": (q((1,0,0), 0.35), 0.85),
    }
