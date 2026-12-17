"""Ice & water V4 (V13 hero correction) — layered ice sheet/block + water.

Replaces the V12 plank ice sheet (capability_tests.basin sheet_frac grid_box
slabs) and upgrades ice_block()/ice_materials()/water_material().

Import (coordinator):
    import sys
    sys.path += ["<studio>/renderer", "<studio>/materials"]
    from ice_water_v4 import (ice_materials_v4, water_material_v4,
        ice_sheet_rect, ice_block_v4, water_surface, basin_ice_water,
        water_uv_offset, icicle_cluster)

Conventions match capability_tests (T/RX/RY/RZ/S duplicated, no circular
import; Item.name prefixed "ice4_"/"water4_"). Deterministic seeds,
numpy/PIL procedural textures, cached. No GL, no rendering here.

REFRACTION DISCLOSURE (honest limits): renderer_v3 has no transmission /
refraction pass and no scene-colour grab. Ice and water here are therefore
approximations built from what the shader does have:
  * alpha blending (shell alpha ~0.9, core ~0.16) over a brighter inner core,
  * Fresnel-weighted environment-gradient reflection (reflect_strength,
    fresnel_strength, clearcoat),
  * wrap-diffuse + back-scatter translucency for sun-through-ice glow,
  * internal crack planes / bubble clusters placed INSIDE the shell so
    parallax sells thickness,
  * water: shader ripple normal perturbation (Material.ripple, world-space,
    time-driven by the renderer) + a tiling wave normal map scrolled via
    Item.uv_offset (see water_uv_offset) + depth-tint baked albedo.
Objects behind ice/water will NOT bend or blur. Do not claim refraction.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_STUDIO = os.path.dirname(_HERE)
for _p in (os.path.join(_STUDIO, "renderer"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from renderer_v3 import (ALPHA_BLEND, ALPHA_MASK, Item, Material,  # noqa: E402
                         MeshV3, TextureRef)

__all__ = [
    "T", "RX", "RY", "RZ", "S", "ice_materials_v4", "water_material_v4",
    "ice_sheet_rect", "ice_block_v4", "water_surface", "basin_ice_water",
    "water_uv_offset", "icicle_cluster", "item_stats",
]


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


def _clamp01(x):
    return np.clip(x, 0.0, 1.0)


def _smoothstep(a, b, x):
    denom = (b - a) if abs(b - a) > 1e-12 else 1e-12
    f = _clamp01((x - a) / denom)
    return f * f * (3 - 2 * f)


def _lerp(a, b, f):
    return a + (b - a) * f


def _f1(arr):
    return float(np.asarray(arr, dtype=float).ravel()[0])


# --------------------------------------------------------------------- noise
def _hash2(ix, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263
         + int(seed) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float64) / float(0x1000000)


def _value_noise(x, z, seed, period=None):
    ix = np.floor(x).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx, fz = x - ix, z - iz
    ux = fx * fx * (3 - 2 * fx)
    uz = fz * fz * (3 - 2 * fz)
    if period is not None:
        ix0, ix1 = ix % period, (ix + 1) % period
        iz0, iz1 = iz % period, (iz + 1) % period
    else:
        ix0, ix1, iz0, iz1 = ix, ix + 1, iz, iz + 1
    a = _hash2(ix0, iz0, seed); b = _hash2(ix1, iz0, seed)
    c = _hash2(ix0, iz1, seed); d = _hash2(ix1, iz1, seed)
    return _lerp(_lerp(a, b, ux), _lerp(c, d, ux), uz)


def _fbm2(x, z, seed=0, octaves=5, period=None):
    x = np.asarray(x, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    total, amp, norm, freq = 0.0, 1.0, 0.0, 1.0
    for k in range(int(octaves)):
        p = None if period is None else int(period) * (2 ** k)
        total = total + amp * _value_noise(x * freq, z * freq,
                                           seed + k * 101, period=p)
        norm += amp
        amp *= 0.5
        freq *= 2.0 if period is not None else 2.03
    return total / norm


# ------------------------------------------------------------------ textures
_TEX_CACHE = {}


def _tex(name, array, wrap="repeat"):
    key = (name, wrap)
    if key not in _TEX_CACHE:
        _TEX_CACHE[key] = TextureRef(
            name=name, array=np.ascontiguousarray(array, dtype=np.uint8),
            wrap_s=wrap, wrap_t=wrap)
    return _TEX_CACHE[key]


def _normal_from_height(height, strength=1.0, tileable=True):
    """OpenGL-convention tangent normal map (see environment_v4 note)."""
    h = np.asarray(height, dtype=np.float64)
    if tileable:
        dx = np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
        dy = np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
    else:
        dx = np.gradient(h, axis=1) * 2.0
        dy = np.gradient(h, axis=0) * 2.0
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / ln, ny / ln, nz / ln], axis=2) * 0.5 + 0.5
    out = np.zeros(h.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb * 255, 0, 255).astype(np.uint8)
    out[..., 3] = 255
    return out


def _grid_uv(size, period):
    c = (np.arange(size) + 0.5) / size * period
    return np.meshgrid(c, c)


def _crack_lines(size, seed, count=26, bright=True):
    """Random-walk crack polylines rasterised to a float mask [0,1].
    Tileable by drawing each segment wrapped in both axes."""
    from PIL import Image, ImageDraw
    img = Image.new("L", (size, size), 0)
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for _ in range(count):
        x, y = rng.uniform(0, size, 2)
        ang = rng.uniform(0, 2 * math.pi)
        steps = int(rng.integers(14, 42))
        w = 2 if rng.random() < 0.3 else 1
        for _s in range(steps):
            ang += rng.normal(0, 0.38)
            nx = x + math.cos(ang) * rng.uniform(4, 11)
            ny = y + math.sin(ang) * rng.uniform(4, 11)
            for ox in (-size, 0, size):
                for oy in (-size, 0, size):
                    dr.line([(x + ox, y + oy), (nx + ox, ny + oy)],
                            fill=255, width=w)
            x, y = nx % size, ny % size
            if rng.random() < 0.10:            # branch
                ang += rng.choice([-1, 1]) * rng.uniform(0.5, 1.1)
    return np.asarray(img, np.float64) / 255.0


def _ice_textures(seed=11, size=512):
    """Ice albedo (blue-white mottling, bubble speckle, bright cracks,
    frost patches) + crystal-facet normal. Tileable. Returns refs."""
    name = f"ice4_ice_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 6
    gx, gz = _grid_uv(size, period)
    mottle = _fbm2(gx, gz, seed=seed, octaves=5, period=period)
    deep = _fbm2(gx * 2, gz * 2, seed=seed + 3, octaves=4, period=period * 2)
    frost = _smoothstep(0.58, 0.78,
                        _fbm2(gx * 1, gz * 1, seed=seed + 6, octaves=4,
                              period=period))
    cracks = _crack_lines(size, seed + 9, count=22)
    rng = np.random.default_rng(seed)
    # Bubble speckle: clustered tiny bright dots (frozen air).
    bub = np.zeros((size, size))
    for _ in range(900):
        cx, cy = rng.integers(0, size, 2)
        r = rng.integers(1, 3)
        bub[max(cy - r, 0):cy + r + 1, max(cx - r, 0):cx + r + 1] += \
            rng.uniform(0.4, 1.0)
    bub = _clamp01(bub)
    pale = np.array([214.0, 233.0, 242.0])
    blue = np.array([150.0, 196.0, 220.0])
    white = np.array([246.0, 250.0, 251.0])
    img = np.zeros((size, size, 4), np.float64)
    img[..., :3] = _lerp(blue[None, None, :], pale[None, None, :],
                         (0.35 + 0.65 * mottle)[..., None])
    img[..., :3] *= (0.90 + 0.18 * deep)[..., None]
    img[..., :3] = _lerp(img[..., :3], white[None, None, :],
                         (frost * 0.75)[..., None])
    img[..., :3] = _lerp(img[..., :3], white[None, None, :],
                         (cracks * 0.85)[..., None])
    img[..., :3] += bub[..., None] * 26.0
    img[..., 3] = 255
    # Crystal facets: quantised noise cells -> stepped height.
    cells = np.floor(_fbm2(gx * 5, gz * 5, seed=seed + 12, octaves=3,
                           period=period * 5) * 7) / 7
    height = cells * 0.55 + mottle * 0.3 + frost * 0.25 - cracks * 0.35
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 0.65)))
    _TEX_CACHE[name] = pair
    return pair


def _frost_patch_texture(seed=13, size=256):
    """Radial frost decal: opaque crystalline centre fading to transparent
    ragged edge. For alpha-BLEND discs laid on ice/water surfaces."""
    name = f"ice4_frostpatch_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    yy, xx = np.mgrid[0:size, 0:size]
    u = (xx + 0.5) / size * 2 - 1
    v = (yy + 0.5) / size * 2 - 1
    r = np.hypot(u, v)
    period = 5
    gx, gz = _grid_uv(size, period)
    rag = _fbm2(gx, gz, seed=seed, octaves=5, period=period)
    alpha = _smoothstep(1.0, 0.35, r + (rag - 0.5) * 0.55)
    cracks = _crack_lines(size, seed + 2, count=10)
    img = np.zeros((size, size, 4), np.float64)
    img[..., :3] = np.array([240.0, 247.0, 249.0])[None, None, :] \
        * (0.92 + 0.10 * rag)[..., None]
    img[..., :3] += cracks[..., None] * 8.0
    img[..., 3] = alpha * 235
    ref = _tex(name, np.clip(img, 0, 255).astype(np.uint8), wrap="clamp")
    _TEX_CACHE[name] = ref
    return ref


def _crack_plane_texture(seed=15, size=256):
    """Internal fracture plane: bright crack web on transparent ground."""
    name = f"ice4_crackplane_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    cracks = _crack_lines(size, seed, count=30)
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot((xx + 0.5) / size * 2 - 1, (yy + 0.5) / size * 2 - 1)
    alpha = cracks * _smoothstep(1.05, 0.45, r)
    img = np.zeros((size, size, 4), np.uint8)
    img[..., :3] = 250
    img[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    ref = _tex(name, img, wrap="clamp")
    _TEX_CACHE[name] = ref
    return ref


def _water_textures(seed=19, size=512):
    """Water: subtle depth-mottle albedo + tileable wave normal (integer
    frequency directional waves, so scrolling never seams)."""
    name = f"water4_water_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 6
    gx, gz = _grid_uv(size, period)
    mottle = _fbm2(gx, gz, seed=seed, octaves=4, period=period)
    img = np.zeros((size, size, 4), np.float64)
    shallow = np.array([146.0, 190.0, 200.0])
    deepc = np.array([84.0, 138.0, 162.0])
    img[..., :3] = _lerp(deepc[None, None, :], shallow[None, None, :],
                         mottle[..., None])
    img[..., 3] = 255
    # Directional wave height, integer cycles per tile -> tileable.
    u = (np.arange(size) + 0.5) / size
    gu, gv = np.meshgrid(u, u)
    height = np.zeros((size, size))
    rng = np.random.default_rng(seed)
    for (fx, fy, amp) in [(3, 1, 1.0), (-2, 4, 0.8), (6, -3, 0.55),
                          (9, 5, 0.38), (-11, 7, 0.26), (15, -9, 0.18)]:
        phase = rng.uniform(0, 2 * math.pi)
        height += amp * np.sin(2 * math.pi * (fx * gu + fy * gv) + phase)
    warp = (_fbm2(gx * 2, gz * 2, seed=seed + 4, octaves=3,
                  period=period * 2) - 0.5) * 0.35
    height += warp
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 0.5)))
    _TEX_CACHE[name] = pair
    return pair


def _strata_texture(seed=23, size=256):
    """Ice edge strata: horizontal freeze layers for sheet/block sides."""
    name = f"ice4_strata_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 6
    gx, gz = _grid_uv(size, period)
    warp = (_fbm2(gx, gz, seed=seed, octaves=4, period=period) - 0.5) * 0.6
    v = (np.arange(size) + 0.5) / size
    bands = 0.5 + 0.5 * np.sin((v[:, None] * 7 + warp) * 2 * math.pi)
    img = np.zeros((size, size, 4), np.float64)
    lo = np.array([138.0, 188.0, 214.0])
    hi = np.array([226.0, 242.0, 247.0])
    img[..., :3] = _lerp(lo[None, None, :], hi[None, None, :],
                         (bands ** 1.4)[..., None])
    img[..., 3] = 255
    ref = _tex(name, np.clip(img, 0, 255).astype(np.uint8))
    _TEX_CACHE[name] = ref
    return ref


# ----------------------------------------------------------------- materials
def ice_materials_v4(seed=11):
    """Dict of layered ice materials: shell / core / frost / edge / crack.
    Shell: near-opaque alpha so the block grounds itself, Fresnel env
    reflection + clearcoat for the wet sheen, translucency for backlight.
    Core: faint blue emissive volume fake. Frost: matte white cap.
    Edge: strata side walls. Crack: internal fracture planes."""
    albedo, normal = _ice_textures(seed)
    shell = Material(color="#eaf4f8", roughness=0.24, texture=albedo,
                     normal_texture=normal, normal_strength=0.55,
                     tex_repeat=(1.6, 1.6), alpha=0.93,
                     alpha_mode=ALPHA_BLEND, fresnel_strength=0.85,
                     translucency=0.50, spec_boost=1.5,
                     reflect_strength=1.15, clearcoat=0.45,
                     clearcoat_roughness=0.18, name="ice4_shell")
    core = Material(color="#bfe0f0", roughness=0.55, alpha=0.20,
                    alpha_mode=ALPHA_BLEND, translucency=0.65,
                    emissive="#8fc4de", emissive_strength=0.05,
                    name="ice4_core")
    frost = Material(color="#f4f8f8", roughness=0.82, texture=albedo,
                     normal_texture=normal, normal_strength=0.8,
                     tex_repeat=(2.4, 2.4), alpha=0.98,
                     alpha_mode=ALPHA_BLEND, translucency=0.35,
                     spec_boost=0.85, name="ice4_frost")
    edge = Material(color="#dceef4", roughness=0.38,
                    texture=_strata_texture(seed + 12),
                    tex_repeat=(3.0, 1.0), alpha=0.95,
                    alpha_mode=ALPHA_BLEND, fresnel_strength=0.7,
                    translucency=0.55, spec_boost=1.2,
                    name="ice4_edge")
    crack = Material(color="#ffffff", roughness=0.6,
                     texture=_crack_plane_texture(seed + 4), alpha=0.55,
                     alpha_mode=ALPHA_BLEND, double_sided=True,
                     name="ice4_crack")
    patch = Material(color="#ffffff", roughness=0.85,
                     texture=_frost_patch_texture(seed + 2), alpha=0.92,
                     alpha_mode=ALPHA_BLEND, translucency=0.3,
                     name="ice4_frost_patch")
    return {"shell": shell, "core": core, "frost": frost, "edge": edge,
            "crack": crack, "patch": patch}


def water_material_v4(seed=19, depth_tint="#9fc6d4", alpha=0.94,
                      ripple=0.30):
    """Water surface material. Two normal-perturbation layers: tiling wave
    normal map (scroll with water_uv_offset) + renderer shader ripple
    (world-space, time-driven). Fresnel reflection + clearcoat carry the
    sky reflection; depth_tint multiplies the mottle albedo. No refraction
    (see module docstring)."""
    albedo, normal = _water_textures(seed)
    return Material(color=depth_tint, roughness=0.10, texture=albedo,
                    normal_texture=normal, normal_strength=0.75,
                    tex_repeat=(3.0, 2.0), alpha=alpha,
                    alpha_mode=ALPHA_BLEND, fresnel_strength=1.35,
                    translucency=0.18, spec_boost=2.2,
                    reflect_strength=1.45, clearcoat=0.7,
                    clearcoat_roughness=0.08, ripple=ripple,
                    name="water4_surface")


def water_uv_offset(time_s, speed=(0.018, 0.011)):
    """Item.uv_offset value for scrolling water normals/albedo at time_s.
    Coordinator: item.uv_offset = water_uv_offset(t) each frame (cheap,
    no geometry rebuild). Offsets wrap naturally via repeat wrapping."""
    return (time_s * speed[0] % 1.0, time_s * speed[1] % 1.0)


# ------------------------------------------------------------------ geometry
def _mesh(pos, norm, uv, idx, name):
    return MeshV3(np.asarray(pos, np.float32), np.asarray(norm, np.float32),
                  np.asarray(uv, np.float32), np.asarray(idx, np.uint32),
                  name=name)


def _smooth_normals(pos, idx):
    pos = np.asarray(pos, float)
    tri_idx = np.asarray(idx).reshape(-1, 3)
    tri = pos[tri_idx]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n = np.zeros_like(pos)
    for k in range(3):
        np.add.at(n, tri_idx[:, k], fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1.0
    return (n / ln).astype(np.float32)


def _merge_parts(parts, name):
    pos_l, uv_l, idx_l, base = [], [], [], 0
    for pos, uv, idx in parts:
        pos = np.asarray(pos, float); uv = np.asarray(uv, float)
        idx = np.asarray(idx, np.uint32).reshape(-1)
        pos_l.append(pos); uv_l.append(uv); idx_l.append(idx + base)
        base += len(pos)
    pos = np.vstack(pos_l); uv = np.vstack(uv_l)
    idx = np.concatenate(idx_l)
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def _grid_box(w, h, d, nx=8, ny=6, nz=6, jitter=0.0, chamfer=0.0, seed=2,
              name="ice4_box", uv_scale=1.0):
    """Subdivided box, chamfered edges, noise-displaced faces (own copy of
    the capability_tests.grid_box idea, with fBm displacement instead of
    per-vertex white noise so faces undulate instead of sparkling)."""
    pos, uv, idx = [], [], []
    faces = [(2, 1, 0, 1, nx, ny, w, h, d / 2), (2, -1, 0, 1, nx, ny, w, h,
                                                  d / 2),
             (0, 1, 2, 1, nz, ny, d, h, w / 2), (0, -1, 2, 1, nz, ny, d, h,
                                                 w / 2),
             (1, 1, 0, 2, nx, nz, w, d, h / 2), (1, -1, 0, 2, nx, nz, w, d,
                                                 h / 2)]
    for axis, sign, ua, va, nu, nv, su, sv, depth in faces:
        base = len(pos)
        if jitter > 0:
            fu_g, fv_g = np.meshgrid(np.linspace(0, 1, nu + 1),
                                     np.linspace(0, 1, nv + 1))
            noise_g = _fbm2(fu_g * 3 + axis, fv_g * 3 + sign,
                            seed=seed, octaves=3)
        for j in range(nv + 1):
            for i in range(nu + 1):
                fu, fv = i / nu, j / nv
                p = np.zeros(3)
                p[ua] = (fu - 0.5) * su
                p[va] = (fv - 0.5) * sv
                p[axis] = sign * depth
                e = min(min(fu, 1 - fu) * su, min(fv, 1 - fv) * sv)
                if chamfer > 0 and e < chamfer:
                    p[axis] -= sign * (chamfer - e) * 0.85
                if jitter > 0 and 0 < i < nu and 0 < j < nv:
                    p[axis] += sign * (noise_g[j, i] - 0.5) * 2 * jitter
                pos.append(tuple(p))
                uv.append((fu * uv_scale, fv * uv_scale))
        orient = 1 if (axis, ua, va) in [(2, 0, 1), (0, 1, 2), (1, 2, 0)] \
            else -1
        for j in range(nv):
            for i in range(nu):
                q = base + j * (nu + 1) + i
                b = q + nu + 1
                idx += [q, q + 1, b, q + 1, b + 1, b] \
                    if sign * orient > 0 else [q, b, q + 1, q + 1, b, b + 1]
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def _plane_part(w, d, y=0.0):
    pos = [(-w / 2, y, -d / 2), (w / 2, y, -d / 2), (w / 2, y, d / 2),
           (-w / 2, y, d / 2)]
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    idx = [0, 2, 1, 0, 3, 2]
    return np.asarray(pos, float), np.asarray(uv, float), \
        np.asarray(idx, np.uint32)


def _disc_part(rx, rz, y=0.0, seg=28):
    pos = [(0, y, 0)]
    uv = [(0.5, 0.5)]
    for i in range(seg + 1):
        a = i / seg * 2 * math.pi
        pos.append((rx * math.cos(a), y, rz * math.sin(a)))
        uv.append((0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    idx = []
    for i in range(seg):
        idx += (0, i + 2, i + 1)
    return np.asarray(pos, float), np.asarray(uv, float), \
        np.asarray(idx, np.uint32)


def _ellipsoid_part(center, radii, seg=7, rings=5):
    center = np.asarray(center, float)
    pos, uv, idx = [], [], []
    for j in range(rings + 1):
        phi = -math.pi / 2 + j / rings * math.pi
        for i in range(seg + 1):
            th = i / seg * 2 * math.pi
            pos.append(tuple(center + np.array(
                [radii[0] * math.cos(phi) * math.cos(th),
                 radii[1] * math.sin(phi),
                 radii[2] * math.cos(phi) * math.sin(th)])))
            uv.append((i / seg, j / rings))
    for j in range(rings):
        for i in range(seg):
            q = j * (seg + 1) + i
            b = q + seg + 1
            idx += (q, b, q + 1, q + 1, b, b + 1)
    return np.asarray(pos), np.asarray(uv), np.asarray(idx, np.uint32)


def _cone_part(base_center, direction, length, radius, seg=6):
    """Crystal spike: cone from base_center along direction."""
    c = np.asarray(base_center, float)
    axis = np.asarray(direction, float)
    axis = axis / max(np.linalg.norm(axis), 1e-9)
    ref = np.array([0, 1, 0.]) if abs(axis[1]) < 0.9 \
        else np.array([1, 0, 0.])
    u = np.cross(axis, ref); u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    pos, uv, idx = [], [], []
    for i in range(seg + 1):
        a = i / seg * 2 * math.pi
        pos.append(tuple(c + radius * (math.cos(a) * u + math.sin(a) * v)))
        uv.append((i / seg, 0))
    tip = len(pos)
    pos.append(tuple(c + axis * length))
    uv.append((0.5, 1))
    for i in range(seg):
        idx += (i, i + 1, tip)
    return np.asarray(pos), np.asarray(uv), np.asarray(idx, np.uint32)


def _bubble_cluster(w, h, d, count, seed, y_range=(-0.3, 0.3)):
    """Merged tiny white spheres inside a block/sheet volume — frozen air
    bubbles seen through the shell. One Item, alpha BLEND."""
    rng = np.random.default_rng(seed)
    parts = []
    for _ in range(count):
        c = (rng.uniform(-w / 2, w / 2) * 0.82,
             rng.uniform(*y_range) * h,
             rng.uniform(-d / 2, d / 2) * 0.82)
        r = rng.uniform(0.006, 0.020) * max(w, d)
        parts.append(_ellipsoid_part(c, (r, r * 1.25, r), seg=6, rings=4))
    return _merge_parts(parts, "ice4_bubbles")


_BUBBLE_MAT = None


def _bubble_material():
    global _BUBBLE_MAT
    if _BUBBLE_MAT is None:
        _BUBBLE_MAT = Material(color="#f2f8fa", roughness=0.5, alpha=0.5,
                               alpha_mode=ALPHA_BLEND, translucency=0.4,
                               name="ice4_bubbles")
    return _BUBBLE_MAT


# ---------------------------------------------------------------- ice sheet
def ice_sheet_rect(w=10.55, d=4.55, thickness=0.09, frac=0.7, seed=41,
                   growth_edge="+x", frost_patches=7, crystals=True):
    """Irregular ice sheet growing across a rectangular basin (replaces the
    V12 plank slabs). Local space: sheet occupies x in [-w/2, -w/2+frac*w]
    (growth toward +x; growth_edge="-x" mirrors), top surface at y=0,
    thickness downward. Coordinator places it at water level + ~0.03.

    Construction: subdivided top grid with fBm height undulation and a
    noise-displaced leading edge (dendritic fingers, not a straight cut),
    strata-material side walls giving real thickness, frost-patch decals,
    internal crack planes just under the top, bubble cluster, and a
    crystal growth front (merged frost spikes) along the leading edge.
    frac=1 closes the sheet (front crystals omitted at the wall)."""
    rng = np.random.default_rng(seed)
    mats = ice_materials_v4(seed=11)
    sign = 1.0 if growth_edge == "+x" else -1.0
    sheet_w = max(w * frac, 0.2)
    nx = max(10, int(sheet_w / 0.28))
    nz = max(8, int(d / 0.28))
    # Leading-edge finger displacement per row (dendritic growth front).
    finger = (_fbm2(np.zeros((nz + 1, 1)),
                    np.linspace(0, 3.2, nz + 1)[:, None],
                    seed=seed, octaves=4)[:, 0] - 0.5) * 0.85
    finger *= min(1.0, (1.0 - frac) * 4 + 0.15)
    xs = np.linspace(0, sheet_w, nx + 1)
    zs = np.linspace(-d / 2, d / 2, nz + 1)
    gx, gz = np.meshgrid(xs, zs)
    # Warp x so the leading edge follows the finger profile; interior
    # columns blend to straight so UVs stay sane.
    blend = (gx / sheet_w) ** 3
    gx_w = gx + finger[:, None] * blend
    und = (_fbm2(gx / 1.7, gz / 1.7, seed=seed + 3, octaves=4) - 0.5) * 0.035
    und += (_fbm2(gx / 0.45, gz / 0.45, seed=seed + 5, octaves=3)
            - 0.5) * 0.012
    # Slight lift at the frozen-in walls, dip at the growth front.
    und += 0.02 * np.exp(-gx / 0.5) - 0.012 * np.exp(-(sheet_w - gx) / 0.4)
    top_pos = np.stack([sign * (gx_w - w / 2), und, gz], axis=2) \
        .reshape(-1, 3)
    top_uv = np.stack([gx / 2.2, (gz + d / 2) / 2.2], axis=2).reshape(-1, 2)
    idx = []
    for j in range(nz):
        for i in range(nx):
            q = j * (nx + 1) + i
            b = q + nx + 1
            idx += (q, b, q + 1, q + 1, b, b + 1) if sign > 0 \
                else (q, q + 1, b, q + 1, b + 1, b)
    top = _mesh(top_pos, _smooth_normals(top_pos, idx), top_uv, idx,
                "ice4_sheet_top")
    items = [Item(top, mats["shell"], np.eye(4), cast_shadow=False,
                  name="ice4_sheet")]
    # Side walls (thickness) around the sheet perimeter: leading edge +
    # two long sides. Wall (x=0) side is buried in the basin rim.
    wall_parts = []
    edge_rows = []
    for j in range(nz + 1):                       # leading edge column
        edge_rows.append(top_pos[j * (nx + 1) + nx])
    side_a = [top_pos[i] for i in range(nx + 1)]
    side_b = [top_pos[nz * (nx + 1) + i] for i in range(nx + 1)]
    for strip in (edge_rows, side_a, side_b):
        pos, uv, sidx = [], [], []
        dist = 0.0
        for k, p in enumerate(strip):
            if k > 0:
                dist += float(np.linalg.norm(p - strip[k - 1]))
            pos.append(tuple(p))
            pos.append((p[0], p[1] - thickness, p[2]))
            uv.append((dist / 0.8, 1.0))
            uv.append((dist / 0.8, 0.0))
        for k in range(len(strip) - 1):
            q = k * 2
            sidx += (q, q + 2, q + 1, q + 1, q + 2, q + 3)
        wall_parts.append((np.asarray(pos), np.asarray(uv),
                           np.asarray(sidx, np.uint32)))
    walls = _merge_parts(wall_parts, "ice4_sheet_edge")
    items.append(Item(walls, mats["edge"], np.eye(4), cast_shadow=False,
                      name="ice4_sheet_edge"))
    # Frost patch decals on top.
    patch_parts = []
    for i in range(frost_patches):
        px = sign * (rng.uniform(0.08, 0.92) * sheet_w - w / 2)
        pz = rng.uniform(-d / 2, d / 2) * 0.82
        rx = rng.uniform(0.5, 1.3)
        part = _disc_part(rx, rx * rng.uniform(0.55, 0.9),
                          y=0.016 + i * 0.0012, seg=24)
        rot = RY(rng.uniform(0, 6.28))[:3, :3]
        pos = (rot @ part[0].T).T + np.array([px, 0, pz])
        patch_parts.append((pos, part[1], part[2]))
    if patch_parts:
        items.append(Item(_merge_parts(patch_parts, "ice4_sheet_frost"),
                          mats["patch"], np.eye(4), cast_shadow=False,
                          depth_write=False, name="ice4_sheet_frost"))
    # Internal crack planes + bubbles (thickness parallax).
    for i in range(3):
        pw = sheet_w * rng.uniform(0.4, 0.7)
        part = _plane_part(pw, d * rng.uniform(0.5, 0.85), y=-0.03 - i * 0.02)
        m = T(sign * (sheet_w * rng.uniform(0.3, 0.65) - w / 2), 0,
              rng.uniform(-0.5, 0.5)) @ RY(rng.uniform(-0.4, 0.4))
        pos = (m[:3, :3] @ part[0].T).T + m[:3, 3]
        items.append(Item(_merge_parts([(pos, part[1], part[2])],
                                       "ice4_sheet_crack"),
                          mats["crack"], np.eye(4), cast_shadow=False,
                          depth_write=False, name="ice4_sheet_crack"))
    bubbles = _bubble_cluster(sheet_w, thickness, d, 90, seed + 7,
                              y_range=(-0.45, -0.1))
    items.append(Item(bubbles, _bubble_material(),
                      T(sign * (sheet_w / 2 - w / 2), 0, 0),
                      cast_shadow=False, name="ice4_sheet_bubbles"))
    # Crystal growth front along the leading edge.
    if crystals and frac < 0.985:
        parts = []
        for j in range(nz + 1):
            p = edge_rows[j]
            for _ in range(3):
                base = p + np.array([rng.normal(0, 0.05), -0.01,
                                     rng.normal(0, 0.07)])
                direction = (sign * rng.uniform(0.5, 1.0),
                             rng.uniform(0.15, 0.75),
                             rng.normal(0, 0.45))
                parts.append(_cone_part(
                    base, direction, rng.uniform(0.05, 0.16),
                    rng.uniform(0.012, 0.03), seg=5))
        items.append(Item(_merge_parts(parts, "ice4_growth_front"),
                          mats["frost"], np.eye(4), cast_shadow=False,
                          name="ice4_growth_front"))
    return items


# ---------------------------------------------------------------- ice block
def ice_block_v4(w=0.66, h=0.44, d=0.44, seed=2, outline=False,
                 bubbles=46, detail="full"):
    """Hero ice block: chamfered fBm-displaced shell, glowing core, frost
    cap, 3 internal crack planes, bubble cluster. Centred at origin.
    Shell casts shadow + writes G-buffer (audit rule for BLEND ice);
    outline=True enables the selective #FFD400 hull on the shell."""
    mats = ice_materials_v4(seed=11)
    shell_mat = mats["shell"].copy()
    if outline:
        shell_mat.outline = True
        shell_mat.outline_width_px = 3.0
    items = [
        Item(_grid_box(w, h, d, 9, 7, 7, jitter=0.010, chamfer=0.075,
                       seed=seed, name="ice4_block_shell"),
             shell_mat, np.eye(4), cast_shadow=True, write_gbuffer=True,
             outline=outline, name="ice4_block_shell"),
        Item(_grid_box(w * 0.62, h * 0.55, d * 0.62, 6, 5, 5, jitter=0.016,
                       chamfer=0.09, seed=seed + 9, name="ice4_block_core"),
             mats["core"], np.eye(4), cast_shadow=False,
             name="ice4_block_core"),
        Item(_grid_box(w * 0.97, 0.06, d * 0.97, 8, 1, 6, jitter=0.010,
                       chamfer=0.05, seed=seed + 4, name="ice4_block_frost"),
             mats["frost"], T(0, h / 2 - 0.012, 0), cast_shadow=False,
             name="ice4_block_frost"),
    ]
    if detail == "simple":
        # Shell + frost cap only (stacked interior blocks, distant piles).
        return [items[0], items[2]]
    rng = np.random.default_rng(seed + 20)
    for i, (ry, rz) in enumerate([(0.4, 0.45), (-0.7, -0.3), (1.2, 0.15)]):
        part = _plane_part(w * 0.72, d * 0.8)
        m = T(0, rng.uniform(-0.25, 0.25) * h, 0) @ RY(ry) @ RZ(rz)
        pos = (m[:3, :3] @ part[0].T).T + m[:3, 3]
        items.append(Item(_merge_parts([(pos, part[1], part[2])],
                                       "ice4_block_crack"),
                          mats["crack"], np.eye(4), cast_shadow=False,
                          depth_write=False, name="ice4_block_crack"))
    if bubbles:
        items.append(Item(_bubble_cluster(w, h, d, bubbles, seed + 30),
                          _bubble_material(), np.eye(4),
                          cast_shadow=False, name="ice4_block_bubbles"))
    return items


