#!/usr/bin/env python3
"""V12 capability-test scene builder + runner (Sec37 Tests 01-10).

CODE ONLY in this task: scenes are *built* (items/camera/env/post + metadata)
without creating a GL context. Rendering happens only when an operator later
runs --mode preview|clip|bench with a free render slot (and no RENDER_LOCK).

Stack:
  * renderer/renderer_v3.py       -- Material/Item/InstancedItem/Environment/
                                     PostSettings/Renderer (MRT, depth AO,
                                     DOF, #FFD400 inverted-hull outline,
                                     texel-snapped alpha-tested shadows).
  * asset_import/glb_loader_v3.py -- load_glb_v3(), pose_items()/static_items(),
                                     materials BY NAME (never by index).
  * asset_import/imported_yakhchal/ + imported/ -- camel ANM_018, palm PLT_005,
                                     windcatcher HSE_HIST_009, amphora OBJ_036,
                                     matka OBJ_033, robe CLO_039, tunic CLO_040,
                                     humans HUM_IND_001/002, dunes TER_016,
                                     adobe MAT_018 / water MAT_026 PBR zips.
                                     ALL provisional / no hero approval
                                     (YAKHCHAL_CANDIDATES.md); these tests are
                                     the visual-inspection pass that promotes
                                     or demotes them.
  * renderer/baseline_v2/assets_v2.py -- OPTIONAL (lazy, opt-in): procedural
                                     brick/ice/palm textures + grid_box etc.
                                     Importing it pulls prod.py/engine2 and its
                                     1024px texture generators are CPU-heavy,
                                     so it is OFF by default; equivalent
                                     lightweight procedural builders below are
                                     used instead. Enable with --assets-v2 or
                                     CAPABILITY_USE_ASSETS_V2=1 at render time.
                                     The yakhchal dome profile/buttresses/
                                     arch door follow quality_v2/tests_v2.py
                                     (assets_v2 lineage; no domed building
                                     exists in the library).
  * character_v3 (concurrent work, may not exist yet) -- guarded import with a
                                     defensive adapter; fallback is the
                                     imported human GLB pose. Expected
                                     protocol (any one of):
                                       build_character(kind, pose, t, matrix)
                                       make_character(...) / character_items(...)
                                       CharacterV3(kind).items(pose, t, matrix)
                                     returning items, (items, joints) or
                                     {"items": [...], "joints": {...}}.
                                     Anything else -> fallback + warning in
                                     scene metadata. Never raises.

Every test: 2-4 s clip spec at 1080x1920 native 60 fps, preview still times,
pass-criteria checklist, defect-inspection points (TEST_SPECS / scene metadata).

Runner:
  capability_tests.py --list
  capability_tests.py --test 1 --mode dry-run        # counts only, NO GL
  capability_tests.py --test all --mode dry-run --json out.json
  capability_tests.py --test 5 --mode preview        # stills + contact sheet
  capability_tests.py --test 5 --mode clip           # resumable segments -> mp4
  capability_tests.py --test 5 --mode bench          # profile_sync timings
Preview/clip/bench refuse to run while studio_v12/RENDER_LOCK exists
(--ignore-render-lock overrides; do not use while a production render runs).
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import re
import statistics
import subprocess
import sys
import time
import zipfile
from dataclasses import dataclass, field, replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
RENDERER_DIR = os.path.join(STUDIO, "renderer")
ASSET_DIR = os.path.join(STUDIO, "asset_import")
BASELINE_V2 = os.path.join(RENDERER_DIR, "baseline_v2")
IMPORTED = os.path.join(ASSET_DIR, "imported")
IMPORTED_YK = os.path.join(ASSET_DIR, "imported_yakhchal")
DEFAULT_OUT = os.path.join(HERE, "capability_output")
RENDER_LOCK = os.path.join(STUDIO, "RENDER_LOCK")

for _p in (RENDERER_DIR, ASSET_DIR, os.path.join(STUDIO, "environment"),
           os.path.join(STUDIO, "architecture"),
           os.path.join(STUDIO, "materials"), os.path.join(STUDIO, "animals"),
           os.path.join(STUDIO, "character"), os.path.join(STUDIO, "clothing")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from renderer_v3 import (  # noqa: E402
    ALPHA_BLEND, ALPHA_MASK, Environment, InstancedItem, Item, Material,
    MeshV3, PostSettings, TextureRef, hex_color, mat_look_at, mat_perspective,
)

try:
    import glb_loader_v3 as _glb
except Exception as _e:  # pragma: no cover - defensive
    _glb = None
    _GLB_ERR = repr(_e)
else:
    _GLB_ERR = None

WIDTH, HEIGHT, FPS = 1080, 1920, 60
OUTLINE_HEX = "#FFD400"

ASSETS = {
    "camel": os.path.join(IMPORTED_YK, "ANM_018_Camel.glb"),
    "robe": os.path.join(IMPORTED_YK, "CLO_039_Historical_Persian_robe.glb"),
    "tunic": os.path.join(IMPORTED_YK, "CLO_040_Historical_Persian_tunic.glb"),
    "windcatcher": os.path.join(IMPORTED_YK, "HSE_HIST_009_Windcatcher.glb"),
    "human1": os.path.join(IMPORTED_YK, "HUM_IND_001.glb"),
    "human2": os.path.join(IMPORTED_YK, "HUM_IND_002.glb"),
    "matka": os.path.join(IMPORTED_YK, "OBJ_033_Water_matka.glb"),
    "amphora": os.path.join(IMPORTED_YK, "OBJ_036_Amphora.glb"),
    "palm": os.path.join(IMPORTED_YK, "PLT_005_Palm.glb"),
    "dunes": os.path.join(IMPORTED_YK, "TER_016_Dunes.glb"),
    "adobe_zip": os.path.join(IMPORTED_YK, "MAT_018_Adobe.zip"),
    "water_zip": os.path.join(IMPORTED_YK, "MAT_026_Water.zip"),
    "terracotta_zip": os.path.join(IMPORTED, "MAT_025_Terracotta.zip"),
}

# Facing-axis corrections (radians, Y). Library GLB forward axes are UNVERIFIED
# (metadata-only acquisition); first preview pass must confirm each silhouette
# and adjust here -- that check is an explicit defect point in Tests 01/04/05.
ASSET_YAW = {"camel": 0.0, "human1": 0.0, "human2": 0.0, "robe": 0.0,
             "tunic": 0.0, "windcatcher": 0.0, "palm": 0.0}

USE_ASSETS_V2 = os.environ.get("CAPABILITY_USE_ASSETS_V2", "") == "1"
_assets_v2 = None
_assets_v2_err = None


def assets_v2():
    """Lazy opt-in import of baseline assets_v2 (heavy: prod.py + textures)."""
    global _assets_v2, _assets_v2_err
    if not USE_ASSETS_V2:
        return None
    if _assets_v2 is None and _assets_v2_err is None:
        try:
            if BASELINE_V2 not in sys.path:
                sys.path.insert(0, BASELINE_V2)
            import assets_v2 as _a
            _assets_v2 = _a
        except Exception as e:  # fall back to lightweight builders
            _assets_v2_err = repr(e)
    return _assets_v2


# --------------------------------------------------------------------- math
def T(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def RX(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4); m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c; return m


def RY(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4); m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c; return m


def RZ(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4); m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c; return m


def S(sx, sy=None, sz=None):
    m = np.eye(4)
    m[0, 0] = sx; m[1, 1] = sx if sy is None else sy
    m[2, 2] = sx if sz is None else sz
    return m


def clamp01(x):
    return max(0.0, min(1.0, float(x)))


def smooth(f):
    f = clamp01(f); return f * f * (3 - 2 * f)


def seg(t, t0, t1):
    return smooth((t - t0) / max(t1 - t0, 1e-9))


def lerp(a, b, f):
    return a + (b - a) * f


def lerp3(a, b, f):
    return tuple(lerp(float(a[i]), float(b[i]), f) for i in range(3))


def keyframe(t, keys):
    """keys: [(t, pos, target, fov, focus_m)] -> interpolated camera tuple.
    Smoothstep between keys: continuous Spidercam-style, no cuts."""
    if t <= keys[0][0]:
        k = keys[0]; return k[1], k[2], k[3], k[4]
    if t >= keys[-1][0]:
        k = keys[-1]; return k[1], k[2], k[3], k[4]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            f = smooth((t - a[0]) / max(b[0] - a[0], 1e-9))
            return (lerp3(a[1], b[1], f), lerp3(a[2], b[2], f),
                    lerp(a[3], b[3], f), lerp(a[4], b[4], f))
    k = keys[-1]; return k[1], k[2], k[3], k[4]


def orbit(t, center, radius, height, a0, a1, dur, target=None, fov=46.0):
    f = smooth(t / max(dur, 1e-9))
    a = lerp(a0, a1, f); r = radius[0] if isinstance(radius, tuple) else radius
    if isinstance(radius, tuple):
        r = lerp(radius[0], radius[1], f)
    h = lerp(height[0], height[1], f) if isinstance(height, tuple) else height
    pos = (center[0] + r * math.sin(a), h, center[2] + r * math.cos(a))
    return pos, (target or center), fov, r


# --------------------------------------------------------------------- scene
@dataclass
class Label:
    text: str
    anchor: tuple                 # world-space point the leader line touches
    t0: float = 0.0               # visible window (s); max 2-3 at once
    t1: float = 1e9
    side: str = "right"           # label box side of the anchor


@dataclass
class Arrow:
    p_from: tuple
    p_to: tuple
    t0: float = 0.0
    t1: float = 1e9
    color: str = OUTLINE_HEX


@dataclass
class Scene:
    test_id: int
    title: str
    t: float
    duration: float
    items: list
    cam_pos: tuple
    cam_target: tuple
    fov: float = 46.0
    env: Environment = field(default_factory=Environment)
    post: PostSettings = field(default_factory=PostSettings)
    particles: list = field(default_factory=list)
    labels: list = field(default_factory=list)
    arrows: list = field(default_factory=list)
    variants: list = field(default_factory=list)   # Test 08 comparison set
    shadow_size: int = 1536
    supersample: float = 1.0
    shadow_center: tuple = None
    near: float = 0.1
    far: float = 260.0
    metadata: dict = field(default_factory=dict)

    @property
    def spec(self):
        return TEST_SPECS[self.test_id]


def scene_counts(scene):
    items = inst = tris = transp = outlined = 0
    mats = set()
    for it in scene.items:
        n = getattr(it, "count", 1)
        items += 1; inst += n
        mesh = it.mesh
        tri = getattr(mesh, "tri_count", None)
        if tri is None:
            tri = len(np.asarray(mesh.idx).reshape(-1)) // 3
        tris += int(tri) * n
        transp += bool(getattr(it, "transparent", False))
        outlined += bool(getattr(it, "outline", False))
        mats.add(getattr(it.material, "name", "") or type(it.material).__name__)
    return {"items": items, "instances": inst, "triangles": tris,
            "transparent_items": transp, "outlined_items": outlined,
            "particles": len(scene.particles), "materials": len(mats)}


# --------------------------------------------------------------------- env
def desert_env(shadow_radius=16.0, fog=0.0038, sun=(0.52, 0.60, 0.74),
               exposure=0.80):
    """Quality-V2 desert morning (tests_v2.make_env), renderer_v3 fields."""
    env = Environment()
    env.sun_dir = np.asarray(sun, float)
    env.sun_dir /= np.linalg.norm(env.sun_dir)
    env.sun_color = tuple(np.array(hex_color("#ffe0b0")) * 2.25)
    env.fill_dir = np.array([-0.55, 0.4, -0.6]); env.fill_dir /= np.linalg.norm(env.fill_dir)
    env.fill_color = tuple(np.array(hex_color("#b8d2f0")) * 0.34)
    env.sky_top = tuple(np.array(hex_color("#1e5aa6")) * 1.25)
    env.sky_horizon = tuple(np.array(hex_color("#c3d5e2")) * 1.0)
    env.sky_ambient = tuple(np.array(hex_color("#a8c8e8")) * 0.38)
    env.ground_ambient = tuple(np.array(hex_color("#8a7a5c")) * 0.46)
    env.fog_color = tuple(np.array(hex_color("#d3d8c4")) * 0.95)
    env.fog_density = fog
    env.exposure = exposure; env.bloom_strength = 0.22; env.vignette = 0.24
    env.shadow_radius = shadow_radius; env.shadow_strength = 0.95
    return env


def post(ao=True, dof=False, focus=4.0, aperture=12.0, ao_strength=0.55):
    p = PostSettings()
    p.enable_depth_ao = ao; p.ao_strength = ao_strength
    p.enable_dof = dof; p.dof_focus_m = focus; p.dof_aperture_px = aperture
    return p


# --------------------------------------------------------------------- textures (lightweight)
_TEX = {}


def _noise_tex(name, base, amp=0.08, size=256, seed=3, brick=False):
    if name in _TEX:
        return _TEX[name]
    rng = np.random.default_rng(seed)
    small = rng.normal(0, 1, (16, 16)).astype(np.float32)
    from PIL import Image
    blotch = np.asarray(Image.fromarray(
        ((small - small.min()) / (np.ptp(small) + 1e-9) * 255).astype(np.uint8)
    ).resize((size, size), Image.BICUBIC), np.float32) / 255.0 - 0.5
    img = np.zeros((size, size, 4), np.float32)
    img[..., :3] = np.asarray(base, float); img[..., 3] = 255
    img[..., :3] *= (1 + blotch[..., None] * 2 * amp)
    img[..., :3] += rng.normal(0, 5, (size, size, 1))
    if brick:  # mud-brick courses + mortar lines (assets_v2 brick_v2, lite)
        bh, bw = 32, 85
        for row in range(size // bh + 1):
            y = row * bh
            img[max(y - 2, 0):y + 2, :, :3] *= 0.82
            off = (row % 2) * bw // 2
            for col in range(-1, size // bw + 2):
                x = col * bw + off
                img[y:y + bh, max(x - 2, 0):x + 2, :3] *= 0.85
                tone = rng.uniform(0.93, 1.05)
                img[y + 2:y + bh - 2, max(x + 2, 0):x + bw - 2, :3] *= tone
    ref = TextureRef(name=name, array=np.ascontiguousarray(
        np.clip(img, 0, 255).astype(np.uint8)))
    _TEX[name] = ref
    return ref


def zip_material(zip_path, name, rough_fallback=0.88, tex_repeat=(6, 3),
                 ripple=0.0, alpha=1.0):
    """Library PBR pack (BaseColor/Normal/ORM + surface.json) -> Material.
    ORM packing R=AO, G=roughness, B=metallic matches both the ao_texture (R)
    and metallic_roughness_texture (G/B) slots, so one array serves both."""
    key = ("zip", zip_path, name)
    if key in _TEX:
        m = _TEX[key].copy(); m.tex_repeat = tex_repeat; return m
    from PIL import Image
    surf = {}
    with zipfile.ZipFile(zip_path) as z:
        names = {os.path.basename(n).lower(): n for n in z.namelist()}
        def img(cands):
            for c in cands:
                if c in names:
                    return np.asarray(Image.open(
                        io.BytesIO(z.read(names[c]))).convert("RGBA"))
            return None
        base = img(["basecolor.png", "base_color.png", "albedo.png"])
        normal = img(["normal.png"])
        orm = img(["orm.png", "metallicroughness.png"])
        if "surface.json" in names:
            surf = json.loads(z.read(names["surface.json"]).decode("utf-8", "replace"))
    stem = os.path.splitext(os.path.basename(zip_path))[0]
    def ref(slot, arr):
        return TextureRef(name=f"{stem}:{slot}", array=arr) if arr is not None else None
    m = Material(color="#ffffff", roughness=float(
        surf.get("fallback_roughness", surf.get("roughness", rough_fallback))),
        texture=ref("base", base), normal_texture=ref("normal", normal),
        metallic_roughness_texture=ref("orm", orm), ao_texture=ref("orm", orm),
        tex_repeat=tex_repeat, bump_strength=0.0 if normal is not None else 0.6,
        normal_strength=0.5, ao_strength=0.55,
        ripple=ripple, alpha=alpha, name=name)
    if alpha < 0.999:
        m.alpha_mode = ALPHA_BLEND
    _TEX[key] = m
    return m.copy()


def mat_sand():
    a = assets_v2()
    if a is not None:
        return a.MAT("#ffffff", a.tex("sand"), rep=(17, 17), rough=1.0, bump=0.5)
    return Material(color="#e2c99c", roughness=1.0, bump_strength=0.35,
                    texture=_noise_tex("cap_sand", (204, 176, 130), 0.07, seed=4),
                    tex_repeat=(26, 26), name="sand")


def mat_brick(rep=(26, 7), adobe=True):
    if adobe and os.path.exists(ASSETS["adobe_zip"]):
        try:
            m = zip_material(ASSETS["adobe_zip"], "adobe_mat018",
                             tex_repeat=rep)
            m.color = (0.80, 0.74, 0.68); m.double_sided = True
            return m
        except Exception:
            pass
    a = assets_v2()
    if a is not None:
        return a.MAT("#e9dcc2", a.tex("brick"), rep=rep, rough=0.96, bump=0.85)
    return Material(color="#e2cda6", roughness=0.96, bump_strength=0.85,
                    texture=_noise_tex("cap_brick", (206, 172, 124), 0.06,
                                       seed=7, brick=True),
                    tex_repeat=rep, name="brick")


def mat_wood():
    return Material(color="#8a6742", roughness=0.9, bump_strength=0.6,
                    texture=_noise_tex("cap_wood", (150, 112, 74), 0.10, seed=9),
                    name="wood")


def mat_dark():
    return Material(color="#33261a", roughness=1.0, name="dark_recess")


def mat_stone(rep=(6, 1.2)):
    return Material(color="#cdbb96", roughness=0.97, bump_strength=1.0,
                    texture=_noise_tex("cap_stone", (190, 172, 144), 0.08, seed=8),
                    tex_repeat=rep, name="stone")


def ice_materials():
    """Layered ice (quality_v2 ice_materials): shell + core + frost cap.
    Hero ice sets cast_shadow/write_gbuffer explicitly at item level."""
    a = assets_v2()
    if a is not None:
        return a.ice_materials()
    shell = Material(color="#dcedf2", roughness=0.27, bump_strength=0.7,
                     fresnel_strength=0.7, translucency=0.45, spec_boost=1.4,
                     reflect_strength=1.1, alpha=0.94, clearcoat=0.35,
                     alpha_mode=ALPHA_BLEND,
                     texture=_noise_tex("cap_ice", (226, 240, 244), 0.09, seed=11),
                     tex_repeat=(2, 2), name="ice_shell")
    core = Material(color="#cfe7f2", roughness=0.5, translucency=0.6,
                    alpha=0.16, alpha_mode=ALPHA_BLEND,
                    emissive="#9fc8dc", emissive_strength=0.04, name="ice_core")
    frost = Material(color="#f4f8f8", roughness=0.78, bump_strength=0.9,
                     translucency=0.35, spec_boost=0.9, alpha=0.99,
                     alpha_mode=ALPHA_BLEND,
                     texture=_noise_tex("cap_frost", (238, 244, 246), 0.07, seed=13),
                     tex_repeat=(3, 2), name="frost")
    return shell, core, frost


def water_material():
    if os.path.exists(ASSETS["water_zip"]):
        try:
            m = zip_material(ASSETS["water_zip"], "water_mat026",
                             rough_fallback=0.12, tex_repeat=(7, 3),
                             ripple=0.16, alpha=0.95)
            if m.texture is not None and m.texture.array is not None:
                arr = np.asarray(m.texture.array, float)
                gray = arr[..., :3].mean(axis=2, keepdims=True)
                arr[..., :3] = arr[..., :3] * 0.32 + gray * 0.68
                arr[..., :3] = arr[..., :3] * 0.72 + 62.0
                m.texture = TextureRef(
                    name="water_mat026:desat",
                    array=np.clip(arr, 0, 255).astype(np.uint8))
            m.color = tuple(np.array(hex_color("#7fa3b2")))
            m.fresnel_strength = 1.2; m.translucency = 0.15
            m.spec_boost = 1.8; m.reflect_strength = 1.2; m.clearcoat = 0.5
            m.normal_strength = 0.45
            return m
        except Exception:
            pass
    return Material(color="#8fb8c8", roughness=0.12, fresnel_strength=1.9,
                    translucency=0.25, spec_boost=2.6, ripple=0.34,
                    reflect_strength=1.9, alpha=0.92, clearcoat=0.8,
                    alpha_mode=ALPHA_BLEND, name="water")


# --------------------------------------------------------------------- geometry (lightweight)
def _mesh(pos, norm, uv, idx, name):
    return MeshV3(np.asarray(pos, np.float32), np.asarray(norm, np.float32),
                  np.asarray(uv, np.float32), np.asarray(idx, np.uint32), name=name)


def _smooth_normals(pos, idx):
    pos = np.asarray(pos, float); tri = pos[np.asarray(idx).reshape(-1, 3)]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n = np.zeros_like(pos)
    for k in range(3):
        np.add.at(n, np.asarray(idx).reshape(-1, 3)[:, k], fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
    return (n / ln).astype(np.float32)


def grid_box(w, h, d, nx=7, ny=5, nz=5, jitter=0.0, chamfer=0.0, seed=2,
             name="gridbox"):
    a = assets_v2()
    if a is not None:
        return a.grid_box(w, h, d, nx, ny, nz, jitter=jitter,
                          chamfer=chamfer, seed=seed, name=name)
    rng = np.random.default_rng(seed)
    pos, uv, idx = [], [], []
    faces = [(2, 1, 0, 1, nx, ny, w, h, d / 2), (2, -1, 0, 1, nx, ny, w, h, d / 2),
             (0, 1, 2, 1, nz, ny, d, h, w / 2), (0, -1, 2, 1, nz, ny, d, h, w / 2),
             (1, 1, 0, 2, nx, nz, w, d, h / 2), (1, -1, 0, 2, nx, nz, w, d, h / 2)]
    for axis, sign, ua, va, nu, nv, su, sv, depth in faces:
        base = len(pos)
        for j in range(nv + 1):
            for i in range(nu + 1):
                fu, fv = i / nu, j / nv
                p = np.zeros(3)
                p[ua] = (fu - 0.5) * su; p[va] = (fv - 0.5) * sv
                p[axis] = sign * depth
                e = min(min(fu, 1 - fu) * su, min(fv, 1 - fv) * sv)
                if chamfer > 0 and e < chamfer:
                    p[axis] -= sign * (chamfer - e) * 0.85
                if jitter > 0 and 0 < i < nu and 0 < j < nv:
                    p[axis] += sign * rng.normal(0, jitter)
                pos.append(tuple(p)); uv.append((fu, fv))
        # ua x va orientation vs face axis: (2,0,1)->+, (0,2,1)->-, (1,0,2)->-
        orient = 1 if (axis, ua, va) in [(2, 0, 1), (0, 1, 2), (1, 2, 0)] else -1
        for j in range(nv):
            for i in range(nu):
                q = base + j * (nu + 1) + i; b = q + nu + 1
                idx += [q, q + 1, b, q + 1, b + 1, b] \
                    if sign * orient > 0 else [q, b, q + 1, q + 1, b, b + 1]
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def box(w, h, d, name="box"):
    return grid_box(w, h, d, 1, 1, 1, name=name)


def plane(w, d, name="plane"):
    pos = [(-w/2, 0, -d/2), (w/2, 0, -d/2), (w/2, 0, d/2), (-w/2, 0, d/2)]
    return _mesh(pos, [(0, 1, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)],
                 [0, 2, 1, 0, 3, 2], name)


def lathe(profile, seg=40, name="lathe"):
    """profile: [(radius, y), ...] bottom->top, revolved about Y."""
    pos, uv, idx = [], [], []
    for j, (r, y) in enumerate(profile):
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            pos.append((r * math.cos(a), y, r * math.sin(a)))
            uv.append((i / seg, j / max(len(profile) - 1, 1)))
    for j in range(len(profile) - 1):
        for i in range(seg):
            q = j * (seg + 1) + i; b = q + seg + 1
            idx += [q, b, q + 1, q + 1, b, b + 1]
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def cyl(r0, r1, h, seg=16, name="cyl"):
    return lathe([(max(r0, 1e-4), 0.0), (max(r1, 1e-4), h)], seg, name)


def sphere(r, seg=18, rings=12, name="sphere"):
    prof = []
    for j in range(rings + 1):
        a = -math.pi / 2 + j / rings * math.pi
        prof.append((max(r * math.cos(a), 1e-4), r * math.sin(a)))
    return lathe(prof, seg, name)


def tube(p0, p1, r, seg=8, name="tube"):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    axis = p1 - p0; ln = max(np.linalg.norm(axis), 1e-9); axis /= ln
    ref = np.array([0, 1, 0.]) if abs(axis[1]) < 0.9 else np.array([1, 0, 0.])
    u = np.cross(axis, ref); u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    pos, uv, idx = [], [], []
    for j, c in enumerate((p0, p1)):
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            pos.append(tuple(c + r * (math.cos(a) * u + math.sin(a) * v)))
            uv.append((i / seg, j))
    for i in range(seg):
        idx += [i, i + seg + 1, i + 1, i + 1, i + seg + 1, i + seg + 2]
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def cone(r, h, seg=12, name="cone"):
    return lathe([(r, 0.0), (1e-4, h)], seg, name)


def displaced_disc(size=170, seg=56, amp=2.2, flat_r=24.0, seed=8, name="ground"):
    rng = np.random.default_rng(seed)
    from PIL import Image, ImageFilter
    small = rng.normal(0, 1, (13, 13)).astype(np.float32)
    him = Image.fromarray(((small - small.min()) /
                           (np.ptp(small) + 1e-9) * 255).astype(np.uint8))
    him = him.resize((seg + 1, seg + 1), Image.BICUBIC).filter(
        ImageFilter.GaussianBlur(2))
    hgt = (np.asarray(him, np.float32) / 255 - 0.5) * 2
    pos, uv, idx = [], [], []
    for j in range(seg + 1):
        for i in range(seg + 1):
            x = (i / seg - 0.5) * size; z = (j / seg - 0.5) * size
            r = math.hypot(x, z + 2)
            f = clamp01((r - flat_r) / 26.0) ** 1.6
            pos.append((x, hgt[j, i] * amp * f - 0.02, z))
            uv.append((i / seg, j / seg))
    for j in range(seg):
        for i in range(seg):
            q = j * (seg + 1) + i; b = q + seg + 1
            idx += [q, b, q + 1, q + 1, b, b + 1]
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def mountain(radius=36, height=14, seed=1, name="mountain"):
    rng = np.random.default_rng(seed)
    seg, rings = 36, 7
    pos, uv, idx = [], [], []
    for j in range(rings + 1):
        f = j / rings
        r = radius * (1 - f) ** 1.25 + 0.01
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            n = (1 + 0.30 * math.sin(a * 3 + seed + f * 2.2)
                 + 0.18 * math.sin(a * 7 + seed * 2 - f * 3.0)
                 + 0.08 * math.sin(a * 13 + seed * 3))
            ridge = 1.0 - 0.35 * abs(math.sin(a * 2 + seed))
            pos.append((r * n * math.cos(a) + f * radius * 0.14 * math.sin(seed),
                        height * f ** 1.3 * ridge
                        + rng.normal(0, height * 0.02),
                        r * n * math.sin(a) * 0.72))
            uv.append((i / seg * 3, f))
    for j in range(rings):
        for i in range(seg):
            q = j * (seg + 1) + i; b = q + seg + 1
            idx += [q, b, q + 1, q + 1, b, b + 1]
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def blob_shadow(rx, rz, opacity=0.36):
    """Contact-shadow accent (depth AO is primary in V3; Test 08 A/Bs this)."""
    if "blob" not in _TEX:
        size = 128
        yy, xx = np.mgrid[0:size, 0:size]
        d = np.sqrt(((xx - size/2) / (size/2))**2 + ((yy - size/2) / (size/2))**2)
        img = np.zeros((size, size, 4), np.uint8)
        img[..., 3] = (np.clip(1 - d, 0, 1) ** 1.7 * 255).astype(np.uint8)
        _TEX["blob"] = TextureRef(name="cap_blob", array=img)
    m = Material(color="#1a140e", roughness=1.0, alpha=opacity,
                 alpha_mode=ALPHA_BLEND, texture=_TEX["blob"], name="blob")
    return Item(plane(rx * 2, rz * 2), m, T(0, 0.025, 0),
                cast_shadow=False, depth_write=False, name="blob_shadow")


def place(items, matrix):
    out = []
    for it in items:
        if isinstance(it, InstancedItem):
            out.append(InstancedItem(
                it.mesh, it.material,
                np.array([matrix @ m for m in it.matrices]),
                cast_shadow=it.cast_shadow, transparent=it.transparent,
                outline=it.outline, name=it.name))
        else:
            out.append(Item(it.mesh, it.material, matrix @ it.matrix,
                            highlight=it.highlight, cast_shadow=it.cast_shadow,
                            transparent=it.transparent, clip=it.clip,
                            depth_write=it.depth_write, outline=it.outline,
                            write_gbuffer=getattr(it, "write_gbuffer", False),
                            name=it.name))
    return out


def ice_block(w=0.66, h=0.44, d=0.44, seed=2, outline=False):
    a = assets_v2()
    if a is not None:
        items = a.ice_block_v2(w, h, d, seed=seed)
        items = [Item.from_legacy(it) for it in items]
    else:
        shell, core, frost = ice_materials()
        items = [
            Item(grid_box(w, h, d, 8, 6, 6, jitter=0.006, chamfer=0.075,
                          seed=seed), shell, np.eye(4), name="ice_shell"),
            Item(grid_box(w*.6, h*.52, d*.6, 5, 4, 4, jitter=0.012,
                          chamfer=0.08, seed=seed + 9), core, np.eye(4),
                 cast_shadow=False, name="ice_core"),
            Item(grid_box(w*.96, 0.055, d*.96, 7, 1, 5, jitter=0.008,
                          chamfer=0.05, seed=seed + 4), frost,
                 T(0, h/2 - 0.01, 0), cast_shadow=False, name="ice_frost"),
        ]
        crack = Material(color="#ffffff", roughness=0.6, alpha=0.22,
                         alpha_mode=ALPHA_BLEND, double_sided=True,
                         name="ice_crack")
        for cy_, rz_, ry_ in [(0.05, 0.5, 0.4), (-0.06, -0.35, -0.7)]:
            items.append(Item(plane(w * 0.5, d * 0.55), crack,
                              T(0, cy_ * h, 0) @ RY(ry_) @ RZ(rz_),
                              cast_shadow=False, name="ice_crack"))
    for it in items:  # BLEND ice must still ground itself (audit 2.4)
        if it.name in ("ice_shell", "") or it is items[0]:
            it.cast_shadow = True
            it.write_gbuffer = True
            it.outline = outline
            if outline:
                it.material = it.material.copy(outline=True, outline_width_px=3.0)
    return items


def dust(t, n=80, center=(0, 1.6, 0), spread=(16, 3.2, 16), seed=3):
    rng = np.random.default_rng(seed)
    base = rng.uniform(-0.5, 0.5, (n, 3)) * np.array(spread) + np.array(center)
    pos = base + np.array([0.35, 0.05, 0.12]) * t + np.stack(
        [np.sin(t * 0.9 + np.arange(n)) * 0.25,
         np.sin(t * 0.7 + np.arange(n) * 1.7) * 0.18,
         np.cos(t * 0.8 + np.arange(n)) * 0.25], axis=1)
    sizes = rng.uniform(0.012, 0.035, n); alphas = rng.uniform(0.10, 0.30, n)
    return [(tuple(pos[i]), float(sizes[i]), (1.0, 0.92, 0.78, float(alphas[i])))
            for i in range(n)]


# --------------------------------------------------------------------- GLB assets
_ASSET_CACHE = {}


def glb_asset(key):
    if _glb is None:
        raise RuntimeError(f"glb_loader_v3 unavailable: {_GLB_ERR}")
    if key not in _ASSET_CACHE:
        path = ASSETS[key]
        if not os.path.exists(path):
            raise FileNotFoundError(f"asset {key}: {path} missing "
                                    "(fetch via asset_import/fetch_yakhchal.py)")
        _ASSET_CACHE[key] = _glb.load_glb_v3(path)
    return _ASSET_CACHE[key]


def _tag(items, prefix):
    for it in items:
        if not it.name:
            it.name = prefix
    return items


# Measured origin offsets (dry-run bounds): windcatcher footprint centre is
# +2.43m in local Z, palm crown centre (-0.36, -1.14); re-centre on placement.
ASSET_CENTER = {"windcatcher": (0, 0, -2.43), "palm": (0.36, 0, 1.14)}


_MAT_OVERRIDES = {
    "camel": [(r"mantle|chest|honey|mane",
               {"bump_strength": 0.06, "roughness": 0.96,
                "color": (0.86, 0.78, 0.68)}),
              (r"charcoal", {"color": (0.16, 0.11, 0.07),
                             "roughness": 0.9})],
    "palm": [(r"foliage", {"color": (0.55, 0.66, 0.50), "roughness": 0.92,
                           "bump_strength": 0.15}),
             (r"cambium", {"color": (0.85, 0.78, 0.7), "roughness": 0.95})],
    "matka": [(r"glaze|slip", {"color": (0.82, 0.74, 0.7),
                               "roughness": 0.62, "bump_strength": 0.2})],
    "amphora": [(r"glaze|slip", {"color": (0.82, 0.74, 0.7),
                                 "roughness": 0.62, "bump_strength": 0.2})],
    "windcatcher": [(r"recess", {"color": (0.14, 0.1, 0.07)}),
                    (r"wall|brick|plinth", {"bump_strength": 0.25,
                                            "roughness": 0.95})],
    "dunes": [(r".", {"bump_strength": 0.1, "roughness": 1.0})],
}


def _override_materials(key, asset):
    rules = _MAT_OVERRIDES.get(key)
    if not rules:
        return None
    out = {}
    for name, m in asset.materials_by_name.items():
        mm = m.copy()
        for pat, attrs in rules:
            if re.search(pat, name, re.I):
                for k, v in attrs.items():
                    setattr(mm, k, v)
        out[name] = mm
    return out


def glb_static(key, matrix, name=None, outline=False):
    asset = glb_asset(key)
    if key in ASSET_CENTER:
        matrix = np.asarray(matrix, float) @ T(*ASSET_CENTER[key])
    mats = _override_materials(key, asset)
    try:
        items = asset.static_items(root_matrix=matrix,
                                   materials_by_name=mats)
    except TypeError:
        items = asset.static_items(root_matrix=matrix)
    if not items and asset.skinned_prims:
        items, _ = asset.pose_items(None, 0.0, matrix,
                                    materials_by_name=mats)
    if outline:
        for it in items:
            it.outline = True
    return _tag(items, name or key)


def glb_instanced(key, matrices, name=None):
    """One InstancedItem per prim: N copies, one draw each (palms/rocks)."""
    base = glb_static(key, np.eye(4), name=name or key)
    out = []
    for it in base:
        mats = np.array([np.asarray(m, float) @ it.matrix for m in matrices])
        out.append(InstancedItem(it.mesh, it.material, mats,
                                 cast_shadow=it.cast_shadow,
                                 transparent=it.transparent,
                                 name=f"{name or key}_inst"))
    return out


def pick_clip(asset, *preferred):
    for c in preferred:
        if c in asset.clips:
            return c
    return next(iter(asset.clips), None)


def glb_posed(key, clip, t, matrix, name=None, hide_regex=None,
              materials_by_name=None):
    asset = glb_asset(key)
    clip = pick_clip(asset, clip) if clip else None
    hidden = frozenset()
    if hide_regex:
        rx = re.compile(hide_regex, re.IGNORECASE)
        hidden = frozenset(n for n in asset.material_names if rx.search(n))
    if materials_by_name is None:
        materials_by_name = _override_materials(key, asset)
    items, pose = asset.pose_items(clip, t, matrix,
                                   materials_by_name=materials_by_name,
                                   hidden_names=hidden)
    return _tag(items, name or key), pose


def asset_bounds(items):
    lo = np.full(3, 1e9); hi = np.full(3, -1e9)
    for it in items:
        mats = it.matrices if isinstance(it, InstancedItem) else [it.matrix]
        pos = np.asarray(it.mesh.pos, float)
        if len(pos) == 0:
            continue
        corners = np.array([[x, y, z] for x in (pos[:, 0].min(), pos[:, 0].max())
                            for y in (pos[:, 1].min(), pos[:, 1].max())
                            for z in (pos[:, 2].min(), pos[:, 2].max())])
        for m in mats:
            w = (m[:3, :3] @ corners.T).T + m[:3, 3]
            lo = np.minimum(lo, w.min(axis=0)); hi = np.maximum(hi, w.max(axis=0))
    return lo, hi


# --------------------------------------------------------------------- character_v3 (guarded)
_CHAR_V3 = "unprobed"
_CHAR_V3_ERR = None


def character_v3():
    global _CHAR_V3, _CHAR_V3_ERR
    if _CHAR_V3 != "unprobed":
        return _CHAR_V3
    _CHAR_V3 = None
    for d in (os.path.join(STUDIO, "character"), HERE, STUDIO,
              os.path.join(STUDIO, "animation")):
        if os.path.exists(os.path.join(d, "character_v3.py")):
            if d not in sys.path:
                sys.path.insert(0, d)
            try:
                import character_v3 as mod
                _CHAR_V3 = mod
            except Exception as e:
                _CHAR_V3_ERR = repr(e)
            break
    return _CHAR_V3


def _coerce_character_result(res):
    if res is None:
        return None, {}
    if isinstance(res, dict):
        items = res.get("items")
        return (list(items), res.get("joints", {})) if items else (None, {})
    if isinstance(res, tuple) and len(res) == 2:
        return list(res[0]), (res[1] or {})
    if isinstance(res, (list, tuple)) and res and hasattr(res[0], "mesh"):
        return list(res), {}
    return None, {}


_CHAR_CACHE = {}

# Earthy Persian palette (round1 fallback robe/tunic were saturated
# blue/teal library defaults; character_v3 tints the weave instead).
_CHAR_SPECS = {
    ("human1", "robe"): dict(source="library_001", clothing="persian_robe",
                             robe_color=(98, 60, 40), trouser_color=(166, 146, 116), sash_color=(128, 52, 40),
                             headwear="turban", beard="short", beard_color=(74, 54, 40), headwear_color=(170, 148, 118), seed=1),
    ("human1", "tunic"): dict(source="library_001", clothing="persian_tunic",
                              robe_color=(80, 92, 68), trouser_color=(166, 146, 116), sash_color=(128, 52, 40),
                              headwear="turban", beard="short", beard_color=(74, 54, 40), headwear_color=(170, 148, 118), seed=2),
    ("human1", None): dict(source="library_001", clothing="persian_robe",
                           robe_color=(98, 60, 40), trouser_color=(166, 146, 116), headwear="turban",
                           beard="short", seed=1),
    ("human2", "tunic"): dict(source="library_002", clothing="persian_tunic",
                              robe_color=(104, 58, 62), sash_color=(150, 104, 52),
                              headwear="scarf", headwear_color=(168, 132, 96),
                              beard=None, seed=3),
    ("human2", "robe"): dict(source="library_002", clothing="persian_robe",
                             robe_color=(78, 92, 70), headwear="scarf",
                             headwear_color=(168, 132, 96), beard=None, seed=4),
    ("human2", None): dict(source="library_002", clothing="persian_tunic",
                           robe_color=(104, 58, 62), headwear="scarf",
                           headwear_color=(168, 132, 96), beard=None, seed=3),
}


def _character(kind, garment):
    key = (kind, garment)
    if key not in _CHAR_CACHE:
        mod = character_v3()
        if mod is None:
            return None
        # character_v3 imports clothing_v3 from studio/clothing (its own
        # sys.path setup); ensure that dir is importable here too.
        for d in (os.path.join(STUDIO, "clothing"),
                  os.path.join(STUDIO, "character")):
            if d not in sys.path:
                sys.path.insert(0, d)
        _CHAR_CACHE[key] = mod.CharacterV3(
            mod.CharacterSpec(**_CHAR_SPECS[key]))
    return _CHAR_CACHE[key]


def human_items(kind="human1", clip="Walk", t=0.0, matrix=None, garment=None,
                pose_hint=None, warnings=None, preset=None,
                preset_amount=1.0, carry=None):
    """character_v3 shared-pose garment + turban/scarf + beard (+ carry IK).

    Round-1 defect (2026-12-16 previews): the previous defensive adapter
    called CharacterV3(kind).items(pose, t, matrix) positionally, which
    does not match the real API, so every human silently fell back to the
    raw GLB host + garment posed on its own shorter skeleton (torn
    shoulders, saturated blue/teal, no headwear). This adapter uses the
    documented CharacterSpec/items(pos, rot_y, clip, t, preset, carry)
    protocol; matrix must be T(pos) @ RY(yaw) (all builders comply).
    carry: dict(block_w, block_h, block_d) -> palms-up IK; the returned
    joints dict then carries "block_matrix" for exact ice placement.
    Returns (items, joints_world, source_str)."""
    matrix = np.eye(4) if matrix is None else np.asarray(matrix, float)
    pos = tuple(float(v) for v in matrix[:3, 3])
    yaw = math.atan2(float(matrix[0, 2]), float(matrix[2, 2]))
    ch = _character(kind, garment)
    if ch is not None:
        clip_name = str(clip).lower() if clip else "observe"
        if clip_name == "bend" and preset is None:
            # authored Bend clip barely bends (round1 t03); preset is the
            # controlled spine/hip bend, amount driven by the builder.
            clip_name, preset = "observe", "bend"
        carry_spec = None
        if carry:
            mod = character_v3()
            carry_spec = mod.CarrySpec(**carry)
        items, info = ch.items(pos=pos, rot_y=yaw, clip=clip_name, t=t,
                               preset=preset, preset_amount=preset_amount,
                               carry=carry_spec)
        joints = dict(info.get("joints_world", {}))
        if "head_center_world" in info:
            joints["head_center"] = info["head_center_world"]
        if carry and "carry" in info:
            joints["block_matrix"] = info["carry"]["block_matrix"]
            joints["carry_info"] = info["carry"]
        return _tag(items, kind), joints, \
            f"character_v3:{kind}+{garment or 'default'}"
    if warnings is not None:
        warnings.append(f"character_v3 unavailable: {_CHAR_V3_ERR}")
    hide = r"veshti|woven|cotton" if garment else None
    items, pose = glb_posed(kind, clip, t, matrix, name=kind, hide_regex=hide)
    joints = dict(getattr(pose, "joint_positions", {}) or {})
    if garment:
        g_items, _ = glb_posed(garment, clip, t, matrix, name=garment)
        items += g_items
    return items, joints, f"glb-fallback:{kind}" + (f"+{garment}" if garment else "")


# --------------------------------------------------------------------- architecture / set pieces
def arch(w, h, depth, mat):
    items = [Item(box(0.20, h, depth), mat, T(-w/2, h/2, 0), name="arch"),
             Item(box(0.20, h, depth), mat, T(w/2, h/2, 0), name="arch")]
    for i in range(9):  # voussoir stones
        a = math.pi * i / 8
        items.append(Item(grid_box(0.30, 0.20, depth, 2, 2, 1, chamfer=0.03,
                                   seed=i), mat,
                          T(math.cos(a) * w/2, h + math.sin(a) * w/2, 0)
                          @ RZ(a - math.pi/2), name="arch"))
    return items


YK_PROFILE = [(5.65, 0.0), (5.58, 1.0), (5.50, 2.1), (5.40, 3.3), (5.24, 4.15),
              (4.90, 5.05), (4.36, 5.95), (3.64, 6.8), (2.80, 7.55),
              (1.90, 8.18), (1.04, 8.68), (0.40, 9.02), (0.12, 9.24)]


def yakhchal_dome(center=(0, 0, -9), clip=None, interior=False):
    """Procedural yakhchal (quality_v2 profile): lathe dome, string courses,
    buttresses, arched door, vents. clip=(nx,ny,nz,w) = cutaway plane
    (renderer discards dot(n,world)+w < 0). interior adds ice store + pit."""
    cx, cy, cz = center
    m_brick, m_brick_d = mat_brick((9, 2.2)), mat_brick((7, 2))
    m_wood, m_dark, m_stone = mat_wood(), mat_dark(), mat_stone()
    items = [Item(lathe(YK_PROFILE, 56), m_brick, T(cx, cy, cz),
                  clip=clip, name="yakhchal_dome")]
    for (r, y, hh) in [(5.46, 3.26, 0.20), (4.98, 4.98, 0.13),
                       (3.74, 6.72, 0.12), (2.06, 8.06, 0.10)]:
        items.append(Item(lathe([(r, y), (r + 0.03, y + hh/2), (r, y + hh)], 56),
                          m_brick_d, T(cx, cy, cz), clip=clip, name="dome_course"))
    for k in range(10):
        a = k * 2 * math.pi / 10 + 0.31
        if abs(a - math.pi/2) < 0.42:
            continue
        x, z = cx + 5.72 * math.cos(a), cz + 5.72 * math.sin(a)
        items.append(Item(grid_box(0.92, 3.35, 0.78, 3, 6, 3, jitter=0.008,
                                   chamfer=0.09, seed=k), m_brick_d,
                          T(x, cy + 1.67, z) @ RY(-a + math.pi/2),
                          clip=clip, name="buttress"))
        items.append(Item(cyl(0.66, 0.04, 0.85, 4), m_brick_d,
                          T(x, cy + 3.35, z) @ RY(-a + math.pi/4),
                          clip=clip, name="buttress_cap"))
    dz = cz + 5.52
    items += place(arch(1.55, 2.2, 0.42, m_brick_d), T(cx, cy, dz))
    items.append(Item(box(1.38, 2.75, 0.12), m_dark, T(cx, cy + 1.37, dz - 0.30),
                      name="door_recess"))
    for i in range(4):
        px = cx - 0.48 + i * 0.32
        mtx = T(px, cy + 1.18, dz - 0.10)
        if i == 3:
            mtx = T(cx + 0.62, cy + 1.18, dz - 0.10) @ RY(-0.55) @ T(-0.16, 0, 0)
        items.append(Item(box(0.30, 2.35, 0.06), m_wood, mtx,
                          name="door_plank"))
    items.append(Item(grid_box(2.4, 0.18, 0.95, 5, 1, 2, chamfer=0.05), m_stone,
                      T(cx, cy + 0.09, dz + 0.62), name="door_step"))
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        r, y = 4.62, 5.42
        x, z = cx + r * math.cos(a), cz + r * math.sin(a)
        items += place(arch(0.34, 0.5, 0.12, m_brick_d),
                       T(x, cy + y, z) @ RY(-a + math.pi/2) @ RX(-0.40))
        items.append(Item(box(0.28, 0.62, 0.08), m_dark,
                          T(x, cy + y + 0.36, z) @ RY(-a + math.pi/2) @ RX(-0.40),
                          clip=clip, name="vent"))
    items.append(Item(cyl(0.16, 0.05, 0.34, 12), m_brick_d,
                      T(cx, cy + 9.22, cz), clip=clip, name="dome_finial"))
    items.append(place([blob_shadow(7.6, 7.6, 0.40)], T(cx, cy, cz))[0])
    if interior:
        m_soil = Material(color="#6e5136", roughness=1.0, bump_strength=0.7,
                          texture=_noise_tex("cap_soil", (110, 82, 54), 0.12,
                                             seed=23),
                          tex_repeat=(5, 2), name="soil_section")
        items.append(Item(box(8.6, 1.9, 8.6), m_soil,
                          T(cx, cy - 0.95, cz), clip=clip,
                          name="soil_section"))
        items.append(Item(cyl(3.4, 3.4, 0.18, 36), mat_stone((8, 1)),
                          T(cx, cy - 1.12, cz), name="ice_pit_floor"))
        items.append(Item(lathe([(3.4, -1.05), (3.4, 0.22)], 36),
                          mat_brick((10, 1)), T(cx, cy, cz), name="ice_pit_wall"))
        m_straw = Material(color="#d9b96a", roughness=1.0, bump_strength=0.6,
                           name="straw")
        n = 0
        for layer in range(3):
            for gx in (-1.7, -0.55, 0.6, 1.75):
                for gz in (-1.1, 0.05, 1.2):
                    if math.hypot(gx, gz) > 2.5:
                        continue
                    y = cy - 0.80 + layer * 0.46
                    items += place(ice_block(0.95, 0.42, 0.85, seed=n + 2),
                                   T(cx + gx, y, cz + gz)
                                   @ RY(0.06 * ((n % 3) - 1)))
                    items.append(Item(box(1.02, 0.07, 0.92), m_straw,
                                      T(cx + gx, y - 0.25, cz + gz),
                                      name="straw_layer"))
                    n += 1
    if clip is not None:
        for it in items:
            if it.name not in ("blob_shadow", "ice_pit_floor",
                               "ice_pit_wall", "straw_layer") \
                    and not it.name.startswith("ice_"):
                it.clip = clip
    return items


def basin(center=(0, 0, 4.2), sheet_frac=0.0, water=True):
    bx, bz = center[0], center[2]
    items = []
    for (w, d, x, z) in [(11.4, 0.55, bx, bz - 2.55), (11.4, 0.55, bx, bz + 2.55),
                         (0.55, 4.6, bx - 5.42, bz), (0.55, 4.6, bx + 5.42, bz)]:
        items.append(Item(grid_box(w, 0.52, d, 12, 2, 2, jitter=0.008,
                                   chamfer=0.06, seed=3),
                          mat_brick((max(w, d) * 0.85, 0.55)), T(x, 0.26, z),
                          name="basin_rim"))
        items.append(Item(grid_box(w + 0.04, 0.10, d + 0.04, 12, 1, 2,
                                   chamfer=0.04, seed=4), mat_stone(),
                          T(x, 0.57, z), name="basin_coping"))
    items.append(Item(box(10.6, 0.10, 4.6),
                      Material(color="#4e4232", roughness=1.0, name="basin_floor"),
                      T(bx, 0.06, bz), cast_shadow=False, name="basin_floor"))
    for dx in (-2.65, 0.0, 2.65):
        items.append(Item(grid_box(0.30, 0.36, 4.6, 1, 2, 8, jitter=0.006,
                                   chamfer=0.05, seed=5), mat_brick((4, 0.5)),
                          T(bx + dx, 0.18, bz), name="basin_divider"))
    if water:
        items.append(Item(plane(10.55, 4.55), water_material(),
                          T(bx, 0.40, bz), cast_shadow=False, name="basin_water"))
    if sheet_frac > 0:
        _, _, frost = ice_materials()
        rng = np.random.default_rng(41)
        sheet_m = frost.copy(); sheet_m.color = (0.80, 0.88, 0.92)
        for i in range(5):
            frac = max(0.05, sheet_frac + rng.uniform(-0.08, 0.08))
            sw = 10.55 * frac
            zc = bz - 2.25 + (i + 0.5) * (4.5 / 5) + rng.uniform(-0.04, 0.04)
            sheet = Item(grid_box(sw, 0.06, 4.5/5 + 0.16, 12, 1, 3,
                                  jitter=0.016, chamfer=0.05, seed=i + 3),
                         sheet_m, T(bx - 5.27 + sw/2, 0.44, zc)
                         @ RY(rng.uniform(-0.02, 0.02)),
                         cast_shadow=False, name="ice_sheet")
            items.append(sheet)
    return items


def ground(size=180, flat_r=26.0):
    return [Item(displaced_disc(size, 56, 2.6, flat_r, seed=8), mat_sand(),
                 np.eye(4), cast_shadow=False, name="ground")]


def mountains():
    m = Material(color="#b09478", roughness=1.0, bump_strength=0.65,
                 texture=_noise_tex("cap_mtn", (176, 148, 116), 0.14, seed=21),
                 tex_repeat=(4, 2), name="mountain")
    items = []
    for i, (x, z, r, h) in enumerate([(-52, -74, 40, 12), (-10, -86, 50, 15),
                                      (42, -76, 40, 11), (78, -40, 34, 9),
                                      (-78, -38, 34, 9), (84, 22, 32, 7.5),
                                      (-84, 24, 32, 7.5), (12, 80, 48, 8)]):
        items.append(Item(mountain(r, h, seed=i * 2 + 1), m, T(x, -0.6, z),
                          cast_shadow=False, name="mountain"))
    return items


def props():
    """Amphora/matka at storage scale (library props are 0.28-0.34 m)."""
    items = []
    for key, x, z, s, ry in [("amphora", -6.9, 8.1, 2.0, 2.1),
                             ("matka", -6.2, 7.5, 1.4, 0.7),
                             ("matka", 2.9, -2.2, 1.5, 0.0),
                             ("matka", -3.1, -2.4, 1.3, 0.7),
                             ("amphora", 8.6, -1.6, 1.9, 0.4)]:
        items += glb_static(key, T(x, 0, z) @ RY(ry) @ S(s), name=key)
        items.append(place([blob_shadow(0.55, 0.55, 0.4)], T(x, 0, z))[0])
    return items


def arrow_3d(p_from, p_to, scale=1.0, pulse=0.0):
    """Educational arrow geometry (yellow emissive; overlay arrows also drawn)."""
    m = Material(color=OUTLINE_HEX, roughness=0.4, emissive=OUTLINE_HEX,
                 emissive_strength=0.55 + 0.3 * pulse, name="arrow_yellow")
    p0, p1 = np.asarray(p_from, float), np.asarray(p_to, float)
    d = p1 - p0; ln = max(np.linalg.norm(d), 1e-9); d /= ln
    head_base = p1 - d * 0.42 * scale
    items = [Item(tube(tuple(p0), tuple(head_base), 0.055 * scale, 8), m,
                  np.eye(4), cast_shadow=False, name="arrow_shaft")]
    # cone oriented along d via basis matrix
    up = np.array([0, 1, 0.]) if abs(d[1]) < 0.9 else np.array([1, 0, 0.])
    u = np.cross(up, d); u /= np.linalg.norm(u)
    v = np.cross(d, u)
    M = np.eye(4); M[:3, 0] = u; M[:3, 1] = d; M[:3, 2] = v; M[:3, 3] = head_base
    items.append(Item(cone(0.16 * scale, 0.42 * scale, 12), m, M,
                      cast_shadow=False, name="arrow_head"))
    return items



# --------------------------------------------------------------------- V13 hero v4 integration
try:
    import environment_v4 as _env4
    import architecture_v4 as _arch4
    import ice_water_v4 as _ice4
    import camel_v4 as _camel4
    _V4_ERR = None
except Exception as _e:  # fall back to V12 builders, never crash
    _env4 = _arch4 = _ice4 = _camel4 = None
    _V4_ERR = repr(_e)

_V12_ground, _V12_mountains = ground, mountains
_V12_dome, _V12_basin, _V12_ice_block = yakhchal_dome, basin, ice_block

def ground(size=180, flat_r=26.0):
    if _env4 is None:
        return _V12_ground(size, flat_r)
    return [_env4.terrain(size=max(size, 160), seg=96, flat_radius=flat_r)]

def mountains():
    if _env4 is None:
        return _V12_mountains()
    return _env4.mountain_range()

def yakhchal_dome(center=(0, 0, -9), clip=None, interior=False):
    if _arch4 is None:
        return _V12_dome(center, clip, interior)
    items = _arch4.yakhchal_v4(center=center, clip=clip, interior=interior)
    if interior:  # cutaway interior was near-black in r1: gentle warm lift
        for it in items:
            try:
                it.material = it.material.copy(
                    emissive="#8a6a4a", emissive_strength=0.22)
            except Exception:
                pass
    return items

def ice_block(w=0.66, h=0.44, d=0.44, seed=2, outline=False):
    if _ice4 is None:
        return _V12_ice_block(w, h, d, seed, outline)
    return _ice4.ice_block_v4(w, h, d, seed=seed, outline=outline)

def basin(center=(0, 0, 4.2), sheet_frac=0.0, water=True, t=0.0):
    if _ice4 is None or _arch4 is None:
        return _V12_basin(center, sheet_frac, water)
    bx, bz = center[0], center[2]
    items = []
    rim_m = _arch4.adobe_material(seed=13)
    cop_m = _arch4.stone_material(seed=14)
    for (w, d, x, z) in [(11.4, 0.55, bx, bz - 2.55), (11.4, 0.55, bx, bz + 2.55),
                         (0.55, 4.6, bx - 5.42, bz), (0.55, 4.6, bx + 5.42, bz)]:
        items.append(Item(grid_box(w, 0.52, d, 12, 2, 2, jitter=0.008,
                                   chamfer=0.06, seed=3), rim_m,
                          T(x, 0.26, z), name="basin_rim"))
        items.append(Item(grid_box(w + 0.04, 0.10, d + 0.04, 12, 1, 2,
                                   chamfer=0.04, seed=4), cop_m,
                          T(x, 0.57, z), name="basin_coping"))
    items.append(Item(box(10.6, 0.10, 4.6),
                      Material(color="#4e4232", roughness=1.0, name="basin_floor"),
                      T(bx, 0.06, bz), cast_shadow=False, name="basin_floor"))
    for dx in (-2.65, 0.0, 2.65):
        items.append(Item(grid_box(0.30, 0.36, 4.6, 1, 2, 8, jitter=0.006,
                                   chamfer=0.05, seed=5), rim_m,
                          T(bx + dx, 0.18, bz), name="basin_divider"))
    if water:
        items += place(_ice4.basin_ice_water(sheet_frac=max(sheet_frac, 0.0),
                                             time_s=t), T(bx, 0, bz))
    return items

def palms_v4(placements, t=0.0):
    """placements: [(x,z,height,seed)] -> leaflet palms with sway."""
    if _env4 is None:
        return glb_instanced("palm", [T(x, 0, z) @ S(h / 11.65)
                                      for x, z, h, sd in placements], name="palm")
    items = []
    for x, z, h, sd in placements:
        items += _env4.palm_tree(height=h, seed=sd, matrix=T(x, 0, z),
                                 sway_amp=0.012, sway_phase=sd * 1.7, time_s=t)
    return items

# --------------------------------------------------------------------- test specs
def _spec(title, duration, previews, purpose, assets, pass_criteria, defects,
          layers):
    return {"title": title, "duration_s": duration, "fps": FPS,
            "resolution": [WIDTH, HEIGHT], "frames": int(duration * FPS),
            "preview_times_s": previews, "purpose": purpose, "assets": assets,
            "pass_criteria": pass_criteria, "defect_points": defects,
            "quality_layers": layers}


TEST_SPECS = {
    1: _spec("Human portrait close-up", 3.0, [0.2, 1.5, 2.8],
        "Hero-distance face/hands/skin gate for HUM_IND_001 (+002 DOF background). "
        "Library face textures are 96-128px: this test decides hero vs midground.",
        ["HUM_IND_001 Observe", "HUM_IND_002 Observe", "CLO_039 robe"],
        ["Eyes read as eyes (sclera/iris/pupil), NOT leather/hair material "
         "(female index bug class); brows/lashes present, teeth/tongue hidden",
         "Skin: no cheek-mark/blemish relief, no plastic spec, translucency subtle",
         "Head/neck/shoulder proportions semi-realistic; hair silhouette clean, "
         "no scalp poke-through or floating shell",
         "Robe collar sits on neck/shoulders without clipping through chin/jaw",
         "DOF: hero face sharp, background figure soft, no foreground bleed halo",
         "Facing axis confirmed (ASSET_YAW) and gender/presentation recorded"],
        ["Eye material by name", "Face texture softness at 1080 wide",
         "Neck seam / collar intersection", "Hair cards vs scalp gap",
         "Skin bump turning colour marks into relief"],
        ["People", "Color", "Camera"]),
    2: _spec("Walk / turn / lift / carry", 4.0, [0.5, 1.4, 2.3, 3.5],
        "Locomotion + load handling: walk in, turn, Bend-lift an ice block, "
        "carry out. Foot planting, weight, grip and block grounding gate.",
        ["HUM_IND_001 Walk/Bend", "CLO_040 tunic", "procedural ice block"],
        ["Feet plant without visible sliding; stride speed matches ground speed",
         "Turn reads as weight shift, not a spinning statue; garment follows",
         "Lift: spine/knees bend, block leaves ground only when hands reach it",
         "Carry: palms under/against block, no interpenetration > ~5mm at "
         "preview scale, block pitch stable, torso counter-leans",
         "Ice casts a shadow and grounds the carrier (cast_shadow on BLEND)",
         "No joint candy-wrapper collapse at elbows/knees/shoulders"],
        ["Foot slide vs 1.2s Walk cycle", "Hand-block contact (no IK in GLB "
         "fallback: record gap honestly)", "Hem clipping shins during Bend",
         "Block floating before lift / sinking into palms"],
        ["People", "Effects", "Camera"]),
    3: _spec("Clothing bend / walk (robe vs tunic)", 4.0, [0.6, 1.8, 2.8, 3.8],
        "CLO_039 robe vs CLO_040 tunic fit on both hosts: Bend then Walk. "
        "Same 20,616-tri template, hem height is the only difference.",
        ["HUM_IND_001 + CLO_039", "HUM_IND_002 + CLO_040", "Bend/Walk clips"],
        ["Garment follows host skeleton with no lag, offset or scale mismatch",
         "Host default clothing (veshti/cotton/twill) fully hidden, no poke-through",
         "Bend: hem/knee/shoulder deformation without tearing or body clipping",
         "Walk: hem clears ankles/feet, no shin intersection each stride",
         "Weave/edging/piping materials read as cloth, not plastic or metal",
         "Robe-vs-tunic length difference clearly readable side by side"],
        ["Which host the garments were tailored on (fit on the other may fail)",
         "Double-layer z-fighting at torso", "Sleeve/arm intersection in Bend",
         "Identical-template repetition: colour variation needed"],
        ["People", "Shapes", "Color"]),
    4: _spec("Camel walk (ANM_018)", 4.0, [0.3, 1.3, 2.6, 3.7],
        "Only library camel: silhouette/hump correctness, Walk gait, ground "
        "contact, handler scale reference, dust at feet.",
        ["ANM_018_Camel Walk 1.30s/Look", "HUM_IND_001 handler", "matka load"],
        ["ONE hump (dromedary) -- two humps = FAIL for Persian setting",
         "Pacing gait: same-side legs move together, head/neck sway natural",
         "Feet contact ground each stride, no floating/sinking/sliding",
         "Head height ~2.65m reads correct against 1.74m handler; hump below head",
         "Neck/chest/tail deformation smooth, no joint collapse or texture tear",
         "Facing axis confirmed (ASSET_YAW); load sits on back without clipping"],
        ["Hump count", "Leg joints (only Limb/Shank/Foot: knee direction)",
         "128-256px textures at tracking distance", "Tail/ear detail absence"],
        ["People", "Shapes", "Air"]),
    5: _spec("Architecture: windcatcher house + yakhchal dome", 4.0,
             [0.2, 1.6, 2.8, 3.8],
        "HSE_HIST_009 village background vs procedural dome hero; adobe "
        "MAT_018 tiling on dome; scale/primitive-risk gate (house = 2,976 tris).",
        ["HSE_HIST_009 x2", "procedural yakhchal dome", "MAT_018 adobe",
         "amphora/matka props"],
        ["Dome silhouette + buttresses + arch door read at hero distance; "
         "adobe texture tiles without obvious repetition or stretching",
         "Windcatcher tower readable; house holds at its placed distance "
         "(record max camera distance before it reads primitive)",
         "Door/vents recessed dark, planks/beams give construction detail",
         "Shadows ground both buildings; no floating base or z-fighting decals",
         "Props (amphora/matka scaled x1.4-2.6) glaze not too glossy/modern"],
        ["96px house textures / 2,976-tri shell up close",
         "Adobe normal/ORM tiling seams on lathe UVs",
         "Lathe pole pinching at dome apex", "House facing axis"],
        ["Shapes", "Sun", "Color"]),
    6: _spec("Environment: dunes + palms + mountains + haze", 4.0,
             [0.2, 1.5, 2.7, 3.8],
        "Landscape depth stack: TER_016 dunes, instanced PLT_005 palms, "
        "procedural mountains, fog/haze + dust. Instancing draw-call gate.",
        ["TER_016_Dunes", "PLT_005_Palm x9 instanced", "procedural mountains"],
        ["Foreground/midground/background layers separate by haze, not washout",
         "Palm fronds alpha-test cleanly (no halo cards), shadows show fronds",
         "Instanced palms: 1 draw per prim, rotation/scale variety hides repeats",
         "Dunes heightfield blends into ground plane, no hard horizon seam",
         "Mountains read as hazy plateau, not cones; sky not pale/washed",
         "Dust particles subtle, no confetti"],
        ["64px palm textures / reverse-face leaf webs",
         "Dune texture 321px stretching", "Fog colour vs sky mismatch",
         "Palm trunk base floating on displaced ground"],
        ["Air", "Shapes", "Sun"]),
    7: _spec("Ice / water macro", 3.0, [0.2, 1.2, 2.2, 2.8],
        "Successor to Quality-V2 Test C with V3: layered ice, MAT_026 water "
        "ripple, growing ice sheet, crystal spikes, DOF focus pull.",
        ["procedural ice block/sheet", "MAT_026 water", "basin"],
        ["Ice reads translucent/frosted with internal structure, not blue plastic",
         "Water reflects sky, ripple normals move, not saturated flat blue",
         "Ice sheet edge grows irregularly; spikes at freezing front",
         "Melt droplets/drips catch specular; frost cap matte vs shell glossy",
         "DOF focus pull basin->hero block smooth, bokeh without banding",
         "Ice shadow grounds block on basin rim"],
        ["Core shell visible as inner box", "Water alpha sorting vs sheet",
         "Ripple scale too large/small at macro", "Bloom blowing out frost"],
        ["Effects", "Color", "Camera"]),
    8: _spec("Lighting / shadow / AO comparison", 3.0, [1.5],
        "A/B grid on one locked frame: depth AO on/off, shadow 1024/1536/2048, "
        "blob shadows on/off, low sun. Decides production lighting defaults.",
        ["mini integrated scene", "PostSettings depth AO", "shadow sizes"],
        ["AO on: contact darkening under feet/ice/pots without halo or "
         "over-darkening; honestly depth-AO, not SSAO",
         "Shadow 1536 vs 2048: edge quality vs measured ms/frame recorded; "
         "1024 swimming/aliasing judged",
         "Blob shadows: keep only if AO alone leaves feet floating",
         "No shadow acne/peter-panning at chosen normal offset; frond shadows "
         "alpha-tested",
         "Exposure/grade holds skin, brick and ice in one frame"],
        ["AO halo at depth discontinuities", "Shadow texel swimming on dolly",
         "Double-darkening AO+blob", "Low-sun long-shadow radius clipping"],
        ["Sun", "Quality"]),
    9: _spec("Camera: Spidercam move + DOF focus pull", 4.0,
             [0.2, 1.2, 2.2, 3.2, 3.9],
        "One continuous move: high wide -> dive to worker -> orbit -> rise "
        "reveal of dome; focus pulls worker->dome. No cuts, no obstructions.",
        ["village set", "worker + ice", "dome", "DOF"],
        ["Path continuous, eased, no jerk at keyframe joins; hero stays framed",
         "No building/palm blocks the worker or dome at any preview time",
         "Focus pull lands on dome as it becomes hero; aperture tasteful",
         "Parallax layers (palm/basin/dome/mountains) sell depth",
         "Near/far tightened per shot; no z-fighting at distance"],
        ["Frond/vessel obstruction (Quality-V2 B/C defect class)",
         "DOF foreground bleed during dive", "Target leading/lagging subject"],
        ["Camera", "Air"]),
    10: _spec("Integrated educational: outline, labels, cutaway", 4.0,
              [0.4, 1.6, 2.8, 3.8],
        "Teaching grammar: #FFD400 inverted-hull outline on carried ice, "
        "max 2-3 labels + arrows at once, animated dome cutaway to ice store.",
        ["dome cutaway + interior", "outlined ice", "labels/arrows",
         "windcatcher"],
        ["Outline is a constant-width yellow hull, material preserved inside; "
         "no tube-geometry fake, no whole-object tint",
         "Labels legible at 1080 wide, leader lines touch the right parts, "
         "never >3 at once, never covering the hero action",
         "Arrows point along airflow/load path, pulse subtle",
         "Cutaway reveals pit + stacked ice + straw layers; clip edge clean, "
         "interior lit enough to read",
         "Shot still works muted/without labels (visual story first)"],
        ["Outline width at hero distance / alpha fronds",
         "Clip plane cutting buttresses/vents awkwardly",
         "Interior too dark", "Label anchor drift during camera move"],
        ["Effects", "Camera", "Quality"]),
}

BUILDERS = {}  # filled below: test_id -> fn(t, warnings) -> Scene


def _scene(test_id, t, items, cam, env=None, post_=None, particles=None,
           labels=None, arrows=None, variants=None, shadow_size=1536,
           shadow_center=None, near=0.1, far=260.0, metadata=None):
    pos, target, fov, focus = cam
    if post_ is None:
        post_ = post()
    if getattr(post_, "enable_dof", False):
        post_.dof_focus_m = focus
    md = {"assets_v2_enabled": USE_ASSETS_V2,
          "glb_loader": "ok" if _glb else _GLB_ERR,
          "character_v3": ("present" if character_v3() is not None
                           else "absent (GLB fallback)")}
    md.update(metadata or {})
    return Scene(test_id=test_id, title=TEST_SPECS[test_id]["title"], t=t,
                 duration=TEST_SPECS[test_id]["duration_s"], items=items,
                 cam_pos=pos, cam_target=target, fov=fov,
                 env=env or desert_env(), post=post_,
                 particles=particles or [], labels=labels or [],
                 arrows=arrows or [], variants=variants or [],
                 shadow_size=shadow_size, shadow_center=shadow_center,
                 near=near, far=far, metadata=md)


def _village(dome=True, houses=True, palms=True, basin_=True):
    items = ground() + mountains()
    if dome:
        items += yakhchal_dome()
    if basin_:
        items += basin(sheet_frac=0.35)
    if houses:
        if _arch4 is not None:
            for x, z, ry, sd in [(13.5, -6, -0.7, 9), (-13.5, -6, 0.7, 21),
                                  (14, -15, -0.3, 33), (-14, -15, 0.35, 47)]:
                items += _arch4.persian_house(center=(x, 0, z), yaw=ry, seed=sd)
        else:
            for x, z, ry, s in [(12.5, -5, 0.9, 0.8), (-13, -5, 0.55, 0.85)]:
                items += glb_static("windcatcher", T(x, 0, z) @ RY(ry) @ S(s),
                                    name="windcatcher_house")
    if palms:
        items += palms_v4([(12.5, -8.5, 7.2, 31), (-12.5, -9, 6.8, 37),
                           (8.2, 13.5, 7.6, 41), (-8.8, 13, 7.0, 43),
                           (16.5, -13.5, 8.0, 53), (-18, 1.5, 7.4, 59)])
    items += props()
    return items


# --------------------------------------------------------------------- builders 01-10

def build_test_01(t=1.5, warnings=None):
    warnings = warnings if warnings is not None else []
    items = ground(60, flat_r=14) + yakhchal_dome(center=(-3.5, 0, -13))
    hero, joints, src = human_items(
        "human1", "Observe", t, T(0, 0, 0) @ RY(0.18),
        garment="robe", warnings=warnings)
    items += hero
    bg, _, src2 = human_items("human2", "Observe", t + 1.3,
                              T(1.7, 0, -3.4) @ RY(0.5), garment="tunic",
                              warnings=warnings)
    items += bg
    items.append(place([blob_shadow(0.55, 0.55, 0.38)], T(0, 0, 0))[0])
    items += glb_static("matka", T(-1.15, 0, -0.5) @ S(1.3), name="matka")
    head_y = 1.58
    if joints.get("head_center") is not None:
        head_y = float(joints["head_center"][1]) + 0.04
    cam = keyframe(t, [(0.0, (0.62, head_y + 0.10, 1.95), (0, head_y - 0.08, 0), 40, 2.05),
                       (3.0, (-0.55, head_y + 0.02, 1.62), (0, head_y - 0.10, 0),
                        40, 1.7)])
    return _scene(1, t, items, cam, env=desert_env(shadow_radius=7),
                  post_=post(ao=True, dof=True, aperture=9),
                  shadow_center=(0, 1, 0), near=0.05, far=70,
                  metadata={"character_source": src, "bg_source": src2,
                            "head_y_m": head_y, "warnings": warnings})


def build_test_02(t=2.3, warnings=None):
    warnings = warnings if warnings is not None else []
    items = _village()
    # East of basin (basin x -5.7..5.7, z 1.4..7.0): walk in -> turn ->
    # lift preset -> carry IK toward dome. Round1 path crossed the basin.
    p0, p1, p2 = np.array([8.2, 0, 7.6]), np.array([7.0, 0, 2.2]), \
        np.array([3.6, 0, -1.4])
    carry = None; preset = None; preset_amt = 1.0
    if t < 1.2:
        pos = p0 + (p1 - p0) * seg(t, 0, 1.2)
        yaw = math.atan2(*(p1 - p0)[[0, 2]]); clip, clip_t = "Walk", t
    elif t < 1.9:
        pos = p1
        yaw = lerp(math.atan2(*(p1 - p0)[[0, 2]]),
                   math.atan2(*(p2 - p1)[[0, 2]]), seg(t, 1.2, 1.9))
        clip, clip_t = "Walk", 1.2 + (t - 1.2) * 0.35
    elif t < 2.8:
        pos = p1; yaw = math.atan2(*(p2 - p1)[[0, 2]])
        clip, clip_t = "Observe", 0.0
        preset = "lift"
        preset_amt = seg(t, 1.9, 2.35) * (1 - seg(t, 2.4, 2.8))
        if t > 2.55:
            carry = dict(block_w=0.56, block_h=0.40, block_d=0.40)
    else:
        pos = p1 + (p2 - p1) * seg(t, 2.8, 4.0)
        yaw = math.atan2(*(p2 - p1)[[0, 2]]); clip, clip_t = "Walk", t
        carry = dict(block_w=0.56, block_h=0.40, block_d=0.40)
    worker, joints, src = human_items(
        "human1", clip, clip_t, T(*pos) @ RY(yaw), garment="tunic",
        warnings=warnings, preset=preset, preset_amount=preset_amt,
        carry=carry)
    items += worker
    fwd = np.array([math.sin(yaw), 0, math.cos(yaw)])
    ground_pos = p1 + np.array([math.sin(math.atan2(*(p2 - p1)[[0, 2]])), 0,
                                math.cos(math.atan2(*(p2 - p1)[[0, 2]]))]) * 0.52
    ground_pos[1] = 0.20
    if carry and joints.get("block_matrix") is not None and t >= 2.8:
        items += place(ice_block(0.56, 0.40, 0.40, seed=5),
                       joints["block_matrix"])
        block_pos = joints["block_matrix"][:3, 3]
    elif t < 2.2:
        block_pos = ground_pos
        items += place(ice_block(0.56, 0.40, 0.40, seed=5),
                       T(*block_pos) @ RY(yaw))
    else:
        carry_pos = pos + fwd * 0.36 + np.array([0, 1.16, 0])
        block_pos = ground_pos + (carry_pos - ground_pos) * seg(t, 2.2, 2.8)
        items += place(ice_block(0.56, 0.40, 0.40, seed=5),
                       T(*block_pos) @ RY(yaw))
    items.append(place([blob_shadow(0.6, 0.6, 0.38)], T(pos[0], 0, pos[2]))[0])
    cam = keyframe(t, [(0.0, (13.6, 2.9, 8.6), (8.0, 0.9, 6.6), 48, 6.5),
                       (1.9, (12.4, 2.4, 1.8), (7.0, 0.9, 2.2), 48, 5.8),
                       (4.0, (8.8, 2.4, 3.4), (4.4, 0.95, -0.6), 48, 5.6)])
    return _scene(2, t, items, cam, particles=dust(t, 60),
                  shadow_center=tuple(pos), metadata={
                      "character_source": src, "phase_clip": clip,
                      "preset": preset, "carry": bool(carry),
                      "worker_pos": [float(v) for v in pos],
                      "block_pos": [float(v) for v in np.asarray(block_pos)],
                      "warnings": warnings})


def build_test_03(t=1.8, warnings=None):
    warnings = warnings if warnings is not None else []
    items = ground(60, flat_r=14)
    items += yakhchal_dome(center=(0, 0, -17))
    bending = t < 2.0
    sources = []
    for kind, garment, x in [("human1", "robe", -0.95), ("human2", "tunic", 0.95)]:
        if bending:
            z = 0.0; clip, clip_t = "Observe", 0.0
            preset, amt = "bend", seg(t, 0.0, 0.8) * (1 - seg(t, 1.55, 2.0))
        else:
            z = lerp(0.0, 2.4, seg(t, 2.0, 4.0))
            clip, clip_t = "Walk", t - 2.0; preset, amt = None, 1.0
        fig, _, src = human_items(kind, clip, clip_t,
                                  T(x, 0, z) @ RY(0.12 if x < 0 else -0.12),
                                  garment=garment, warnings=warnings,
                                  preset=preset, preset_amount=amt)
        items += fig; sources.append(src)
        items.append(place([blob_shadow(0.55, 0.55, 0.38)], T(x, 0, z))[0])
    items += glb_static("amphora", T(-2.3, 0, 0.6) @ S(1.9), name="amphora")
    items += glb_static("matka", T(2.3, 0, 0.4) @ S(1.4), name="matka")
    cam = keyframe(t, [(0.0, (3.6, 1.8, 6.6), (0, 0.85, 0), 44, 7.0),
                       (2.0, (-3.4, 1.5, 6.0), (0, 0.8, 0.4), 44, 6.6),
                       (4.0, (2.6, 1.7, 8.2), (0, 0.85, 2.2), 44, 6.4)])
    return _scene(3, t, items, cam, env=desert_env(shadow_radius=10),
                  shadow_center=(0, 0.8, 0.8),
                  metadata={"character_sources": sources,
                            "phase": "bend" if bending else "walk",
                            "warnings": warnings})


def build_test_04(t=1.3, warnings=None):
    warnings = warnings if warnings is not None else []
    items = ground() + mountains()
    items += palms_v4([(11, -10, 7.6, 61), (-12, -8, 7.0, 67)], t=t)
    speed = 0.59  # camel_v4 measured pace ground speed
    x = lerp(-2.4, -2.4 + speed * 4.0, t / 4.0)
    yaw = math.pi / 2 + ASSET_YAW["camel"]
    if _camel4 is not None:
        camel, _cinfo = _camel4.camel_items(_camel4.load_camel(), t=t,
                                            matrix=T(x, 0, 0) @ RY(yaw),
                                            gait="pace", saddle=False)
    else:
        camel, pose = glb_posed("camel", "Walk", t, T(x, 0, 0) @ RY(yaw),
                                name="camel")
    items += camel
    lo, hi = asset_bounds(camel)
    handler, _, src = human_items("human1", "Walk", t,
                                  T(x + 2.4, 0, 1.35) @ RY(math.pi / 2),
                                  garment="robe", warnings=warnings)
    items += handler
    # saddle blanket over the single hump + matka pair hanging at its sides
    blanket = Material(color="#7a4636", roughness=0.95, bump_strength=0.5,
                       texture=_noise_tex("cap_blanket", (122, 70, 54), 0.1,
                                          seed=29),
                       tex_repeat=(2, 2), name="saddle_blanket")
    # (V13 r1: hanging matka load floated beside camel - removed)
    items.append(place([blob_shadow(1.7, 0.85, 0.36)], T(x, 0, 0))[0])
    cam = keyframe(t, [(0.0, (x - 1.6, 2.1, 8.8), (x + 0.4, 1.35, 0), 44, 9.0),
                       (2.2, (x + 0.8, 1.9, 7.6), (x + 0.4, 1.35, 0), 44, 7.8),
                       (4.0, (x + 5.2, 2.2, 6.2), (x + 0.4, 1.4, 0), 44, 8.0)])
    feet = dust(t, 36, center=(x, 0.25, 0), spread=(3.2, 0.5, 1.2), seed=7)
    return _scene(4, t, items, cam, particles=feet, shadow_center=(x, 1, 0),
                  metadata={"camel_bounds_m": [[float(v) for v in lo],
                                               [float(v) for v in hi]],
                            "handler_source": src, "assumed_speed_m_s": speed,
                            "warnings": warnings})


def build_test_05(t=1.6, warnings=None):
    warnings = warnings if warnings is not None else []
    items = _village()
    cam = keyframe(t, [(0.0, (17.5, 5.0, 16.5), (1.5, 3.6, -7), 46, 24),
                       (2.0, (11.5, 6.0, 12.5), (0.5, 4.0, -8), 46, 20),
                       (4.0, (-12.5, 7.5, 9.5), (-1, 4.2, -8.5), 46, 19)])
    return _scene(5, t, items, cam, particles=dust(t, 70),
                  env=desert_env(shadow_radius=22), shadow_center=(0, 2, -4),
                  metadata={"warnings": warnings,
                            "note": "dome hero + windcatcher houses at "
                                    "12-17m; record closest readable distance"})


def build_test_06(t=1.5, warnings=None):
    warnings = warnings if warnings is not None else []
    if _env4 is not None:
        items = _env4.desert_environment(palms=False)
        items += palms_v4([(9.5, 4, 7.4, 71), (-11, 1, 6.8, 73),
                           (13, -5, 7.8, 79), (-14, -6, 7.2, 83),
                           (7.5, -12, 8.2, 89), (-8, -13, 7.6, 97),
                           (16, 5, 7.0, 101), (-17, 6, 7.8, 103),
                           (12, 11, 6.6, 107)], t=t)
    else:
        items = ground() + mountains()
    items += yakhchal_dome(center=(0, 0, -21))
    if _arch4 is not None:
        items += _arch4.persian_house(center=(17, 0, -15), yaw=-0.6, seed=61)
    items += basin(center=(0, 0, -9), sheet_frac=0.4, t=t)
    # foreground stones + dry tufts for parallax (not empty sand)
    rock_m = Material(color="#9a8266", roughness=1.0, bump_strength=0.7,
                      texture=_noise_tex("cap_rock", (154, 130, 102), 0.12,
                                         seed=31), name="rock")
    rng2 = np.random.default_rng(12)
    for i in range(26):
        x, z = rng2.uniform(-14, 14), rng2.uniform(-6, 13)
        if abs(x) < 3 and z > 6:
            continue
        sc = rng2.uniform(0.12, 0.42)
        items.append(Item(grid_box(sc, sc * 0.62, sc * 0.85, 3, 2, 3,
                                   jitter=0.03, chamfer=sc * 0.3, seed=i),
                          rock_m, T(x, sc * 0.2, z) @ RY(rng2.uniform(0, 3)),
                          name="stone"))
    cam = keyframe(t, [(0.0, (1.5, 2.4, 19.5), (0, 2.8, -13), 48, 32),
                       (2.0, (-7.5, 4.2, 13.5), (0.5, 3.0, -14), 48, 29),
                       (4.0, (-12.5, 6.5, 5.0), (2, 3.2, -16), 48, 30)])
    return _scene(6, t, items, cam, particles=dust(t, 110, spread=(30, 4, 30)),
                  env=desert_env(shadow_radius=24, fog=0.006),
                  shadow_center=(0, 1, -4), far=340,
                  metadata={"warnings": warnings})


def build_test_07(t=1.2, warnings=None):
    warnings = warnings if warnings is not None else []
    items = ground(50, flat_r=12) + basin(sheet_frac=lerp(0.15, 0.75, t / 3.0), t=t)
    items += yakhchal_dome(center=(-6, 0, -16))
    items += place(ice_block(0.72, 0.48, 0.48, seed=3), T(2.2, 0.88, 1.62)
                   @ RY(0.35))
    items += place(ice_block(0.6, 0.4, 0.42, seed=8), T(-2.6, 0.84, 1.66)
                   @ RY(-0.2))
    _, _, frost = ice_materials()
    drop_m = Material(color="#dceef4", roughness=0.06, alpha=0.6,
                      alpha_mode=ALPHA_BLEND, fresnel_strength=1.4,
                      spec_boost=2.4, reflect_strength=1.6,
                      clearcoat=0.8, name="droplet")
    rng = np.random.default_rng(17)
    for i in range(16):  # droplets ON the hero block top (y=1.12)
        p = (2.2 + rng.normal(0, 0.22), 1.125,
             1.62 + rng.normal(0, 0.14))
        items.append(Item(sphere(rng.uniform(0.010, 0.022), 10, 8),
                          drop_m, T(*p), cast_shadow=False, name="droplet"))
    grow = seg(t, 0.4, 2.8)
    for i in range(18):
        x = lerp(-4.6, 1.2, i / 17) + rng.normal(0, 0.15)
        z = 3.1 + rng.normal(0, 0.9)
        h = (0.05 + 0.13 * abs(math.sin(i * 2.3))) * grow
        items.append(Item(cone(0.03, max(h, 0.01), 6), frost, T(x, 0.46, z)
                          @ RZ(rng.normal(0, 0.22)), cast_shadow=False,
                          name="crystal_spike"))
    items += glb_static("matka", T(3.9, 0, 0.4) @ S(1.5), name="matka")
    cam = keyframe(t, [(0.0, (5.4, 2.3, -2.4), (0.4, 0.6, 2.6), 42, 6.5),
                       (1.5, (4.7, 1.9, -1.2), (1.7, 0.8, 1.9), 42, 4.2),
                       (3.0, (3.9, 1.55, -0.1), (2.2, 0.9, 1.62), 42, 2.6)])
    return _scene(7, t, items, cam, env=desert_env(shadow_radius=9),
                  post_=post(ao=True, dof=True, aperture=8),
                  shadow_center=(0.5, 0.5, 2.2), near=0.05, far=90,
                  metadata={"sheet_frac": lerp(0.15, 0.75, t / 3.0),
                            "warnings": warnings})


def build_test_08(t=1.5, warnings=None):
    warnings = warnings if warnings is not None else []
    items = ground(60, flat_r=14)
    items += yakhchal_dome(center=(-4.5, 0, -12))
    items += basin(center=(6.5, 0, -3.5), sheet_frac=0.35)
    worker, joints, src = human_items(
        "human1", "Walk", t, T(0, 0, 0) @ RY(0.55), garment="tunic",
        warnings=warnings,
        carry=dict(block_w=0.54, block_h=0.40, block_d=0.40))
    items += worker
    if joints.get("block_matrix") is not None:
        items += place(ice_block(0.54, 0.40, 0.40, seed=5),
                       joints["block_matrix"])
    items += palms_v4([(-4.6, -3.6, 7.2, 109), (4.6, -5.5, 7.6, 113)], t=t)
    items += glb_static("amphora", T(-1.35, 0, 0.75) @ S(1.9), name="amphora")
    items += glb_static("matka", T(1.45, 0, 0.9) @ S(1.35), name="matka")
    items.append(place([blob_shadow(0.6, 0.6, 0.38)], T(0, 0, 0))[0])
    items.append(place([blob_shadow(0.5, 0.5, 0.38)], T(-1.35, 0, 0.75))[0])
    # LOCKED A/B frame: feet, contact shadows, cast shadow on open sand,
    # skin+brick+ice in one exposure (round1 frame hid all of these)
    cam = ((3.1, 2.0, 5.6), (-0.2, 1.0, -0.6), 46, 6.4)
    variants = [
        {"name": "ao_off_shadow1536", "post": {"enable_depth_ao": False},
         "shadow_size": 1536},
        {"name": "ao_on_shadow1536", "post": {"enable_depth_ao": True},
         "shadow_size": 1536},
        {"name": "ao_on_shadow1024", "post": {"enable_depth_ao": True},
         "shadow_size": 1024},
        {"name": "ao_on_shadow2048", "post": {"enable_depth_ao": True},
         "shadow_size": 2048},
        {"name": "ao_on_no_blob", "post": {"enable_depth_ao": True},
         "shadow_size": 1536, "hide_blobs": True},
        {"name": "ao_on_low_sun", "post": {"enable_depth_ao": True},
         "shadow_size": 1536, "sun": (0.78, 0.30, 0.42)},
    ]
    return _scene(8, t, items, cam, variants=variants,
                  env=desert_env(shadow_radius=11), shadow_center=(0, 0.8, 0),
                  metadata={"character_source": src, "locked_camera": True,
                            "warnings": warnings})

def apply_variant(scene, variant):
    """Return a copy of scene with a Test-08 variant applied."""
    sc = replace(scene, items=list(scene.items),
                 post=replace(scene.post), env=replace(scene.env),
                 metadata=dict(scene.metadata))
    for k, v in (variant.get("post") or {}).items():
        setattr(sc.post, k, v)
    if variant.get("shadow_size"):
        sc.shadow_size = int(variant["shadow_size"])
    if variant.get("hide_blobs"):
        sc.items = [it for it in sc.items if it.name != "blob_shadow"]
    if variant.get("sun"):
        sc.env = desert_env(shadow_radius=sc.env.shadow_radius,
                            fog=sc.env.fog_density, sun=variant["sun"])
    sc.metadata["variant"] = variant["name"]
    return sc



def build_test_09(t=2.2, warnings=None):
    warnings = warnings if warnings is not None else []
    items = _village()
    # worker east of basin -> north toward dome (never through water)
    pos = np.array([lerp(8.6, 4.4, seg(t, 0, 4.0)), 0,
                    lerp(6.8, -1.6, seg(t, 0, 4.0))])
    yaw = math.atan2(4.4 - 8.6, -1.6 - 6.8)
    worker, joints, src = human_items(
        "human1", "Walk", t, T(*pos) @ RY(yaw), garment="robe",
        warnings=warnings,
        carry=dict(block_w=0.52, block_h=0.38, block_d=0.38))
    items += worker
    if joints.get("block_matrix") is not None:
        items += place(ice_block(0.52, 0.38, 0.38, seed=6),
                       joints["block_matrix"])
    cam = keyframe(t, [(0.0, (17, 11.5, 21), (1, 2.5, -4), 48, 31),
                       (1.2, (12.5, 4.6, 11.5), (6.6, 1.0, 4.6), 46, 9.5),
                       (2.2, (9.6, 2.3, 5.4), (5.4, 1.0, 2.2), 44, 5.6),
                       (3.2, (2.5, 3.8, 6.5), (3.6, 1.3, -1.2), 46, 9),
                       (4.0, (-10.5, 8.0, 11.5), (0, 3.8, -7), 48, 21)])
    return _scene(9, t, items, cam, particles=dust(t, 80),
                  post_=post(ao=True, dof=True, aperture=10),
                  env=desert_env(shadow_radius=20), shadow_center=(2, 1.5, 0),
                  metadata={"character_source": src,
                            "obstruction_check_times": TEST_SPECS[9]
                            ["preview_times_s"], "warnings": warnings})


def build_test_10(t=2.8, warnings=None):
    warnings = warnings if warnings is not None else []
    cut_x = lerp(7.0, -0.5, seg(t, 0.8, 3.0))
    clip = (-1.0, 0.0, 0.0, cut_x)
    gnd = ground()
    for it in gnd:
        it.clip = clip
    items = gnd + mountains()
    # section slabs: restore ground east of the cut except over the pit
    slab_m = mat_sand()
    for (x0, x1, z0, z1) in [(cut_x, 20, -5.2, 20), (cut_x, 20, -20, -12.8),
                             (max(cut_x, 3.8), 20, -12.8, -5.2)]:
        if x1 - x0 > 0.05:
            items.append(Item(box(x1 - x0, 0.12, z1 - z0), slab_m,
                              T((x0 + x1) / 2, -0.07, (z0 + z1) / 2),
                              cast_shadow=False, name="section_slab"))
    items += yakhchal_dome(center=(0, 0, -9), clip=clip, interior=True)
    items += basin(sheet_frac=0.45)
    if _arch4 is not None:
        items += _arch4.persian_house(center=(11.5, 0, -13), yaw=-0.8, seed=67)
    items += palms_v4([(-9.5, -3, 7.2, 127), (13.5, 1.5, 6.8, 131)], t=t)
    pos = np.array([lerp(7.6, 6.2, seg(t, 0, 4.0)), 0,
                    lerp(4.6, 1.2, seg(t, 0, 4.0))])
    yaw = math.atan2(6.2 - 7.6, 1.2 - 4.6)
    worker, joints, src = human_items(
        "human1", "Walk", t, T(*pos) @ RY(yaw), garment="robe",
        warnings=warnings,
        carry=dict(block_w=0.54, block_h=0.40, block_d=0.40))
    items += worker
    block_c = pos + np.array([math.sin(yaw), 0, math.cos(yaw)]) * 0.36 \
        + np.array([0, 1.16, 0])
    if joints.get("block_matrix") is not None:
        items += place(ice_block(0.54, 0.40, 0.40, seed=4, outline=True),
                       joints["block_matrix"])
        block_c = joints["block_matrix"][:3, 3]
    pulse = 0.5 + 0.5 * math.sin(t * 4.0)
    arrows = [Arrow((10.5, 7.2, -12.5), (7.0, 5.2, -10), 0.0, 2.2),
              Arrow((7.0, 5.2, -10), (3.5, 3.4, -8.8), 0.0, 2.2),
              Arrow(tuple(np.asarray(block_c) + [1.15, 0.3, 0.65]),
                    tuple(block_c), 2.2, 4.0)]
    for a in arrows:
        if a.t0 <= t <= a.t1:
            items += arrow_3d(a.p_from, a.p_to, scale=0.55, pulse=pulse)
    labels = [Label("Windcatcher cools air", (10.5, 7.0, -12.5), 0.0, 2.2, "left"),
              Label("Yakhchal dome", (0, 8.8, -9), 0.0, 4.0, "right"),
              Label("Ice store below ground", (0.4, -0.3, -8.4), 2.2, 4.0, "right"),
              Label("Carried ice", tuple(block_c), 2.2, 4.0, "left")]
    cam = keyframe(t, [(0.0, (15.5, 6.5, 14.5), (2.5, 3.0, -6), 47, 22),
                       (2.0, (12.5, 5.2, 11.0), (1.5, 2.6, -6.5), 46, 18),
                       (4.0, (10.5, 4.4, 8.0), (1.2, 2.0, -6.5), 46, 15)])
    return _scene(10, t, items, cam, particles=dust(t, 60), labels=labels,
                  arrows=arrows, env=desert_env(shadow_radius=20),
                  shadow_center=(1, 2, -4),
                  metadata={"character_source": src, "cut_x": cut_x,
                            "outline": OUTLINE_HEX, "warnings": warnings})

BUILDERS.update({1: build_test_01, 2: build_test_02, 3: build_test_03,
                 4: build_test_04, 5: build_test_05, 6: build_test_06,
                 7: build_test_07, 8: build_test_08, 9: build_test_09,
                 10: build_test_10})


def build_scene(test_id, t=None, warnings=None):
    spec = TEST_SPECS[test_id]
    if t is None:
        t = spec["preview_times_s"][len(spec["preview_times_s"]) // 2]
    return BUILDERS[test_id](float(t), warnings=warnings)


# --------------------------------------------------------------------- overlay (labels/arrows)
def _project(point, scene, width, height):
    view = mat_look_at(np.asarray(scene.cam_pos, float),
                       np.asarray(scene.cam_target, float))
    proj = mat_perspective(scene.fov, width / height, scene.near, scene.far)
    p = proj @ view @ np.array([*point, 1.0])
    if p[3] <= 1e-6:
        return None
    ndc = p[:3] / p[3]
    if not (-1.15 <= ndc[0] <= 1.15 and -1.15 <= ndc[1] <= 1.15):
        return None
    return ((ndc[0] * 0.5 + 0.5) * width, (0.5 - ndc[1] * 0.5) * height)


def draw_overlay(img, scene):
    """Label boxes + leader lines + 2D arrows for visible placeholders.
    Max 3 labels enforced by spec windows; extras are dropped, not stacked."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.fromarray(np.asarray(img, np.uint8)).convert("RGB")
    d = ImageDraw.Draw(im, "RGBA")
    W, H = im.size
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            max(28, W // 30))
    except Exception:
        font = ImageFont.load_default()
    yellow = (255, 212, 0)
    for a in scene.arrows:
        if not (a.t0 <= scene.t <= a.t1):
            continue
        p0, p1 = _project(a.p_from, scene, W, H), _project(a.p_to, scene, W, H)
        if p0 and p1:
            d.line([p0, p1], fill=yellow + (230,), width=max(5, W // 180))
            ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
            for da in (2.65, -2.65):
                q = (p1[0] + 34 * math.cos(ang + da),
                     p1[1] + 34 * math.sin(ang + da))
                d.line([p1, q], fill=yellow + (230,), width=max(5, W // 180))
    shown = 0
    for lab in []:  # VISUAL-ONLY OVERRIDE 2026-12-16: no on-screen text ever
        if shown >= 3 or not (lab.t0 <= scene.t <= lab.t1):
            continue
        p = _project(lab.anchor, scene, W, H)
        if not p:
            continue
        shown += 1
        tw = d.textlength(lab.text, font=font)
        pad, bh = 18, max(52, W // 18)
        x0 = p[0] + 70 if lab.side == "right" else p[0] - 70 - tw - 2 * pad
        x0 = min(max(x0, 12), W - tw - 2 * pad - 12)
        y0 = min(max(p[1] - bh - 46, 12), H - bh - 12)
        d.line([p, (x0 + (0 if lab.side == "right" else tw + 2 * pad),
                    y0 + bh)], fill=yellow + (255,), width=max(4, W // 240))
        d.ellipse([p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9], fill=yellow)
        d.rounded_rectangle([x0, y0, x0 + tw + 2 * pad, y0 + bh], 16,
                            fill=(12, 14, 18, 215), outline=yellow, width=3)
        d.text((x0 + pad, y0 + bh / 2), lab.text, font=font,
               fill=(255, 255, 255), anchor="lm")
    return np.asarray(im)


def contact_sheet(paths, out_path, cols=3, thumb_w=360, captions=None):
    from PIL import Image, ImageDraw, ImageFont
    if not paths:
        return None
    thumbs = []
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGB")
        im.thumbnail((thumb_w, thumb_w * 2))
        cap = (captions or [os.path.basename(p)] * len(paths))[i]
        canvas = Image.new("RGB", (thumb_w, im.height + 30), (18, 18, 20))
        canvas.paste(im, ((thumb_w - im.width) // 2, 0))
        d = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
        except Exception:
            font = ImageFont.load_default()
        d.text((8, im.height + 5), str(cap)[:46], font=font, fill=(240, 240, 240))
        thumbs.append(canvas)
    rows = math.ceil(len(thumbs) / cols)
    cell_h = max(t.height for t in thumbs)
    sheet = Image.new("RGB", (cols * thumb_w, rows * cell_h), (18, 18, 20))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * thumb_w, (i // cols) * cell_h))
    sheet.save(out_path)
    return out_path


# --------------------------------------------------------------------- runner
def _jsonable(obj):
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    return obj


def dry_run(test_ids):
    """Build scenes at every preview time; counts only. NO GL context."""
    report = {"mode": "dry-run", "gl_context_created": False,
              "assets_v2_enabled": USE_ASSETS_V2, "tests": {}}
    for tid in test_ids:
        spec = TEST_SPECS[tid]
        rows = []
        for t in spec["preview_times_s"]:
            warnings = []
            t0 = time.perf_counter()
            scene = build_scene(tid, t, warnings=warnings)
            rows.append({"t": t, "build_s": round(time.perf_counter() - t0, 3),
                         **scene_counts(scene),
                         "cam_pos": [round(float(v), 2) for v in scene.cam_pos],
                         "cam_target": [round(float(v), 2)
                                        for v in scene.cam_target],
                         "fov": scene.fov, "shadow_size": scene.shadow_size,
                         "variants": [v["name"] for v in scene.variants],
                         "labels_visible": sum(
                             1 for l in scene.labels if l.t0 <= t <= l.t1),
                         "metadata": _jsonable(scene.metadata)})
        report["tests"][f"{tid:02d}"] = {
            "title": spec["title"], "duration_s": spec["duration_s"],
            "frames": spec["frames"], "previews": rows}
        print(f"test {tid:02d} {spec['title']}: " + "; ".join(
            f"t={r['t']} items={r['items']} inst={r['instances']} "
            f"tris={r['triangles']:,}" for r in rows))
    return report


class RenderSession:
    """One Renderer, reused; shadow size changes recreate it (Test 08)."""

    def __init__(self, width, height, supersample, profile_sync=False):
        self.width, self.height = width, height
        self.supersample = supersample
        self.profile_sync = profile_sync
        self._renderer = None
        self._shadow = None

    def renderer(self, shadow_size):
        if self._renderer is None or self._shadow != shadow_size:
            if self._renderer is not None:
                self._renderer.release()
            from renderer_v3 import Renderer
            self._renderer = Renderer(self.width, self.height,
                                      supersample=self.supersample,
                                      shadow_size=shadow_size)
            self._renderer.profile_sync = self.profile_sync
            self._shadow = shadow_size
        return self._renderer

    def render_scene(self, scene, overlay=True):
        r = self.renderer(scene.shadow_size)
        r.post = scene.post
        t0 = time.perf_counter()
        img = r.render(scene.items, scene.particles, scene.cam_pos,
                       scene.cam_target, scene.fov, scene.env, scene.t,
                       shadow_center=scene.shadow_center,
                       near=scene.near, far=scene.far)
        wall = time.perf_counter() - t0
        if overlay and (scene.labels or scene.arrows):
            img = draw_overlay(img, scene)
        stats = {"wall_s": wall, "renderer_timings": dict(r.timings),
                 "renderer_stats": _jsonable(dict(r.stats)),
                 **scene_counts(scene)}
        return img, stats

    def close(self):
        if self._renderer is not None:
            self._renderer.release()
            self._renderer = None


def _save_img(img, path):
    from PIL import Image
    Image.fromarray(np.asarray(img, np.uint8)).save(path)


def run_preview(test_ids, out_dir, session, overlay=True):
    os.makedirs(out_dir, exist_ok=True)
    report = {"mode": "preview", "tests": {}}
    for tid in test_ids:
        spec = TEST_SPECS[tid]
        tdir = os.path.join(out_dir, f"test_{tid:02d}")
        os.makedirs(tdir, exist_ok=True)
        paths, captions, rows = [], [], []
        jobs = []
        for t in spec["preview_times_s"]:
            scene = build_scene(tid, t)
            if scene.variants:
                jobs += [(t, apply_variant(scene, v)) for v in scene.variants]
            else:
                jobs.append((t, scene))
        for t, scene in jobs:
            tag = scene.metadata.get("variant", f"t{t:.2f}")
            path = os.path.join(tdir, f"preview_{tag}.png")
            img, stats = session.render_scene(scene, overlay=overlay)
            _save_img(img, path)
            paths.append(path); captions.append(f"{tid:02d} {tag}")
            rows.append({"t": t, "variant": scene.metadata.get("variant"),
                         "path": path, **stats})
            print(f"test {tid:02d} {tag}: {stats['wall_s']:.2f}s -> {path}")
        sheet = contact_sheet(paths, os.path.join(tdir, "contact_sheet.png"),
                              captions=captions)
        report["tests"][f"{tid:02d}"] = {"title": spec["title"],
                                         "contact_sheet": sheet, "stills": rows}
    with open(os.path.join(out_dir, "preview_stats.json"), "w") as f:
        json.dump(_jsonable(report), f, indent=1)
    return report


def run_clip(test_ids, out_dir, session, segment_frames=60, force=False,
             overlay=True, fps=FPS):
    """Resumable segment rendering: frame JPGs per segment + manifest JSON;
    existing frames are skipped, so an interrupted run resumes where it left
    off. Encodes MP4 with ffmpeg when available (frames kept either way)."""
    os.makedirs(out_dir, exist_ok=True)
    report = {"mode": "clip", "tests": {}}
    for tid in test_ids:
        spec = TEST_SPECS[tid]
        total = int(round(spec["duration_s"] * fps))
        tdir = os.path.join(out_dir, f"test_{tid:02d}")
        frames_dir = os.path.join(tdir, "frames")
        os.makedirs(frames_dir, exist_ok=True)
        frame_stats, rendered, skipped = [], 0, 0
        for seg_start in range(0, total, segment_frames):
            seg_end = min(seg_start + segment_frames, total)
            seg_rows = []
            for fi in range(seg_start, seg_end):
                path = os.path.join(frames_dir, f"frame_{fi:06d}.jpg")
                if not force and os.path.exists(path) and os.path.getsize(path) > 0:
                    skipped += 1
                    seg_rows.append({"frame": fi, "skipped": True})
                    continue
                t = fi / fps
                t0 = time.perf_counter()
                scene = build_scene(tid, t)
                if scene.variants:  # Test 08: variants in equal time slices
                    vi = min(int(t / spec["duration_s"] * len(scene.variants)),
                             len(scene.variants) - 1)
                    scene = apply_variant(scene, scene.variants[vi])
                build_s = time.perf_counter() - t0
                img, stats = session.render_scene(scene, overlay=overlay)
                from PIL import Image
                Image.fromarray(np.asarray(img, np.uint8)).save(
                    path, quality=92)
                rendered += 1
                row = {"frame": fi, "t": t, "build_s": build_s, **stats}
                seg_rows.append(row); frame_stats.append(row)
            manifest = os.path.join(
                tdir, f"segment_{seg_start:06d}_{seg_end - 1:06d}.json")
            with open(manifest, "w") as f:
                json.dump(_jsonable({"test": tid, "segment": [seg_start, seg_end],
                                     "fps": fps, "frames": seg_rows}), f, indent=1)
            print(f"test {tid:02d} segment {seg_start}-{seg_end - 1} done "
                  f"(rendered so far {rendered}, skipped {skipped})")
        mp4 = os.path.join(tdir, f"capability_test_{tid:02d}.mp4")
        encode = {"mp4": None, "note": "ffmpeg not found; frames kept"}
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-framerate", str(fps), "-i",
                 os.path.join(frames_dir, "frame_%06d.jpg"),
                 "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
                 "-r", str(fps), mp4],
                check=True, capture_output=True, text=True)
            encode = {"mp4": mp4, "bytes": os.path.getsize(mp4)}
        except FileNotFoundError:
            pass
        except subprocess.CalledProcessError as e:
            encode = {"mp4": None, "note": f"ffmpeg failed: {e.stderr[-500:]}"}
        walls = [r["wall_s"] for r in frame_stats]
        summary = {"title": spec["title"], "frames_total": total,
                   "rendered": rendered, "skipped_existing": skipped,
                   "mean_render_s": statistics.mean(walls) if walls else None,
                   "median_render_s": statistics.median(walls) if walls else None,
                   **encode}
        with open(os.path.join(tdir, "clip_stats.json"), "w") as f:
            json.dump(_jsonable({**summary, "frames": frame_stats}), f, indent=1)
        report["tests"][f"{tid:02d}"] = summary
        print(f"test {tid:02d} clip: {summary}")
    return report


def run_bench(test_ids, out_dir, session, bench_frames=12):
    """profile_sync timings at preview times (cycled). Extrapolation is an
    ESTIMATE until a representative full scene is measured."""
    os.makedirs(out_dir, exist_ok=True)
    session.profile_sync = True
    if session._renderer is not None:
        session._renderer.profile_sync = True
    report = {"mode": "bench", "profile_sync": True, "tests": {}}
    for tid in test_ids:
        spec = TEST_SPECS[tid]
        rows = []
        for i in range(bench_frames):
            t = spec["preview_times_s"][i % len(spec["preview_times_s"])]
            scene = build_scene(tid, t)
            if scene.variants:
                scene = apply_variant(scene, scene.variants[i % len(scene.variants)])
            _, stats = session.render_scene(scene, overlay=False)
            rows.append({"t": t, "variant": scene.metadata.get("variant"),
                         **stats})
        walls = sorted(r["wall_s"] for r in rows)
        mean = statistics.mean(walls)
        summary = {"title": spec["title"], "bench_frames": bench_frames,
                   "mean_s": mean, "median_s": statistics.median(walls),
                   "p95_s": walls[min(int(0.95 * len(walls)), len(walls) - 1)],
                   "est_60s_3600f_min": mean * 3600 / 60,
                   "note": "ESTIMATE from bench frames, not a production promise",
                   "frames": rows}
        report["tests"][f"{tid:02d}"] = summary
        print(f"test {tid:02d} bench: mean {mean:.3f}s median "
              f"{summary['median_s']:.3f}s p95 {summary['p95_s']:.3f}s "
              f"(est 3600f {summary['est_60s_3600f_min']:.1f} min)")
    with open(os.path.join(out_dir, "bench_stats.json"), "w") as f:
        json.dump(_jsonable(report), f, indent=1)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--test", default="all",
                    help="1-10, comma list, or 'all'")
    ap.add_argument("--mode", default="dry-run",
                    choices=["list", "dry-run", "preview", "clip", "bench"])
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--width", type=int, default=WIDTH)
    ap.add_argument("--height", type=int, default=HEIGHT)
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--supersample", type=float, default=1.0)
    ap.add_argument("--segment-frames", type=int, default=60)
    ap.add_argument("--bench-frames", type=int, default=12)
    ap.add_argument("--force", action="store_true",
                    help="re-render existing clip frames")
    ap.add_argument("--no-overlay", action="store_true")
    ap.add_argument("--assets-v2", action="store_true",
                    help="use baseline assets_v2 textures/geometry (heavy)")
    ap.add_argument("--profile-sync", action="store_true")
    ap.add_argument("--json", default=None, help="write report JSON here")
    ap.add_argument("--ignore-render-lock", action="store_true")
    args = ap.parse_args(argv)

    global USE_ASSETS_V2
    if args.assets_v2:
        USE_ASSETS_V2 = True

    if args.test == "all":
        test_ids = list(range(1, 11))
    else:
        test_ids = [int(x) for x in str(args.test).split(",") if x.strip()]
    for tid in test_ids:
        if tid not in TEST_SPECS:
            ap.error(f"test must be 1-10, got {tid}")

    if args.mode == "list":
        for tid in test_ids:
            s = TEST_SPECS[tid]
            print(f"{tid:02d} {s['title']}  {s['duration_s']}s "
                  f"{s['resolution'][0]}x{s['resolution'][1]}@{s['fps']} "
                  f"previews={s['preview_times_s']}")
        return 0

    if args.mode == "dry-run":
        report = dry_run(test_ids)
    else:
        if os.path.exists(RENDER_LOCK) and not args.ignore_render_lock:
            print(f"REFUSING to render: {RENDER_LOCK} exists (production "
                  "render slot busy). Remove it when free, or pass "
                  "--ignore-render-lock if you are certain.", file=sys.stderr)
            return 2
        session = RenderSession(args.width, args.height, args.supersample,
                                profile_sync=args.profile_sync)
        try:
            if args.mode == "preview":
                report = run_preview(test_ids, args.out, session,
                                     overlay=not args.no_overlay)
            elif args.mode == "clip":
                report = run_clip(test_ids, args.out, session,
                                  segment_frames=args.segment_frames,
                                  force=args.force,
                                  overlay=not args.no_overlay, fps=args.fps)
            else:
                report = run_bench(test_ids, args.out, session,
                                   bench_frames=args.bench_frames)
        finally:
            session.close()

    if args.json:
        with open(args.json, "w") as f:
            json.dump(_jsonable(report), f, indent=1)
        print(f"report -> {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
