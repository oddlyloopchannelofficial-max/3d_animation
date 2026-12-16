"""Three visual validation tests for Project 005 quality correction round.
TEST A human carrying ice (4s) / TEST B yakhchal environment (5s) /
TEST C ice+water macro (4s). 1080x1920 native 60fps.
Usage: xvfb-run python tests_v2.py preview <round> | render <A|B|C|all> | bench
"""
import os, sys, math, time, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assets_v2 import *
import env_assets

PROJ = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.join(PROJ, "previews")
OUTDIR = os.path.expanduser("~/workspace/your_files")
FPS = 60

# ---------------------------------------------------------------- materials
m_brick   = MAT("#e9dcc2", tex("brick"),   rep=(9, 2.2), rough=0.96, bump=0.85)
m_brick_h = MAT("#e9dcc2", tex("brick"),   rep=(3.2, 1.6), rough=0.96, bump=0.85)
m_brick_d = MAT("#e6d4b4", tex("brick_d"), rep=(7, 2), rough=0.97, bump=0.9)
m_plaster = MAT("#eadfc6", tex("plaster"), rep=(3, 1.6), rough=0.94, bump=0.55)
m_sand    = MAT("#ffffff", tex("sand"),    rep=(17, 17), rough=1.0, bump=0.5)
m_earth   = MAT("#f2e2c4", tex("earth"),   rep=(9, 9), rough=1.0, bump=0.7)
m_path    = MAT("#dfc69c", tex("earth"),   rep=(1.6, 7), rough=1.0, bump=0.8)
m_stone   = MAT("#cdbb96", tex("stone"),   rep=(6, 1.2), rough=0.97, bump=1.0)
m_wood    = MAT("#ffffff", tex("wood"),    rep=(1, 1), rough=0.9, bump=0.6)
m_dark    = MAT("#241a12", None, rough=1.0)
m_straw   = MAT("#d9b96a", tex("earth"), rep=(3, 1), rough=1.0, bump=0.6)
m_water   = water_material()

YK = np.array([0.0, 0.0, -9.0])
BASIN = np.array([0.0, 0.0, 4.2])
WALL_Z = 9.4

def arch(w, h, depth, mat):
    items = [Item(box(0.20, h, depth), mat, T(-w/2, h/2, 0)),
             Item(box(0.20, h, depth), mat, T(w/2, h/2, 0))]
    # voussoir stones along arc
    for i in range(9):
        a = math.pi * i / 8
        x, y = math.cos(a) * w/2, h + math.sin(a) * w/2
        items.append(Item(grid_box(0.30, 0.20, depth, 2, 2, 1, chamfer=0.03, seed=i),
                          mat, T(x, y, 0) @ RZ(a - math.pi/2)))
    return items