def icicle_cluster(count=9, length=0.34, seed=27, spread=0.5):
    """Hanging icicles (merged cones, shell material) in local space:
    bases near y=0 within `spread` in x, tips down. For dome vents /
    basin rim drips. Returns one Item."""
    rng = np.random.default_rng(seed)
    parts = []
    for i in range(count):
        x = (i / max(count - 1, 1) - 0.5) * spread + rng.normal(0, 0.02)
        ln = length * rng.uniform(0.45, 1.15)
        parts.append(_cone_part((x, 0, rng.normal(0, 0.02)),
                                (rng.normal(0, 0.06), -1,
                                 rng.normal(0, 0.06)),
                                ln, rng.uniform(0.014, 0.032), seg=7))
    mats = ice_materials_v4(seed=11)
    return Item(_merge_parts(parts, "ice4_icicles"), mats["shell"],
                np.eye(4), cast_shadow=False, name="ice4_icicles")


# --------------------------------------------------------------------- water
def water_surface(w=10.55, d=4.55, seg_x=48, seg_z=24, wave_amp=0.0,
                  time_s=0.0, seed=19, depth_tint="#9fc6d4"):
    """Water plane at y=0 (local), centred. wave_amp>0 bakes gentle vertex
    waves for time_s (rebuild per frame = dynamic mesh; prefer wave_amp=0
    + shader ripple + water_uv_offset scroll for production frames).
    Returns one Item, cast_shadow=False, depth_write=False."""
    xs = np.linspace(-w / 2, w / 2, seg_x + 1)
    zs = np.linspace(-d / 2, d / 2, seg_z + 1)
    gx, gz = np.meshgrid(xs, zs)
    if wave_amp > 0:
        h = wave_amp * (np.sin(gx * 2.1 + time_s * 1.9)
                        * np.cos(gz * 2.6 - time_s * 1.5)
                        + 0.5 * np.sin((gx + gz) * 3.7 - time_s * 2.6))
        # Calm at the edges (meniscus against basin walls).
        edge = _smoothstep(0, 0.6, w / 2 - np.abs(gx)) \
            * _smoothstep(0, 0.6, d / 2 - np.abs(gz))
        h = h * edge
    else:
        h = np.zeros_like(gx)
    pos = np.stack([gx.ravel(), h.ravel(), gz.ravel()], axis=1)
    uv = np.stack([(gx / w + 0.5).ravel(), (gz / d + 0.5).ravel()], axis=1)
    idx = []
    for j in range(seg_z):
        for i in range(seg_x):
            q = j * (seg_x + 1) + i
            b = q + seg_x + 1
            idx += (q, b, q + 1, q + 1, b, b + 1)
    mesh = _mesh(pos, _smooth_normals(pos, idx), uv, idx, "water4_surface")
    return Item(mesh, water_material_v4(seed=seed, depth_tint=depth_tint),
                np.eye(4), cast_shadow=False, depth_write=False,
                name="water4_surface")


