"""Procedural semi-realistic environment assets for the ModernGL rasterizer.

Trees (tapered trunk + branches + alpha leaf-card canopy over a displaced
core), houses (pitched prism roof, emissive windows, door, chimney, porch),
displaced-ridge mountains with rock/snow texture, procedural grass and a
marked road.  All textures are generated with PIL/numpy at import-of-use
time (cached); no external files, zero cost, original procedural work.

API: builders return list[(Mesh, Material)] in local space, origin at ground
centre, front facing +Z.  Materials are shared module-level objects so
callers can merge instances by material identity into few draw calls.
`environment_items()` returns a ready street scene as engine2 Items
(unmerged; merge by material before rendering for speed).

Triangle budget (per instance): tree ~230, house ~240, mountain ~370,
bush ~90, rock ~60, lamp ~40.  Leaf cards are alpha-tested (opaque pass,
depth-write on) and do not cast shadows; the canopy core casts instead.
"""
import math
import numpy as np
from PIL import Image, ImageDraw

from geometry import Mesh, mesh_from, mat_translate, mat_rot_y, mat_scale
from engine2 import Material, Item

# ---------------------------------------------------------------- textures
_TEX = {}


def _periodic_noise(rng, size, cells):
    """Tileable value noise in [0,1]."""
    lat = rng.random((cells, cells)).astype(np.float32)
    ys = np.linspace(0, cells, size, endpoint=False)
    xs = np.linspace(0, cells, size, endpoint=False)
    y0 = np.floor(ys).astype(int) % cells
    x0 = np.floor(xs).astype(int) % cells
    fy = (ys - np.floor(ys)); fy = fy * fy * (3 - 2 * fy)
    fx = (xs - np.floor(xs)); fx = fx * fx * (3 - 2 * fx)
    y1 = (y0 + 1) % cells; x1 = (x0 + 1) % cells
    top = lat[np.ix_(y0, x0)] * (1 - fx) + lat[np.ix_(y0, x1)] * fx
    bot = lat[np.ix_(y1, x0)] * (1 - fx) + lat[np.ix_(y1, x1)] * fx
    return top * (1 - fy[:, None]) + bot * fy[:, None]


def _fbm(rng, size, octaves=(4, 8, 16, 32, 64)):
    out, amp, tot = np.zeros((size, size), np.float32), 1.0, 0.0
    for c in octaves:
        out += amp * _periodic_noise(rng, size, c)
        tot += amp; amp *= 0.55
    return out / tot


def _rgba(rgb):
    a = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8),
                   np.full(rgb.shape[:2], 255, np.uint8)])
    return np.ascontiguousarray(a)


def leaf_texture(seed=3):
    """Alpha leaf-cluster card texture: hundreds of small pointed leaves."""
    key = f"leaf{seed}"
    if key in _TEX:
        return key, _TEX[key]
    rng = np.random.default_rng(seed)
    S = 256
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(1150):
        # clustered in an ellipse, denser/darker in the middle
        a = rng.uniform(0, 2 * math.pi)
        r = abs(rng.normal(0, 0.42))
        if r > 0.98:
            continue
        cx = S / 2 + math.cos(a) * r * S * 0.48
        cy = S / 2 + math.sin(a) * r * S * 0.48
        L = rng.uniform(14, 30) * (1.15 - 0.5 * r)      # leaf length px
        W = L * rng.uniform(0.32, 0.45)
        th = rng.uniform(0, 2 * math.pi)
        ux, uy = math.cos(th), math.sin(th)
        vx, vy = -uy, ux
        pts = [(cx + ux * L / 2, cy + uy * L / 2),
               (cx + vx * W / 2, cy + vy * W / 2),
               (cx - ux * L / 2, cy - uy * L / 2),
               (cx - vx * W / 2, cy - vy * W / 2)]
        depth = 1.0 - r                                # 1 centre -> 0 edge
        g = rng.uniform(0.75, 1.25)
        base = np.array([58, 112, 44], float) * (0.62 + 0.62 * depth) * g
        base += np.array([38, 30, -6]) * max(0.0, rng.normal(0, 0.5))  # sunlit tips
        d.polygon(pts, fill=tuple(np.clip(base, 0, 255).astype(int)) + (255,))
    arr = np.asarray(img)
    _TEX[key] = arr
    return key, arr