def yakhchal():
    items = []
    prof = [(5.65, 0.0), (5.58, 1.0), (5.50, 2.1), (5.40, 3.3), (5.24, 4.15),
            (4.90, 5.05), (4.36, 5.95), (3.64, 6.8), (2.80, 7.55), (1.90, 8.18),
            (1.04, 8.68), (0.40, 9.02), (0.12, 9.24)]
    items.append(Item(lathe(prof, 56), m_brick, T(*YK)))
    for (r, y, hh) in [(5.70, 0.98, 0.16), (5.56, 2.08, 0.16), (5.46, 3.26, 0.22),
                       (4.98, 4.98, 0.14), (3.74, 6.72, 0.13), (2.06, 8.06, 0.11)]:
        items.append(Item(lathe([(r, y), (r + 0.03, y + hh/2), (r, y + hh)], 56),
                          m_brick_d, T(*YK)))
    # tapered buttresses
    for k in range(10):
        a = k * 2 * math.pi / 10 + 0.31
        if abs(a - math.pi/2) < 0.42: continue
        x, z = YK[0] + 5.72 * math.cos(a), YK[2] + 5.72 * math.sin(a)
        items.append(Item(grid_box(0.92, 3.35, 0.78, 3, 6, 3, jitter=0.008, chamfer=0.09, seed=k),
                          m_brick_d, T(x, 1.67, z) @ RY(-a + math.pi/2)))
        items.append(Item(cyl(0.66, 0.04, 0.85, 4), m_brick_d, T(x, 3.35, z) @ RY(-a + math.pi/4)))
    # arched south door, recessed, plank door half-open
    dz = YK[2] + 5.52
    items += place2(arch(1.55, 2.2, 0.42, m_brick_d), T(0, 0, dz))
    items.append(Item(box(1.38, 2.75, 0.12), m_dark, T(0, 1.37, dz - 0.22)))
    for i in range(4):
        items.append(Item(box(0.30, 2.35, 0.06), m_wood,
                          T(-0.52 + i * 0.0, 1.18, dz + 0.06) @ RY(0.62) @ T(i * 0.31, 0, 0)))
    for yy in (0.55, 1.2, 1.85):
        items.append(Item(box(1.30, 0.09, 0.05), MAT("#5a5e63", None, rough=0.45, metalness=0.7),
                          T(0.30, yy, dz - 0.05)))
    items.append(Item(grid_box(2.4, 0.18, 0.95, 5, 1, 2, chamfer=0.05), m_stone, T(0, 0.09, dz + 0.62)))
    items.append(Item(grid_box(1.95, 0.18, 0.62, 5, 1, 2, chamfer=0.05), m_stone, T(0, 0.26, dz + 0.36)))
    # vents with arch frames on dome drum
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        r, y = 4.62, 5.42
        x, z = YK[0] + r * math.cos(a), YK[2] + r * math.sin(a)
        items += place2(arch(0.42, 0.62, 0.14, m_brick_d), T(x, y, z) @ RY(-a + math.pi/2) @ RX(-0.40))
        items.append(Item(box(0.36, 0.78, 0.08), m_dark, T(x, y + 0.36, z) @ RY(-a + math.pi/2) @ RX(-0.40)))
    items.append(Item(sphere(0.30, 16, 12), m_brick_d, T(YK[0], 9.40, YK[2])))
    items.append(Item(cyl(0.15, 0.02, 0.58, 12), MAT("#a8643c", tex("clay"), rough=0.85, bump=0.4),
                      T(YK[0], 9.58, YK[2])))
    items.append(place2([blob_shadow(7.6, 7.6, 0.40)], T(YK[0], 0, YK[2]))[0])
    return items

def house(x, z, rot=0.0, s=1.0, mat=None, dome=True, seed=1):
    mat = mat or m_brick_h
    items = []; base = T(x, 0, z) @ RY(rot) @ S(s)
    items.append(Item(grid_box(5.6, 2.95, 5.0, 8, 5, 7, jitter=0.01, chamfer=0.07, seed=seed), mat, base @ T(0, 1.47, 0)))
    items.append(Item(box(6.0, 0.30, 5.4), m_brick_d, base @ T(0, 3.08, 0)))
    if dome:
        prof = [(2.05, 0), (1.96, 0.5), (1.64, 1.05), (1.14, 1.5), (0.56, 1.82), (0.08, 2.0)]
        items.append(Item(lathe(prof, 30), mat, base @ T(-0.9, 3.18, -0.4)))
        items.append(Item(sphere(0.16, 12, 9), MAT("#a8643c", tex("clay"), rough=0.85), base @ T(-0.9, 5.26, -0.4)))
    items += place2(arch(0.98, 1.72, 0.26, m_brick_d), base @ T(1.1, 0, 2.52))
    for i in range(3):
        items.append(Item(box(0.27, 2.02, 0.07), m_wood, base @ T(0.83 + i * 0.28, 1.01, 2.55)))
    for wx in (-1.7, -0.2):
        items += place2(arch(0.64, 0.98, 0.20, m_brick_d), base @ T(wx, 1.18, 2.52))
        items.append(Item(box(0.54, 1.24, 0.08), m_dark, base @ T(wx, 1.76, 2.50)))
        for bx in (-0.16, 0.0, 0.16):
            items.append(Item(box(0.045, 1.24, 0.05), m_wood, base @ T(wx + bx, 1.76, 2.56)))
        items.append(Item(box(0.54, 0.045, 0.05), m_wood, base @ T(wx, 1.76, 2.56)))
    for i in range(6):  # roof beams
        items.append(Item(tube((-2.5 + i * 1.0, 2.82, 2.3), (-2.5 + i * 1.0, 2.82, 3.12), 0.07, 8),
                          m_wood, base))
    items.append(Item(grid_box(4.6, 1.18, 0.32, 7, 2, 1, jitter=0.01, chamfer=0.05, seed=seed+3),
                      mat, base @ T(-0.4, 0.59, 4.35)))
    items += place2(vessel_v2(0.95, seed % 2), base @ T(2.35, 0, 3.45))
    items += place2(vessel_v2(0.72, (seed + 1) % 2), base @ T(-2.45, 0, 3.25))
    items.append(place2([blob_shadow(4.6, 4.2, 0.36)], base)[0])
    return items