def basin_ice_water(w=10.55, d=4.55, sheet_frac=0.55, seed=41,
                    water_y=0.40, sheet_lift=0.035, time_s=0.0):
    """Water + growing ice sheet combo for the basin (local origin at basin
    centre, ground y=0). Water scroll offset for time_s is baked into the
    item; coordinator may instead update uv_offset per frame via
    water_uv_offset(t). sheet_frac=0 -> open water only."""
    items = []
    water = water_surface(w, d, seed=seed)
    water.matrix = T(0, water_y, 0)
    water.uv_offset = water_uv_offset(time_s)
    items.append(water)
    if sheet_frac > 0:
        for it in ice_sheet_rect(w, d, frac=sheet_frac, seed=seed):
            it.matrix = T(0, water_y + sheet_lift, 0) @ it.matrix
            items.append(it)
    return items


def item_stats(items):
    draws = len(items)
    tris = sum(it.mesh.tri_count for it in items)
    return draws, tris


# ---------------------------------------------------------------- self-test
def _self_test():
    import hashlib

    def check(items, label):
        assert items, label
        for it in items:
            pos = np.asarray(it.mesh.pos, float)
            assert np.isfinite(pos).all(), (label, it.name)
            assert np.isfinite(np.asarray(it.mesh.norm, float)).all()
            assert np.isfinite(np.asarray(it.mesh.uv, float)).all()
            assert np.asarray(it.mesh.idx).max() < len(pos)
            assert it.mesh.tri_count > 0
        return item_stats(items)

    mats = ice_materials_v4()
    for role in ("shell", "core", "frost", "edge", "crack", "patch"):
        assert role in mats
    assert mats["shell"].alpha_mode == ALPHA_BLEND
    assert mats["shell"].translucency > 0.3
    assert mats["shell"].fresnel_strength > 0.5
    wm = water_material_v4()
    assert wm.ripple > 0 and wm.normal_texture is not None
    assert water_uv_offset(10.0) != water_uv_offset(0.0)
    assert all(0 <= c < 1 for c in water_uv_offset(123.4))

    albedo, _ = _ice_textures(11)
    tex_hash = hashlib.sha256(np.asarray(albedo.array).tobytes()) \
        .hexdigest()[:12]
    assert albedo.array.shape == (512, 512, 4)

    # Sheet: irregular leading edge (x extent varies by row), thickness
    # walls below top, growth front present, frac controls extent.
    sheet = ice_sheet_rect(frac=0.6, seed=41)
    stats_sheet = check(sheet, "sheet")
    names = [it.name for it in sheet]
    assert "ice4_growth_front" in names and "ice4_sheet_edge" in names
    top = sheet[0]
    pos = np.asarray(top.mesh.pos, float)
    nz = int(4.55 / 0.28)
    nx = int(10.55 * 0.6 / 0.28)
    grid = pos.reshape(nz + 1, nx + 1, 3)
    lead_x = grid[:, -1, 0]
    assert lead_x.std() > 0.05, f"leading edge too straight {lead_x.std()}"
    assert pos[:, 0].min() >= -10.55 / 2 - 0.01
    assert lead_x.mean() < 10.55 / 2 - 2.0     # frac=0.6 leaves open water
    edge = [it for it in sheet if it.name == "ice4_sheet_edge"][0]
    assert np.asarray(edge.mesh.pos)[:, 1].min() < -0.05, "no thickness"
    full = ice_sheet_rect(frac=1.0, seed=41)
    check(full, "sheet_full")
    assert "ice4_growth_front" not in [it.name for it in full]

    # Block: bounds, shadow/gbuffer flags, outline flag.
    block = ice_block_v4(outline=True)
    stats_block = check(block, "block")
    shell = block[0]
    assert shell.cast_shadow and shell.write_gbuffer and shell.outline
    bp = np.asarray(shell.mesh.pos, float)
    assert abs(bp[:, 0].max() - 0.33) < 0.03
    assert abs(bp[:, 1].max() - 0.22) < 0.03
    # Box normals point outward on average.
    bn = np.asarray(shell.mesh.norm, float)
    assert np.einsum("ij,ij->i", bn, bp).mean() > 0.05

    # Water + basin combo + icicles.
    water = water_surface(wave_amp=0.01, time_s=1.0)
    check([water], "water")
    assert np.asarray(water.mesh.pos)[:, 1].std() > 0.001
    basin = basin_ice_water(sheet_frac=0.55, time_s=2.0)
    stats_basin = check(basin, "basin")
    assert basin[0].name == "water4_surface"
    assert abs(basin[0].matrix[1, 3] - 0.40) < 1e-9
    check([icicle_cluster()], "icicles")
    print(f"ice_water_v4 self-test OK: ice_tex_hash={tex_hash} "
          f"sheet={stats_sheet} block={stats_block} basin={stats_basin}")


if __name__ == "__main__":
    _self_test()