def canopy_texture():
    """Opaque dense-leaf tile for canopy cores (no alpha holes)."""
    if "canopy" in _TEX:
        return "canopy", _TEX["canopy"]
    rng = np.random.default_rng(7)
    S = 256
    img = Image.new("RGBA", (S, S), (34, 62, 30, 255))
    d = ImageDraw.Draw(img)
    for _ in range(1700):
        cx, cy = rng.uniform(-10, S + 10), rng.uniform(-10, S + 10)
        L = rng.uniform(12, 26); W = L * rng.uniform(0.32, 0.45)
        th = rng.uniform(0, 2 * math.pi)
        ux, uy = math.cos(th), math.sin(th); vx, vy = -uy, ux
        pts = [(cx + ux * L / 2, cy + uy * L / 2), (cx + vx * W / 2, cy + vy * W / 2),
               (cx - ux * L / 2, cy - uy * L / 2), (cx - vx * W / 2, cy - vy * W / 2)]
        g = rng.uniform(0.7, 1.45)
        base = np.array([52, 102, 40], float) * g
        base += np.array([30, 26, -4]) * max(0.0, rng.normal(0, 0.6))
        d.polygon(pts, fill=tuple(np.clip(base, 0, 255).astype(int)) + (255,))
    _TEX["canopy"] = np.asarray(img)
    return "canopy", _TEX["canopy"]


def grass_texture():
    if "grass" in _TEX:
        return "grass", _TEX["grass"]
    rng = np.random.default_rng(11)
    S = 256
    n = _fbm(rng, S)
    fine = _fbm(rng, S, (32, 64))
    dark = np.array([44, 68, 32], float)
    light = np.array([98, 130, 62], float)
    dry = np.array([132, 130, 80], float)
    rgb = dark[None, None] + (light - dark)[None, None] * n[:, :, None]
    dry_mask = np.clip((n - 0.62) * 3.0, 0, 1)[:, :, None]
    rgb = rgb * (1 - dry_mask * 0.45) + dry[None, None] * dry_mask * 0.45
    rgb *= (0.82 + 0.36 * fine)[:, :, None]
    speck = (rng.random((S, S)) > 0.985)
    rgb[speck] *= 1.5
    _TEX["grass"] = _rgba(rgb)
    return "grass", _TEX["grass"]


def road_texture():
    """Asphalt with worn edge lines + centre dashes. u across, v along."""
    if "road" in _TEX:
        return "road", _TEX["road"]
    rng = np.random.default_rng(23)
    S = 256
    n = _fbm(rng, S, (8, 32, 128))
    base = 52 + 26 * n
    rgb = np.dstack([base, base, base * 1.06])
    rgb[rng.random((S, S)) > 0.992] *= 1.9           # aggregate sparkle
    wear = 0.55 + 0.45 * _fbm(rng, S, (16, 64))
    yy, xx = np.mgrid[0:S, 0:S]
    u = xx / S
    edge = ((u > 0.045) & (u < 0.075)) | ((u > 0.925) & (u < 0.955))
    dash = (np.abs(u - 0.5) < 0.016) & ((yy / S) < 0.40)   # dash 40% of tile
    for mask, col in ((edge, np.array([225, 225, 218], float)),
                      (dash, np.array([232, 196, 92], float))):
        m = mask[:, :, None] * wear[:, :, None]
        rgb = rgb * (1 - m * 0.92) + col[None, None] * m * 0.92
    _TEX["road"] = _rgba(rgb)
    return "road", _TEX["road"]