_BASIN_CACHE = {}
def basin(water=True, sheet_frac=0.0):
    key = (water, round(sheet_frac / 0.04))
    if key in _BASIN_CACHE: return list(_BASIN_CACHE[key])
    items = _basin_build(water, key[1] * 0.04)
    _BASIN_CACHE[key] = items
    return list(items)

def _basin_build(water=True, sheet_frac=0.0):
    items = []; bx, bz = BASIN[0], BASIN[2]
    for (w, d, x, z) in [(11.4, 0.55, bx, bz - 2.55), (11.4, 0.55, bx, bz + 2.55),
                         (0.55, 4.6, bx - 5.42, bz), (0.55, 4.6, bx + 5.42, bz)]:
        items.append(Item(grid_box(w, 0.52, d, 12, 2, 2, jitter=0.008, chamfer=0.06, seed=3),
                          MAT("#e9dcc2", tex("brick"), rep=(max(w, d) * 0.85, 0.55), rough=0.96, bump=0.85),
                          T(x, 0.26, z)))
        items.append(Item(grid_box(w + 0.04, 0.10, d + 0.04, 12, 1, 2, chamfer=0.04, seed=4),
                          m_stone, T(x, 0.57, z)))
    items.append(Item(box(10.6, 0.10, 4.6), MAT("#4e4232", tex("earth"), rep=(6, 3), rough=1, bump=0.6),
                      T(bx, 0.06, bz), cast_shadow=False))
    for dx in (-2.65, 0.0, 2.65):
        items.append(Item(grid_box(0.30, 0.36, 4.6, 1, 2, 8, jitter=0.006, chamfer=0.05, seed=5),
                          m_brick_d, T(bx + dx, 0.18, bz)))
    if water:
        items.append(Item(plane(10.55, 4.55), m_water, T(bx, 0.40, bz), cast_shadow=False))
    if sheet_frac > 0:
        rng_s = np.random.default_rng(41)
        nstrip = 7
        for i in range(nstrip):
            frac_i = max(0.05, sheet_frac + rng_s.uniform(-0.07, 0.07))
            sw = 10.55 * frac_i
            zc = bz - 2.25 + (i + 0.5) * (4.5 / nstrip)
            items += place2(ice_sheet(sw, 4.5 / nstrip + 0.03, seed=i + 3),
                            T(bx - 5.27 + sw / 2, 0.425, zc))
    return items

def shade_wall():
    items = []
    items.append(Item(grid_box(18.5, 6.4, 0.98, 20, 8, 2, jitter=0.012, chamfer=0.08, seed=6),
                      MAT("#f4e8d2", tex("brick"), rep=(12, 3.4), rough=0.96, bump=0.85),
                      T(0, 3.2, WALL_Z)))
    items.append(Item(box(18.9, 0.34, 1.3), m_brick_d, T(0, 6.57, WALL_Z)))
    items.append(Item(box(18.7, 0.55, 1.25), m_stone, T(0, 0.27, WALL_Z)))
    for i in range(7):
        x = -8.1 + i * 2.7
        for sgn in (1, -1):
            items.append(Item(grid_box(0.85, 5.5, 0.8, 2, 7, 2, jitter=0.01, chamfer=0.09, seed=i),
                              m_brick_d, T(x, 2.75, WALL_Z + sgn * 0.85)))
            items.append(Item(cyl(0.58, 0.03, 0.75, 4), m_brick_d,
                              T(x, 5.5, WALL_Z + sgn * 0.85) @ RY(math.pi/4)))
    for x in (-5.4, 0.0, 5.4):
        items += place2(arch(0.85, 1.55, 0.2, m_brick_d), T(x, 0.55, WALL_Z - 0.55) @ RY(math.pi))
        items.append(Item(box(0.70, 1.95, 0.09), m_dark, T(x, 1.5, WALL_Z - 0.52)))
    items.append(place2([blob_shadow(10.5, 1.8, 0.38)], T(0, 0, WALL_Z))[0])
    return items

def channel():
    items = []; z = BASIN[2]
    for sgn in (-1, 1):
        items.append(Item(grid_box(11.0, 0.36, 0.36, 12, 1, 1, jitter=0.006, chamfer=0.05, seed=7),
                          m_stone, T(-11.2, 0.18, z + sgn * 0.62)))
    items.append(Item(plane(11.0, 0.92), m_water, T(-11.2, 0.30, z), cast_shadow=False))
    for i in range(3):
        items.append(Item(box(0.09, 0.78, 0.34), m_wood, T(-5.85, 0.44, z - 0.36 + i * 0.36)))
    items.append(Item(box(0.13, 0.15, 1.3), m_wood, T(-5.85, 0.88, z)))
    return items

_STATIC = None
def static_world():
    global _STATIC
    if _STATIC is not None: return _STATIC
    items = []
    items.append(Item(displaced_ground(180, 76, 2.6, 26.0, seed=8), m_sand, T(0, 0, 0), cast_shadow=False))
    items.append(Item(plane(3.1, 9.5), m_path, T(1.1, 0.035, 0.2), cast_shadow=False))
    # stepping stones on path
    rng = np.random.default_rng(12)
    for i in range(9):
        items.append(Item(grid_box(0.85, 0.09, 0.62, 3, 1, 2, jitter=0.01, chamfer=0.05, seed=i),
                          m_stone, T(1.1 + rng.uniform(-0.5, 0.5), 0.06, -3.4 + i * 1.05) @ RY(rng.uniform(-.2, .2))))
    items += yakhchal() + shade_wall() + channel()
    spots = [(15.5, -4, -0.5, 1.0), (17, 5.5, -0.95, 0.92), (13.5, -13, -0.25, 1.06),
             (-15, -5, 0.55, 1.0), (-16.5, 7, 0.95, 0.9), (-13.5, -14, 0.3, 1.06),
             (8.5, -19.5, -0.1, 0.95), (-8.5, -20, 0.15, 1.0)]
    for i, (x, z, rot, s) in enumerate(spots):
        items += house(x, z, rot, s, mat=m_plaster if i % 3 == 1 else m_brick_h,
                       dome=(i % 3 != 2), seed=i + 1)
    for i, (x, z) in enumerate([(13.5, 10.5), (-11.5, 10), (12.5, -8.5), (-12.5, -9),
                                (8.2, 13.5), (-8.8, 13), (15.5, -13.5), (-18, 1.5), (7.6, -14.5)]):
        items += palm_v2(x, z, 5.6 + 0.5 * (i % 3), seed=i * 3 + 2)
    for (x, z, s, v) in [(6.7, 8.2, 1.05, 0), (7.35, 7.7, 0.82, 1), (-6.9, 8.1, 0.92, 1),
                         (2.9, -2.2, 1.0, 0), (-3.1, -2.4, 0.85, 1), (9.4, 2.6, 0.9, 0)]:
        items += place2(vessel_v2(s, v), T(x, 0, z))
        items.append(place2([blob_shadow(0.55 * s, 0.55 * s, 0.4)], T(x, 0, z))[0])
    # stacked ice near basin north rim on straw
    for i, (x, z, ry) in enumerate([(-4.7, 0.9, 0.1), (-4.7, 0.9, -0.06), (-5.85, 1.0, 0.2), (6.6, -1.6, 0.05)]):
        y = 0.26 + (0.42 if i == 1 else 0)
        items += place2(ice_block_v2(0.92, 0.42, 0.66, seed=i + 2), T(x, y, z) @ RY(ry))
        items.append(Item(box(1.02, 0.09, 0.76), m_straw, T(x, y - 0.25, z) @ RY(ry)))
    # mountains (hazy via fog) + dunes
    m_mtn = MAT("#a8886a", env_assets.mountain_texture(), rep=(3, 1), rough=1.0, bump=0.5)
    for i, (x, z, r, h) in enumerate([(-46, -62, 36, 14), (-8, -72, 44, 17), (36, -64, 36, 13),
                                      (68, -34, 30, 10.5), (-68, -32, 30, 10.5), (72, 18, 28, 8.5),
                                      (-72, 20, 28, 8.5), (10, 68, 42, 9)]):
        for mesh, _m in env_assets.make_mountain(seed=i * 2 + 1, radius=r, height=h):
            items.append(Item(mesh, m_mtn, T(x, -0.6, z), cast_shadow=False))
    for i in range(30):
        x, z = rng.uniform(-30, 30), rng.uniform(-26, 24)
        if abs(x) < 12 and -17 < z < 12: continue
        items += rock_v2(x, z, rng.uniform(0.28, 0.85), seed=i)
    tuft_spots = [(rng.uniform(-24, 24), rng.uniform(-22, 20)) for _ in range(46)]
    tuft_spots = [(x, z) for x, z in tuft_spots if not (abs(x) < 11 and -16 < z < 11)]
    items += grass_tufts(tuft_spots)
    # merge by material signature (many identical MAT() instances)
    groups = {}
    for it in items:
        m = it.material
        key = (tuple(np.round(m.color, 4)), m.texture[0] if m.texture else None,
               tuple(m.tex_repeat), round(m.roughness, 3), round(getattr(m, 'bump_strength', 0), 3),
               round(m.alpha, 3), round(getattr(m, 'alpha_test', 0), 3),
               round(getattr(m, 'translucency', 0), 3), it.cast_shadow, it.transparent,
               it.depth_write, tuple(np.round(m.emissive, 4)), round(m.emissive_strength, 3),
               round(m.clearcoat, 3), round(getattr(m, 'spec_boost', 1), 3),
               round(getattr(m, 'reflect_strength', 1), 3), round(getattr(m, 'fresnel_strength', 1), 3),
               round(getattr(m, 'ripple', 0), 3), round(m.metalness, 3))
        groups.setdefault(key, []).append(it)
    merged = []
    for group in groups.values():
        merged += merge_items([Item(it.mesh, group[0].material, it.matrix,
                                    cast_shadow=it.cast_shadow, transparent=it.transparent,
                                    depth_write=it.depth_write) for it in group])
    _STATIC = merged
    return _STATIC