def mountain_texture():
    """Rock strata + noisy snowline. v=0 foothill, v=1 summit."""
    if "mountain" in _TEX:
        return "mountain", _TEX["mountain"]
    rng = np.random.default_rng(31)
    S = 256
    streak = _fbm(rng, S, (4, 16, 64))
    fine = _fbm(rng, S, (32, 128))
    v = 1.0 - np.linspace(0, 1, S)[:, None] * np.ones((1, S))  # row0 top = v1
    strata = 0.5 + 0.5 * np.sin(v * 46 + streak * 7)
    rock = (np.array([112, 106, 100], float)[None, None]
            * (0.62 + 0.55 * streak)[:, :, None]
            * (0.93 + 0.12 * strata)[:, :, None])
    scree = np.array([122, 116, 102], float)[None, None] * (0.7 + 0.5 * fine)[:, :, None]
    foot = np.array([88, 102, 70], float)[None, None] * (0.65 + 0.6 * streak)[:, :, None]
    foot_m = np.clip((0.30 - v) / 0.22, 0, 1)[:, :, None]
    rgb = rock * (1 - foot_m) + (foot * 0.65 + scree * 0.35) * foot_m
    snowline = 0.66 + (streak - 0.5) * 0.22
    snow_m = np.clip((v - snowline) * 9.0, 0, 1)[:, :, None]
    snow = np.array([238, 243, 250], float)[None, None] * (0.86 + 0.20 * fine)[:, :, None]
    rgb = rgb * (1 - snow_m) + snow * snow_m
    _TEX["mountain"] = _rgba(rgb)
    return "mountain", _TEX["mountain"]


def bark_texture():
    if "bark" in _TEX:
        return "bark", _TEX["bark"]
    rng = np.random.default_rng(41)
    S = 256
    # vertical streaks: noise stretched along y
    lat = rng.random((8, 64)).astype(np.float32)
    img = np.asarray(Image.fromarray((lat * 255).astype(np.uint8))
                     .resize((S, S), Image.BILINEAR), float) / 255
    fine = _fbm(rng, S, (32, 128))
    shade = 0.45 + 0.75 * img * (0.7 + 0.5 * fine)
    rgb = np.array([96, 70, 50], float)[None, None] * shade[:, :, None]
    _TEX["bark"] = _rgba(rgb)
    return "bark", _TEX["bark"]


def _greyscale_detail(key, seed, draw_fn):
    """Near-white detail texture multiplied by material colour (variants)."""
    if key in _TEX:
        return key, _TEX[key]
    rng = np.random.default_rng(seed)
    S = 256
    n = _fbm(rng, S, (16, 64, 128))
    val = 205 + 45 * n
    rgb = np.dstack([val, val, val])
    rgb = draw_fn(rgb, rng, S)
    _TEX[key] = _rgba(rgb)
    return key, _TEX[key]


def roof_texture():
    def shingles(rgb, rng, S):
        row = 32
        for y in range(0, S, row):
            rgb[y:y + 3] *= 0.55                       # shadow line per course
            off = (y // row % 2) * 32
            for x in range(off, S, 64):
                rgb[y:y + row, x:x + 2] *= 0.7         # seams
        return rgb
    return _greyscale_detail("roof", 53, shingles)


def wall_texture():
    def stucco(rgb, rng, S):
        rgb *= (0.94 + 0.10 * _fbm(rng, S, (64, 128)))[:, :, None]
        return rgb
    return _greyscale_detail("wall", 59, stucco)


def concrete_texture():
    return _greyscale_detail("concrete", 61, lambda rgb, rng, S: rgb * 0.92)


# ---------------------------------------------------------------- materials
_M = {}


def materials():
    if _M:
        return _M
    leaf_a, leaf_b = leaf_texture(3), leaf_texture(17)
    _M.update(
        bark=Material(color="#ffffff", roughness=0.95, texture=bark_texture(),
                      tex_repeat=(1, 2)),
        leaf=Material(color="#ffffff", roughness=0.92, texture=leaf_a, alpha_test=0.45),
        leaf_warm=Material(color="#e8f0c8", roughness=0.92, texture=leaf_b, alpha_test=0.45),
        leaf_cool=Material(color="#cfe4d2", roughness=0.92, texture=leaf_a, alpha_test=0.45),
        canopy_core=Material(color="#a8b89a", roughness=0.95, texture=canopy_texture(),
                             tex_repeat=(2, 1)),
        pine_core=Material(color="#7e9a84", roughness=0.95, texture=canopy_texture(),
                           tex_repeat=(3, 2)),
        grass=Material(color="#c9d4bd", roughness=1.0, texture=grass_texture(),
                       tex_repeat=(30, 30)),
        road=Material(color="#ffffff", roughness=0.96, texture=road_texture(),
                      tex_repeat=(1, 16)),
        mountain=Material(color="#ffffff", roughness=1.0, texture=mountain_texture(),
                          tex_repeat=(3, 1)),
        rock=Material(color="#7d7a72", roughness=1.0, texture=concrete_texture()),
        concrete=Material(color="#b9b6ae", roughness=0.95, texture=concrete_texture(),
                          tex_repeat=(1, 24)),
        trim=Material(color="#f2efe6", roughness=0.8),
        glass=Material(color="#40586a", roughness=0.25, metalness=0.1,
                       emissive="#ffb45e", emissive_strength=0.38),
        chimney=Material(color="#9a6a58", roughness=0.95, texture=wall_texture()),
        lamp_pole=Material(color="#3c4248", roughness=0.6, metalness=0.6),
        lamp_head=Material(color="#fff2d0", roughness=0.4,
                           emissive="#ffd9a0", emissive_strength=0.8),
    )
    # house colour variants: (wall, roof, door)
    for i, (wall, roof, door) in enumerate([
            ("#e6dbc4", "#8a4a3a", "#5d4030"),     # cream / terracotta
            ("#cfd8dc", "#46545e", "#37474f"),     # pale blue-grey / slate
            ("#e8cfae", "#6d4c3a", "#7a3b2e")]):   # sand / brown
        _M[f"wall{i}"] = Material(color=wall, roughness=0.9, texture=wall_texture(),
                                  tex_repeat=(2, 1))
        _M[f"roof{i}"] = Material(color=roof, roughness=0.92, texture=roof_texture(),
                                  tex_repeat=(4, 2))
        _M[f"door{i}"] = Material(color=door, roughness=0.7)
    return _M


# ---------------------------------------------------------------- geometry
def box(w, h, d, name="box"):
    x, y, z = w / 2, h / 2, d / 2
    faces = [((-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)),
             ((x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z)),
             ((-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)),
             ((-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)),
             ((x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z)),
             ((-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z))]
    pos, uv, idx = [], [], []
    for a, b, c, dd in faces:
        base = len(pos)
        pos += [a, b, c, dd]
        uv += [(0, 0), (1, 0), (1, 1), (0, 1)]
        idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=False)