def dust(t, n=90, center=(0, 1.6, 0), spread=(16, 3.2, 16), seed=3):
    rng = np.random.default_rng(seed)
    base = rng.uniform(-0.5, 0.5, (n, 3)) * np.array(spread) + np.array(center)
    drift = np.array([0.35, 0.05, 0.12]) * t
    pos = base + drift + np.stack([np.sin(t * 0.9 + np.arange(n)) * 0.25,
                                   np.sin(t * 0.7 + np.arange(n) * 1.7) * 0.18,
                                   np.cos(t * 0.8 + np.arange(n)) * 0.25], axis=1)
    sizes = rng.uniform(0.012, 0.035, n); alphas = rng.uniform(0.10, 0.30, n)
    return [(tuple(pos[i]), float(sizes[i]), (1.0, 0.92, 0.78, float(alphas[i])))
            for i in range(n)]

def make_env(shadow_radius=16.0, fog=0.0058):
    env = EnvV2()
    env.sun_dir = np.array([0.52, 0.60, 0.74]); env.sun_dir /= np.linalg.norm(env.sun_dir)
    env.sun_color = tuple(np.array(hex_color("#ffe3b8")) * 3.05)
    env.fill_dir = np.array([-0.55, 0.4, -0.6]); env.fill_dir /= np.linalg.norm(env.fill_dir)
    env.fill_color = tuple(np.array(hex_color("#b8d2f0")) * 0.34)
    env.sky_top = tuple(np.array(hex_color("#2a62a8")) * 1.35)
    env.sky_horizon = tuple(np.array(hex_color("#d9e2e4")) * 1.02)
    env.sky_ambient = tuple(np.array(hex_color("#a8c8e8")) * 0.44)
    env.ground_ambient = tuple(np.array(hex_color("#8a7a5c")) * 0.46)
    env.fog_color = tuple(np.array(hex_color("#ccd2c2")) * 0.98)
    env.fog_density = fog
    env.exposure = 1.04; env.bloom_strength = 0.34; env.vignette = 0.30
    env.shadow_radius = shadow_radius; env.shadow_strength = 0.95
    return env

from renderer_v2 import hex_color

# ---------------------------------------------------------------- people
worker = HumanV2("male", robe=(54, 78, 108), sash=(150, 54, 46), seed=1)
worker2 = HumanV2("male", robe=(122, 74, 44), sash=(62, 92, 84), seed=2)
woman = HumanV2("female", robe=(128, 52, 66), sash=(216, 190, 150),
                trouser=(150, 66, 78), seed=3)

def carry_block(items, wl, wr, rot, w=0.52, h=0.33, d=0.35, seed=2):
    mid = (wl + wr) / 2
    fwd = np.array([math.sin(rot), 0, math.cos(rot)])
    cen = mid + fwd * 0.02 + np.array([0, h / 2 - 0.055, 0])
    items += place2(ice_block_v2(w, h, d, seed=seed), T(*cen) @ RY(rot))
    return cen