def _tube(p0, p1, r0, r1, seg=6, name="tube"):
    """Open tapered tube between two points."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    axis = p1 - p0
    axis /= np.linalg.norm(axis)
    ref = np.array([0.0, 1.0, 0.0]) if abs(axis[1]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(axis, ref); u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    pos, uv, idx = [], [], []
    for p, r, vv in ((p0, r0, 0.0), (p1, r1, 1.0)):
        for i in range(seg + 1):
            a = 2 * math.pi * i / seg
            pos.append(p + (math.cos(a) * u + math.sin(a) * v) * r)
            uv.append((i / seg, vv))
    for i in range(seg):
        a = i; b = seg + 1 + i
        idx += [a, a + 1, b, a + 1, b + 1, b]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)


def _displaced_sphere(radii, centre, rng, seg=10, rings=6, rough=0.16, name="core"):
    pos, uv, idx = [], [], []
    phase = rng.uniform(0, 6.28, 3)
    for i in range(rings + 1):
        th = math.pi * i / rings
        for j in range(seg + 1):
            ph = 2 * math.pi * j / seg
            d = np.array([math.sin(th) * math.cos(ph), math.cos(th),
                          math.sin(th) * math.sin(ph)])
            bump = 1 + rough * math.sin(3 * ph + phase[0]) * math.sin(2 * th + phase[1]) \
                   + rough * 0.6 * math.sin(5 * ph + phase[2])
            pos.append(np.asarray(centre) + d * np.asarray(radii) * bump)
            uv.append((j / seg, 1 - i / rings))
    for i in range(rings):
        for j in range(seg):
            a = i * (seg + 1) + j; b = a + seg + 1
            idx += [a, a + 1, b, a + 1, b + 1, b]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)


def _card(centre, size, normal, rng, name="card"):
    """Double-sided leaf card; normals = canopy-outward for soft foliage light."""
    n = np.asarray(normal, float); n /= np.linalg.norm(n)
    ref = np.array([0.0, 1.0, 0.0]) if abs(n[1]) < 0.85 else np.array([1.0, 0, 0])
    u = np.cross(ref, n); u /= np.linalg.norm(u)
    v = np.cross(n, u)
    roll = rng.uniform(0, math.pi)
    u, v = u * math.cos(roll) + v * math.sin(roll), -u * math.sin(roll) + v * math.cos(roll)
    c = np.asarray(centre, float)
    s = size / 2
    corners = [c - u * s - v * s, c + u * s - v * s, c + u * s + v * s, c - u * s + v * s]
    pos = corners + corners
    norm = [n] * 8
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)] * 2
    idx = [0, 1, 2, 0, 2, 3, 4, 6, 5, 4, 7, 6]     # front + reversed back
    return Mesh(np.array(pos), np.array(norm), np.array(uv), np.array(idx), name)


def _xform(mesh, matrix):
    from geometry import transform_mesh
    return transform_mesh(mesh, matrix)


# ---------------------------------------------------------------- assets
def make_tree(variant=0, seed=0):
    """variant 0 broadleaf, 1 tall oval, 2 pine. Height ~4.2-5.2 m."""
    M = materials()
    rng = np.random.default_rng(1000 + variant * 131 + seed * 17)
    parts = []
    if variant == 2:                                   # pine
        trunk_h, lean = 1.5, rng.uniform(-0.06, 0.06)
        parts.append((_tube((0, -0.1, 0), (lean, trunk_h, 0), 0.15, 0.08, 7, "trunk"), M["bark"]))
        tiers = [(1.25, 1.45), (2.15, 1.12), (3.0, 0.80), (3.75, 0.48)]
        for ty, tr in tiers:
            core = _displaced_sphere((tr, tr * 0.58, tr), (lean * ty / trunk_h, ty, 0),
                                     rng, seg=8, rings=4, rough=0.13, name="pine_core")
            parts.append((core, M["pine_core"]))
            for k in range(3):
                a = rng.uniform(0, 6.28)
                c = (math.cos(a) * tr * 0.82, ty + rng.uniform(-0.18, 0.25),
                     math.sin(a) * tr * 0.82)
                n = (math.cos(a), 0.55, math.sin(a))
                parts.append((_card(c, tr * 1.45, n, rng), M["leaf_cool"]))
        return parts

    tall = variant == 1
    trunk_h = 2.5 if tall else 2.1
    lean = rng.uniform(-0.12, 0.12)
    top = np.array([lean, trunk_h, rng.uniform(-0.08, 0.08)])
    mid = np.array([lean * 0.4, trunk_h * 0.55, 0.0])
    parts.append((_tube((0, -0.12, 0), mid, 0.19, 0.13, 7, "trunk"), M["bark"]))
    parts.append((_tube(mid, top, 0.13, 0.07, 7, "trunk"), M["bark"]))
    radii = np.array([0.95, 1.55, 0.95]) if tall else np.array([1.45, 1.25, 1.45])
    centre = top + np.array([0, radii[1] * 0.72, 0])
    n_branch = 4 if tall else 5
    for k in range(n_branch):
        a = 2 * math.pi * k / n_branch + rng.uniform(-0.4, 0.4)
        start = mid + (top - mid) * rng.uniform(0.45, 0.95)
        end = centre + np.array([math.cos(a) * radii[0] * 0.62,
                                 rng.uniform(-0.35, 0.25),
                                 math.sin(a) * radii[2] * 0.62])
        parts.append((_tube(start, end, 0.055, 0.022, 5, "branch"), M["bark"]))
    core = _displaced_sphere(radii * 0.82, centre, rng, seg=9, rings=5,
                             rough=0.15, name="canopy_core")
    parts.append((core, M["canopy_core"]))
    leaf_mat = M["leaf_warm"] if variant == 1 else M["leaf"]
    for k in range(8):
        # points on ellipsoid shell, biased upward/outward
        th = rng.uniform(0.15, 2.45)
        ph = rng.uniform(0, 6.28)
        d = np.array([math.sin(th) * math.cos(ph), math.cos(th),
                      math.sin(th) * math.sin(ph)])
        c = centre + d * radii * rng.uniform(0.78, 0.95)
        n = d + np.array([0, 0.45, 0])
        parts.append((_card(c, rng.uniform(1.6, 2.15), n, rng), leaf_mat))
    return parts


def make_house(variant=0):
    """~4.6 m wide, 3.9 m to ridge. Front (+Z): door, windows, porch."""
    M = materials()
    v = variant % 3
    parts = []
    W, H, D = 4.4, 2.5, 3.8
    parts.append((_xform(box(W + 0.3, 0.28, D + 0.3, "foundation"),
                         mat_translate(0, 0.14, 0)), M["concrete"]))
    parts.append((_xform(box(W, H, D, "walls"), mat_translate(0, 0.28 + H / 2, 0)),
                  M[f"wall{v}"]))
    # pitched prism roof with overhang (ridge along X)
    rw, rd, rh, ry = W / 2 + 0.42, D / 2 + 0.42, 1.25, 0.28 + H
    A, B = (-rw, ry, rd), (rw, ry, rd)
    C, Dd = (rw, ry, -rd), (-rw, ry, -rd)
    E, F = (-rw, ry + rh, 0), (rw, ry + rh, 0)
    quads = [(A, B, F, E), (C, Dd, E, F)]                       # slopes
    tris = [(Dd, A, E), (B, C, F)]                              # gables
    pos, uv, idx = [], [], []
    for a, b, c, d in quads:
        base = len(pos); pos += [a, b, c, d]
        uv += [(0, 0), (1, 0), (1, 1), (0, 1)]
        idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    for a, b, c in tris:
        base = len(pos); pos += [a, b, c]
        uv += [(0, 0), (1, 0), (0.5, 1)]
        idx += [base, base + 1, base + 2]
    roof = mesh_from(np.array(pos), idx, np.array(uv), "roof", smooth=False)
    parts.append((roof, M[f"roof{v}"]))
    parts.append((_xform(box(W + 0.9, 0.09, 0.24, "ridge"),
                         mat_translate(0, ry + rh + 0.02, 0)), M[f"roof{v}"]))
    # chimney
    parts.append((_xform(box(0.42, 1.15, 0.42, "chimney"),
                         mat_translate(1.45, ry + rh - 0.25, -0.55)), M["chimney"]))
    parts.append((_xform(box(0.56, 0.12, 0.56, "chimney_cap"),
                         mat_translate(1.45, ry + rh + 0.36, -0.55)), M["concrete"]))
    # door + step (front-left), windows front-right x2 stacked look + sides
    parts.append((_xform(box(0.92, 1.95, 0.09, "door"),
                         mat_translate(-1.25, 0.28 + 0.98, D / 2 + 0.03)), M[f"door{v}"]))
    parts.append((_xform(box(1.3, 0.16, 0.7, "step"),
                         mat_translate(-1.25, 0.08, D / 2 + 0.42)), M["concrete"]))

    def window(x, y, z, rot=0.0):
        frame = _xform(box(0.86, 1.06, 0.07, "win_frame"),
                       mat_translate(x, y, z) @ mat_rot_y(rot))
        glass = _xform(box(0.70, 0.90, 0.09, "win_glass"),
                       mat_translate(x, y, z) @ mat_rot_y(rot))
        mull_v = _xform(box(0.05, 0.90, 0.11, "mullion"),
                        mat_translate(x, y, z) @ mat_rot_y(rot))
        return [(frame, M["trim"]), (glass, M["glass"]), (mull_v, M["trim"])]

    parts += window(0.55, 1.75, D / 2 + 0.02)
    parts += window(1.65, 1.75, D / 2 + 0.02)
    parts += window(W / 2 + 0.02, 1.75, 0.4, math.pi / 2)
    parts += window(-W / 2 - 0.02, 1.75, -0.4, -math.pi / 2)
    parts += window(0.8, 1.75, -D / 2 - 0.02, math.pi)
    # porch: slab roof on two posts over the door
    parts.append((_xform(box(1.9, 0.09, 1.15, "porch_roof"),
                         mat_translate(-1.25, 2.42, D / 2 + 0.55)), M[f"roof{v}"]))
    for px in (-2.05, -0.45):
        parts.append((_tube((px, 0.1, D / 2 + 1.02), (px, 2.42, D / 2 + 1.02),
                            0.05, 0.05, 6, "porch_post"), M["trim"]))
    return parts


def make_mountain(seed=0, radius=18.0, height=14.0):
    """Displaced ridge cone, flat facets, rock->snow height texture."""
    M = materials()
    rng = np.random.default_rng(700 + seed * 37)
    seg, rings = 24, 8
    ph = rng.uniform(0, 6.28, 4)
    pos, uv, idx = [], [], []
    for i in range(rings + 1):
        f = i / rings                                  # 0 base -> 1 summit
        y = height * f
        r_base = radius * (1 - f) ** 1.25 + 0.4
        for j in range(seg + 1):
            a = 2 * math.pi * j / seg
            ridge = (1 + 0.30 * math.sin(3 * a + ph[0]) * (1 - f * 0.5)
                     + 0.18 * math.sin(7 * a + ph[1] + f * 2.2)
                     + 0.10 * math.sin(13 * a + ph[2]))
            r = r_base * ridge
            yy = y + (rng.uniform(-0.4, 0.4) if 0 < i < rings else 0.0)
            if i == rings:
                r, yy = 0.35, height
            pos.append((r * math.cos(a), yy, r * math.sin(a)))
            uv.append((j / seg, min(1.0, f + 0.05 * math.sin(5 * a + ph[3]))))
    for i in range(rings):
        for j in range(seg):
            a = i * (seg + 1) + j; b = a + seg + 1
            idx += [a, b, a + 1, a + 1, b, b + 1]
    mesh = mesh_from(np.array(pos), idx, np.array(uv), "mountain", smooth=False)
    return [(mesh, M["mountain"])]


def make_bush(seed=0):
    M = materials()
    rng = np.random.default_rng(300 + seed * 13)
    parts = [(_displaced_sphere((0.55, 0.42, 0.55), (0, 0.42, 0), rng,
                                seg=8, rings=4, rough=0.18, name="bush_core"),
              M["canopy_core"])]
    for k in range(4):
        a = rng.uniform(0, 6.28)
        c = (math.cos(a) * 0.42, rng.uniform(0.35, 0.78), math.sin(a) * 0.42)
        parts.append((_card(c, rng.uniform(0.75, 1.0),
                            (math.cos(a), 0.6, math.sin(a)), rng),
                      M["leaf"] if k % 2 else M["leaf_warm"]))
    return parts


def make_rock(seed=0):
    M = materials()
    rng = np.random.default_rng(400 + seed * 7)
    mesh = _displaced_sphere((0.5, 0.34, 0.42), (0, 0.20, 0), rng,
                             seg=9, rings=5, rough=0.22, name="rock")
    # flatten shading for a craggy read
    mesh = mesh_from(mesh.pos, mesh.idx, mesh.uv, "rock", smooth=False)
    return [(mesh, M["rock"])]


def make_lamp():
    M = materials()
    parts = [(_tube((0, 0, 0), (0, 3.6, 0), 0.055, 0.04, 6, "lamp_pole"), M["lamp_pole"]),
             (_tube((0, 3.6, 0), (0, 3.78, 0.85), 0.035, 0.03, 5, "lamp_arm"), M["lamp_pole"]),
             (_xform(box(0.20, 0.09, 0.42, "lamp_head"),
                     mat_translate(0, 3.74, 0.95)), M["lamp_head"])]
    return parts


def ground_and_road(ground_size=150.0, road_w=5.5, road_len=95.0):
    M = materials()
    parts = []
    gp = np.array([[-ground_size / 2, 0, -ground_size / 2],
                   [ground_size / 2, 0, -ground_size / 2],
                   [ground_size / 2, 0, ground_size / 2],
                   [-ground_size / 2, 0, ground_size / 2]], np.float32)
    ground = Mesh(gp, np.tile([0, 1, 0], (4, 1)).astype(np.float32),
                  np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32),
                  np.array([0, 2, 1, 0, 3, 2], np.uint32), "ground")
    parts.append((ground, M["grass"]))
    # road plane: u across width, v along length (dashes run along v)
    x, z = road_w / 2, road_len / 2
    rp = np.array([[-x, 0.02, -z], [x, 0.02, -z], [x, 0.02, z], [-x, 0.02, z]],
                  np.float32)
    road = Mesh(rp, np.tile([0, 1, 0], (4, 1)).astype(np.float32),
                np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32),
                np.array([0, 2, 1, 0, 3, 2], np.uint32), "road")
    parts.append((road, M["road"]))
    for sgn in (-1, 1):                                # pavements / kerbs
        parts.append((_xform(box(1.15, 0.09, road_len, "pavement"),
                             mat_translate(sgn * (x + 0.62), 0.045, 0)),
                      M["concrete"]))
    return parts


# ---------------------------------------------------------------- scene
def _place(parts, matrix, cast_shadow=True):
    out = []
    for mesh, mat in parts:
        cast = cast_shadow and mat.alpha_test == 0.0    # leaf cards: no shadow
        out.append(Item(mesh, mat, matrix, cast_shadow=cast))
    return out


def environment_items(seed=7):
    """Street scene matching benchmark layout: road along Z, houses/trees
    both sides, mountain backdrop. Returns unmerged Items (merge by
    material before rendering)."""
    rng = np.random.default_rng(seed)
    items = []
    for mesh, mat in ground_and_road():
        items.append(Item(mesh, mat, np.eye(4), cast_shadow=False))

    trees = [make_tree(v, s) for v in range(3) for s in range(2)]
    houses = [make_house(v) for v in range(3)]
    bushes = [make_bush(s) for s in range(3)]
    rocks = [make_rock(s) for s in range(3)]
    lamp = make_lamp()

    house_pos = []
    for i in range(8):
        side = -1 if i % 2 == 0 else 1
        x, z = side * rng.uniform(10.5, 14.5), -35 + i * 9.5
        house_pos.append((x, z))
        rot = (-side * math.pi / 2) + rng.uniform(-0.10, 0.10)   # front to road
        items += _place(houses[i % 3], mat_translate(x, 0, z) @ mat_rot_y(rot))
        # garden bush + rock by each house
        bx = x - side * rng.uniform(2.6, 3.4)
        items += _place(bushes[i % 3],
                        mat_translate(bx, 0, z + rng.uniform(-1.6, 1.6))
                        @ mat_scale(rng.uniform(0.9, 1.5)))
    for i in range(32):
        side = -1 if i % 2 == 0 else 1
        x = side * rng.uniform(4.8, 13.5)
        z = rng.uniform(-43, 43)
        if any(abs(x - hx) < 3.4 and abs(z - hz) < 3.4 for hx, hz in house_pos):
            x += side * 3.8
        s = rng.uniform(0.75, 1.45)
        items += _place(trees[i % len(trees)],
                        mat_translate(x, 0, z) @ mat_rot_y(rng.uniform(0, 6.28))
                        @ mat_scale(s, s * rng.uniform(0.92, 1.12), s))
    for i in range(8):                                  # street lamps
        side = -1 if i % 2 == 0 else 1
        rot = math.pi / 2 if side < 0 else -math.pi / 2  # arm over road
        items += _place(lamp, mat_translate(side * 3.55, 0, -38 + i * 10.5)
                        @ mat_rot_y(rot))
    for i in range(8):
        side = -1 if i % 2 == 0 else 1
        items += _place(rocks[i % 3],
                        mat_translate(side * rng.uniform(4.2, 9.0), 0,
                                      rng.uniform(-40, 40))
                        @ mat_rot_y(rng.uniform(0, 6.28))
                        @ mat_scale(rng.uniform(0.6, 1.8)))
    for i, (x, z, s) in enumerate([(-40, -58, 1.25), (32, -74, 1.6),
                                   (-16, -90, 1.9), (48, -42, 0.95),
                                   (-52, -26, 0.85), (8, -105, 2.2)]):
        items += _place(make_mountain(i, radius=17, height=13.5),
                        mat_translate(x, -0.5, z) @ mat_rot_y(i * 1.13)
                        @ mat_scale(s), cast_shadow=False)
    return items


def tri_report():
    rows = {}
    for name, parts in [("tree_broadleaf", make_tree(0)), ("tree_tall", make_tree(1)),
                        ("tree_pine", make_tree(2)), ("house", make_house(0)),
                        ("mountain", make_mountain(0)), ("bush", make_bush(0)),
                        ("rock", make_rock(0)), ("lamp", make_lamp()),
                        ("ground_road", ground_and_road())]:
        rows[name] = sum(m.tri_count for m, _ in parts)
    rows["environment_total"] = sum(it.mesh.tri_count
                                    for it in environment_items())
    return rows


if __name__ == "__main__":
    for k, v in tri_report().items():
        print(f"{k}: {v} tris")