# ---------------------------------------------------------------- scenes
def scene_A(t):
    """4s: worker carries ice toward/past camera, settlement behind."""
    items = list(static_world()) + basin(sheet_frac=0.35)
    f = t / 4.0
    # worker path: from near yakhchal door toward camera-right foreground
    p0 = np.array([7.1, 0, -1.6]); p1 = np.array([5.9, 0, 3.1])
    pos = p0 * (1 - f) + p1 * f
    heading = p1 - p0; heading /= np.linalg.norm(heading)
    rot = math.atan2(heading[0], heading[2])
    walk_t = t * 0.82
    it, wl, wr, head = worker.items(tuple(pos), rot_y=rot, walk_t=walk_t, carry=True, pitch=0.045)
    items += it
    carry_block(items, wl, wr, rot)
    items.append(place2([blob_shadow(0.62, 0.62, 0.44)], T(pos[0], 0, pos[2]))[0])
    # background life: second worker crossing, woman with vessel near basin
    f2 = (t + 1.3) / 6.0
    q0 = np.array([-7.5, 0, -1.5]); q1 = np.array([4.5, 0, -3.2])
    qpos = q0 * (1 - f2) + q1 * f2
    qrot = math.atan2((q1 - q0)[0], (q1 - q0)[2])
    it2, _, _, _ = worker2.items(tuple(qpos), rot_y=qrot, walk_t=t * 0.8, phase=0.35)
    items += it2
    it3, _, _, _ = woman.items((5.9, 0, 6.9), rot_y=-2.25, walk_t=t * 0.12, phase=0.6,
                               headwear="scarf", beard=False)
    items += it3
    items += place2(vessel_v2(0.9, 1), T(5.35, 0, 6.45))
    # camera: gentle tracking dolly, medium close-up, worker large in frame
    cam = np.array([10.3 - 1.5 * f, 1.80 + 0.12 * math.sin(f * math.pi), 4.9 - 0.7 * f])
    tgt = pos + np.array([0, 1.12, 0])
    return items, dust(t, 70, (0, 1.5, 0)), tuple(cam), tuple(tgt), tuple(pos)

def scene_B(t):
    """5s: cinematic environment move, dome + wall shadow + basin + palms."""
    items = list(static_world()) + basin(sheet_frac=0.55)
    # two workers for scale: one carrying along path, one at basin edge
    f = t / 5.0
    p0 = np.array([4.6, 0, 1.2]); p1 = np.array([0.4, 0, -2.2])
    pos = p0 * (1 - f) + p1 * f
    rot = math.atan2((p1 - p0)[0], (p1 - p0)[2])
    it, wl, wr, _ = worker.items(tuple(pos), rot_y=rot, walk_t=t * 0.8 + 0.2, carry=True, pitch=0.045)
    items += it; carry_block(items, wl, wr, rot)
    it2, _, _, _ = worker2.items((-3.4, 0, 1.35), rot_y=0.25, walk_t=t * 0.10, phase=0.5)
    items += it2
    it3, _, _, _ = woman.items((6.4, 0, 7.6), rot_y=-2.6, walk_t=t * 0.5, phase=0.15,
                               headwear="scarf", beard=False)
    items += it3
    # hero palm sway near camera-right (dynamic, foreground framing)
    # camera arc NE -> N, dome hero, basin foreground, wall shadow visible right
    cam = np.array([20.5 - 4.0 * f, 7.0 - 1.9 * f, 3.5 - 5.5 * f])
    tgt = np.array([-1.2, 2.6, -3.2])
    return items, dust(t, 110, (0, 2.2, -2), (24, 4.5, 24)), tuple(cam), tuple(tgt), (0, 0, -3)

def scene_C(t):
    """4s: macro glide over basin water -> forming ice sheet -> ice block."""
    f = t / 4.0
    sheet = 0.30 + 0.48 * f
    items = list(static_world()) + basin(sheet_frac=sheet)
    # crystal spikes growing at sheet edge
    rng = np.random.default_rng(31)
    edge_x = -5.27 + 10.55 * sheet
    m_crystal = MAT("#f2fbff", tex("frost"), rough=0.28, bump=0.5, translucency=0.8,
                    spec=2.0, reflect=1.8, alpha=0.96, clearcoat=0.5)
    spikes = []
    for i in range(64):
        z = BASIN[2] + rng.uniform(-2.05, 2.05)
        x = edge_x + rng.uniform(-0.55, 0.30)
        hh = rng.uniform(0.035, 0.11) * (0.55 + 0.65 * f)
        spikes.append(Item(cyl(0.045, 0.004, hh, 6), m_crystal,
                           T(x, 0.43, z) @ RX(rng.uniform(-0.35, 0.35)) @ RZ(rng.uniform(-0.35, 0.35)),
                           cast_shadow=False))
    items += spikes
    # frost patches floating on open water
    # hero ice block on stone slab at basin SE rim, melt puddle + droplets
    slab = np.array([3.55, 0.0, 7.55])
    items.append(Item(grid_box(1.35, 0.22, 1.05, 6, 1, 5, jitter=0.008, chamfer=0.05, seed=8),
                      m_stone, T(slab[0], 0.11, slab[2])))
    items += place2(ice_block_v2(0.78, 0.48, 0.52, seed=5), T(slab[0], 0.47, slab[2]) @ RY(-0.42))
    items.append(Item(plane(1.5, 1.15), m_water, T(slab[0], 0.235, slab[2]), cast_shadow=False))
    m_drop = MAT("#dff4fd", None, rough=0.05, fresnel=1.8, spec=2.6, reflect=2.6, alpha=0.85, clearcoat=0.8)
    for i in range(26):
        a = rng.uniform(0, 6.28); rr = rng.uniform(0.1, 0.42)
        items.append(Item(sphere(rng.uniform(0.012, 0.03), 8, 7), m_drop,
                          T(slab[0] + math.cos(a) * rr, 0.725, slab[2] + math.sin(a) * rr * 0.7),
                          cast_shadow=False))
    # second block + vessel behind for depth
    items += place2(ice_block_v2(0.62, 0.40, 0.44, seed=7), T(4.85, 0.42, 6.7) @ RY(0.3))
    items += place2(vessel_v2(1.0, 0), T(5.15, 0, 8.7))
    # camera: low glide west->east over water, ending on hero block
    cam = np.array([-3.9 + 4.8 * f, 1.95 - 0.55 * f, 8.15 + 1.45 * f])
    tgt = np.array([-1.7 + 5.25 * f, 0.40 + 0.15 * f, 4.5 + 2.95 * f])
    # melt drips
    parts = dust(t, 40, (0, 1.0, 5), (12, 2, 8))
    for i in range(7):
        ph = (t * 0.9 + i / 7) % 1.0
        parts.append(((slab[0] - 0.34, 0.62 - ph * 0.36, slab[2] + 0.18), 0.02,
                      (0.85, 0.95, 1.0, 0.55 * (1 - ph))))
    return items, parts, tuple(cam), tuple(tgt), (0.5, 0, 4.5)

SCENES = {"A": (scene_A, 4.0, "TEST_A_Human_Carrying_Ice.mp4", 9.0, 40),
          "B": (scene_B, 5.0, "TEST_B_Yakhchal_Environment.mp4", 21.0, 44),
          "C": (scene_C, 4.0, "TEST_C_Ice_Water_Macro.mp4", 10.0, 42)}
SFX = {"A": [(0, "wind", 0.16, 4), (0.2, "birds", 0.10, 3.6)] +
            [(0.25 + i * 0.61, "step", 0.20, 0.22) for i in range(6)],
       "B": [(0, "wind", 0.18, 5), (0.3, "birds", 0.12, 4.4), (1.2, "water", 0.10, 3.6)] +
            [(0.4 + i * 0.62, "step", 0.12, 0.22) for i in range(7)],
       "C": [(0, "wind", 0.10, 4), (0, "water", 0.16, 4)] +
            [(0.5 + i * 0.55, "tick", 0.10, 0.12) for i in range(6)] +
            [(3.1, "splash", 0.14, 0.5)]}

def label_img(img, text):
    im = Image.fromarray(img).convert("RGBA")
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(EN_FONT, 34)
    tw = d.textlength(text, font=font)
    d.rounded_rectangle([28, 28, 28 + tw + 36, 92], 12, fill=(12, 14, 20, 190))
    d.rectangle([28, 28, 38, 92], fill=(255, 212, 0, 255))
    d.text((52, 42), text, font=font, fill=(255, 255, 255, 255))
    return np.asarray(im.convert("RGB"))

def render_still(key, t, w=540, h=960, ss=1.25):
    fn, dur, _out, shadow_r, fov = SCENES[key]
    r = RendererV2(w, h, supersample=ss, shadow_size=2048); r.dynamic = False; r.shadow_every = 1
    env_arr = np.asarray(Image.open(f"{HYBRID}/env_equirect_1024.png").convert("RGBA"))
    r.set_env_texture("hdri_env", env_arr)
    items, parts, cam, tgt, shadow_c = fn(t)
    t0 = time.time()
    img = r.render(items, parts, cam, tgt, fov, make_env(shadow_r), t, shadow_center=shadow_c)
    return img, time.time() - t0, len(items)

def previews(round_no):
    os.makedirs(PREV, exist_ok=True)
    times = {"A": [0.4, 1.6, 2.8, 3.7], "B": [0.4, 1.8, 3.2, 4.6], "C": [0.4, 1.6, 2.8, 3.7]}
    for key in "ABC":
        for t in times[key]:
            img, dt, n = render_still(key, t)
            p = os.path.join(PREV, f"test{key}_r{round_no}_t{t:.1f}.png")
            Image.fromarray(img).save(p)
            print(p, f"{dt:.2f}s items={n}", flush=True)

def bench():
    for key in "ABC":
        fn, dur, _o, shadow_r, fov = SCENES[key]
        r = RendererV2(1080, 1920, supersample=1.0, shadow_size=1536)
        r.dynamic = False; r.shadow_every = 2
        env_arr = np.asarray(Image.open(f"{HYBRID}/env_equirect_1024.png").convert("RGBA"))
        r.set_env_texture("hdri_env", env_arr)
        times = []
        for i in range(8):
            t = dur * (0.2 + 0.09 * i)
            items, parts, cam, tgt, shadow_c = fn(t)
            t0 = time.time()
            r.render(items, parts, cam, tgt, fov, make_env(shadow_r), t, shadow_center=shadow_c)
            times.append(time.time() - t0)
        print(key, "1080x1920 ss1.0 shadow1536 every2 avg", round(float(np.mean(times[1:])), 3),
              "times", [round(x, 2) for x in times], flush=True)

def render_clip(key):
    fn, dur, out_name, shadow_r, fov = SCENES[key]
    frames = int(dur * FPS)
    r = RendererV2(1080, 1920, supersample=1.0, shadow_size=1536)
    r.dynamic = False; r.shadow_every = 2
    env_arr = np.asarray(Image.open(f"{HYBRID}/env_equirect_1024.png").convert("RGBA"))
    r.set_env_texture("hdri_env", env_arr)
    env = make_env(shadow_r)
    work = os.path.join(PROJ, "render"); os.makedirs(work, exist_ok=True)
    silent = os.path.join(work, f"test{key}_silent.mp4")
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                             "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", silent],
                            stdin=subprocess.PIPE)
    times = []; tris = 0
    for f in range(frames):
        t = f / FPS; t0 = time.time()
        items, parts, cam, tgt, shadow_c = fn(t)
        if f == frames // 2:
            tris = sum(len(it.mesh.idx) // 3 for it in items)
        img = r.render(items, parts, cam, tgt, fov, env, t, shadow_center=shadow_c)
        img = label_img(img, f"TEST {key} — QUALITY V2")
        proc.stdin.write(np.ascontiguousarray(img, dtype=np.uint8).tobytes())
        times.append(time.time() - t0)
        if f % 60 == 0: print(key, f, "/", frames, f"avg {np.mean(times):.2f}s", flush=True)
    proc.stdin.close(); proc.wait()
    wav = os.path.join(work, f"test{key}.wav")
    write_wav(wav, synth_sfx(SFX[key], dur=dur, seed=7))
    out = os.path.join(OUTDIR, out_name)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", wav, "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "128k", "-af", "loudnorm=I=-16:TP=-1.5",
                    "-t", str(dur), "-movflags", "+faststart", out], check=True)
    stats = dict(test=key, frames=frames, avg_frame_s=round(float(np.mean(times)), 3),
                 worst_frame_s=round(float(np.max(times)), 3), triangles_mid=tris,
                 extrapolate_2700_min=round(float(np.mean(times)) * 2700 / 60, 1), out=out)
    print(json.dumps(stats), flush=True)
    return stats

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if cmd == "preview": previews(sys.argv[2] if len(sys.argv) > 2 else "1")
    elif cmd == "bench": bench()
    elif cmd == "render":
        keys = "ABC" if sys.argv[2] == "all" else sys.argv[2]
        all_stats = [render_clip(k) for k in keys]
        with open(os.path.join(PROJ, "render_stats.json"), "w") as fh:
            json.dump(all_stats, fh, indent=1)
