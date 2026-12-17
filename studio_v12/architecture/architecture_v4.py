"""Architecture V4 (V13 hero correction) — yakhchal dome + Persian house.

Fixes the V12 oversized adobe blocks (capability_tests.mat_brick repeated a
library PBR pack at a scale that read as giant blocks) with a procedural
small-course mud-brick material whose world scale is explicit, plus a more
detailed dome (voussoir arch door, tapered buttresses, vents, plinth,
interior ice store for cutaway) and a Persian house with windcatcher.

Import (coordinator):
    import sys
    sys.path += ["<studio>/renderer", "<studio>/architecture",
                 "<studio>/materials"]
    from architecture_v4 import (adobe_material, plaster_material,
        wood_material, stone_material, yakhchal_v4, persian_house,
        arched_opening, village_wall)

Conventions match capability_tests (T/RX/RY/RZ/S duplicated, no circular
import; Item.name prefixed "arch4_"). Deterministic seeds, numpy/PIL
procedural textures, cached. No GL, no rendering here. Interior ice uses
materials/ice_water_v4.ice_block_v4 (imported lazily so this module still
loads if the materials dir is not on sys.path yet — it adds it itself).

BRICK SCALE (the V12 defect): one texture tile = TILE_W x TILE_H metres =
3.36 x 1.80 m holding 12 x 20 bricks, i.e. each mud brick is 0.28 x 0.09 m
with ~0.015 m mortar — real adobe coursing. All UVs in this module are in
TILES (metres / tile size), and adobe_material() sets tex_repeat=(1,1).
Geometry helpers below (_lathe_uv, _box_uv) emit tile-space UVs; if the
coordinator applies adobe_material() to foreign geometry, its UVs must be
in tile units or the brick scale will be wrong again.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_STUDIO = os.path.dirname(_HERE)
for _p in (os.path.join(_STUDIO, "renderer"),
           os.path.join(_STUDIO, "materials")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from renderer_v3 import (ALPHA_BLEND, ALPHA_MASK, Item, Material,  # noqa: E402
                         MeshV3, TextureRef)

TILE_W, TILE_H = 3.36, 1.80        # metres per adobe texture tile
BRICK_L, BRICK_H = 0.28, 0.09      # metres per mud brick (incl. mortar)

__all__ = [
    "T", "RX", "RY", "RZ", "S", "TILE_W", "TILE_H",
    "adobe_material", "plaster_material", "wood_material", "stone_material",
    "straw_material", "arched_opening", "yakhchal_v4", "persian_house",
    "village_wall", "item_stats",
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


def _adobe_textures(seed=7, size=512, weathering=0.6):
    """Small-course mud brick: 12 cols x 20 rows per tile. Per-brick tone
    variation, recessed mortar, straw flecks, pitting, vertical weather
    streaks and salt efflorescence. Returns (albedo, normal, ao) refs;
    AO darkens mortar joints. Tileable both axes."""
    name = f"arch4_adobe_{seed}_{weathering}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    cols, rows = 12, 20
    u = (np.arange(size) + 0.5) / size
    v = (np.arange(size) + 0.5) / size
    gu, gv = np.meshgrid(u, v)
    row = np.floor(gv * rows)
    offset = (row % 2) * 0.5
    col = np.floor(gu * cols + offset)
    fu = (gu * cols + offset) % 1.0
    fv = (gv * rows) % 1.0
    mortar_u = _smoothstep(0.0, 0.055, fu) * _smoothstep(1.0, 0.945, fu)
    mortar_v = _smoothstep(0.0, 0.10, fv) * _smoothstep(1.0, 0.90, fv)
    brick_mask = mortar_u * mortar_v                 # 1 on brick face
    # Per-brick deterministic tone (wrapped col so the tile seams).
    brick_tone = _hash2((col % cols).astype(np.int64),
                        row.astype(np.int64), seed)
    brick_hue = _hash2((col % cols).astype(np.int64),
                       row.astype(np.int64), seed + 31)
    period = 6
    gx, gz = _grid_uv(size, period)
    mottle = _fbm2(gx, gz, seed=seed + 3, octaves=5, period=period)
    pitting = _fbm2(gx * 6, gz * 6, seed=seed + 5, octaves=3,
                    period=period * 6)
    # Vertical rain streaks: noise stretched vertically (low v frequency).
    streak = _fbm2(gx * 3, gz * 0.5, seed=seed + 8, octaves=3, period=None)
    # _fbm2 period=None is not tileable in u; rebuild streak tileably:
    streak = _value_noise(gx * 3, gz * 0.35, seed + 8, period=period * 3)
    streak = 0.6 * streak + 0.4 * _value_noise(
        gx * 6, gz * 0.7, seed + 9, period=period * 6)
    salt = _smoothstep(0.66, 0.85,
                       _fbm2(gx * 2, gz * 2, seed=seed + 11, octaves=4,
                             period=period * 2)) * weathering
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (size, size))
    brick_lo = np.array([168.0, 132.0, 94.0])
    brick_hi = np.array([206.0, 172.0, 126.0])
    mortar_col = np.array([150.0, 126.0, 96.0])
    img = np.zeros((size, size, 4), np.float64)
    brick_col = _lerp(brick_lo[None, None, :], brick_hi[None, None, :],
                      (0.25 + 0.65 * brick_tone)[..., None])
    brick_col[..., 0] *= 1.0 + (brick_hue - 0.5) * 0.10   # red variation
    brick_col[..., 2] *= 1.0 - (brick_hue - 0.5) * 0.08
    img[..., :3] = _lerp(mortar_col[None, None, :], brick_col,
                         brick_mask[..., None])
    img[..., :3] *= (0.90 + 0.18 * mottle)[..., None]
    img[..., :3] *= (1.0 - weathering * 0.16
                     * _smoothstep(0.55, 0.9, streak))[..., None]
    img[..., :3] = _lerp(img[..., :3],
                         np.array([228.0, 220.0, 204.0])[None, None, :],
                         (salt * 0.45)[..., None])
    img[..., :3] += grain[..., None] * 5.0
    # Straw flecks: short bright dashes inside bricks.
    fleck = _hash2(np.arange(size)[None, :].repeat(size, 0) // 6,
                   np.arange(size)[:, None].repeat(size, 1) // 2, seed + 17)
    img[..., :3] += np.where((fleck > 0.93) & (brick_mask > 0.5),
                             26.0, 0.0)[..., None] \
        * np.array([1.0, 0.92, 0.62])[None, None, :]
    img[..., 3] = 255
    # Height: brick faces proud of mortar, per-brick undulation, pitting.
    height = brick_mask * (0.55 + 0.30 * brick_tone) \
        + (pitting - 0.5) * 0.22 + grain * 0.03
    ao = np.zeros((size, size, 4), np.uint8)
    ao_val = 150 + 105 * brick_mask
    ao[..., 0] = np.clip(ao_val, 0, 255).astype(np.uint8)
    ao[..., 1] = 235                                # roughness (MR G)
    ao[..., 2] = 0                                  # metallic (MR B)
    ao[..., 3] = 255
    refs = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 0.85)),
            _tex(name + "_ao", ao))
    _TEX_CACHE[name] = refs
    return refs


def adobe_material(seed=7, tint="#ffffff", weathering=0.6,
                   double_sided=False):
    """Mud-brick material at true scale. Geometry UVs must be in tile
    units (see module docstring)."""
    albedo, normal, ao = _adobe_textures(seed, weathering=weathering)
    return Material(color=tint, roughness=0.96, texture=albedo,
                    normal_texture=normal, normal_strength=0.85,
                    metallic_roughness_texture=ao, ao_texture=ao,
                    ao_strength=0.7, double_sided=double_sided,
                    name="arch4_adobe")


def _plaster_textures(seed=9, size=512):
    name = f"arch4_plaster_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 5
    gx, gz = _grid_uv(size, period)
    mottle = _fbm2(gx, gz, seed=seed, octaves=5, period=period)
    fine = _fbm2(gx * 5, gz * 5, seed=seed + 2, octaves=3, period=period * 5)
    streak = _value_noise(gx * 4, gz * 0.4, seed + 4, period=period * 4)
    # Hairline cracks: ridged noise threshold.
    crack_n = 1.0 - np.abs(2 * _fbm2(gx * 3, gz * 3, seed=seed + 6,
                                     octaves=4, period=period * 3) - 1)
    crack = _smoothstep(0.965, 0.995, crack_n)
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (size, size))
    lo = np.array([196.0, 172.0, 134.0])
    hi = np.array([226.0, 206.0, 170.0])
    img = np.zeros((size, size, 4), np.float64)
    img[..., :3] = _lerp(lo[None, None, :], hi[None, None, :],
                         (0.3 + 0.6 * mottle)[..., None])
    img[..., :3] *= (0.94 + 0.10 * fine)[..., None]
    img[..., :3] *= (1 - 0.10 * _smoothstep(0.6, 0.95, streak))[..., None]
    img[..., :3] *= (1 - 0.35 * crack)[..., None]
    img[..., :3] += grain[..., None] * 4.0
    img[..., 3] = 255
    height = mottle * 0.4 + fine * 0.3 - crack * 0.5 + grain * 0.03
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 0.55)))
    _TEX_CACHE[name] = pair
    return pair


def plaster_material(seed=9, tint="#ffffff", double_sided=False):
    """Mud plaster (kahgel) for dome shoulder / house walls. UVs in tile
    units (one tile ~3.4 m) like adobe."""
    albedo, normal = _plaster_textures(seed)
    return Material(color=tint, roughness=0.98, texture=albedo,
                    normal_texture=normal, normal_strength=0.6,
                    double_sided=double_sided, name="arch4_plaster")


def _wood_textures(seed=13, size=512):
    name = f"arch4_wood_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 6
    gx, gz = _grid_uv(size, period)
    # Planks run along v; grain streaks stretched along v.
    u = (np.arange(size) + 0.5) / size
    plank = np.floor(u * 5)[None, :].repeat(size, 0)
    plank_tone = _hash2(plank.astype(np.int64),
                        np.zeros_like(plank, dtype=np.int64), seed)
    grain_n = _value_noise(gx * 8, gz * 0.6, seed + 2, period=period * 8)
    grain_n = 0.6 * grain_n + 0.4 * _value_noise(
        gx * 16, gz * 1.2, seed + 3, period=period * 16)
    rings = 0.5 + 0.5 * np.sin((u[None, :] * 46
                                + grain_n * 2.2) * 2 * math.pi)
    seam = _smoothstep(0.0, 0.012, (u * 5) % 1.0) \
        * _smoothstep(1.0, 0.988, (u * 5) % 1.0)
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (size, size))
    lo = np.array([104.0, 76.0, 48.0])
    hi = np.array([152.0, 116.0, 78.0])
    img = np.zeros((size, size, 4), np.float64)
    img[..., :3] = _lerp(lo[None, None, :], hi[None, None, :],
                         (0.25 + 0.45 * plank_tone
                          + 0.30 * rings)[..., None])
    img[..., :3] *= (0.45 + 0.55 * seam)[..., None]
    img[..., :3] += grain[..., None] * 4.0
    img[..., 3] = 255
    height = rings * 0.3 + seam * 0.5 + grain * 0.03
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 0.6)))
    _TEX_CACHE[name] = pair
    return pair


def wood_material(seed=13, tint="#ffffff"):
    """Weathered timber planks. UVs in tile units (tile ~1.5 m of door)."""
    albedo, normal = _wood_textures(seed)
    return Material(color=tint, roughness=0.92, texture=albedo,
                    normal_texture=normal, normal_strength=0.65,
                    name="arch4_wood")


def _stone_textures(seed=17, size=512):
    name = f"arch4_stone_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 6
    gx, gz = _grid_uv(size, period)
    patch = _fbm2(gx, gz, seed=seed, octaves=5, period=period)
    cells = np.floor(_fbm2(gx * 3, gz * 3, seed=seed + 2, octaves=3,
                           period=period * 3) * 6) / 6
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (size, size))
    lo = np.array([142.0, 128.0, 106.0])
    hi = np.array([196.0, 182.0, 156.0])
    img = np.zeros((size, size, 4), np.float64)
    img[..., :3] = _lerp(lo[None, None, :], hi[None, None, :],
                         (0.3 + 0.5 * patch + 0.2 * cells)[..., None])
    img[..., :3] += grain[..., None] * 6.0
    img[..., 3] = 255
    height = patch * 0.5 + cells * 0.4 + grain * 0.05
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 0.8)))
    _TEX_CACHE[name] = pair
    return pair


def stone_material(seed=17, tint="#ffffff"):
    albedo, normal = _stone_textures(seed)
    return Material(color=tint, roughness=0.97, texture=albedo,
                    normal_texture=normal, normal_strength=0.8,
                    name="arch4_stone")


def _straw_texture(seed=21, size=256):
    name = f"arch4_straw_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), (176, 146, 88, 255))
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for _ in range(700):
        x, y = rng.uniform(-20, size, 2)
        ang = rng.normal(0, 0.35) + (math.pi / 2 if rng.random() < 0.5 else 0)
        ln = rng.uniform(18, 52)
        tone = rng.uniform(0.75, 1.2)
        col = (int(204 * tone), int(172 * tone), int(102 * tone), 255)
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                dr.line([(x + ox, y + oy),
                         (x + ox + ln * math.cos(ang),
                          y + oy + ln * math.sin(ang))],
                        fill=col, width=2)
    ref = _tex(name, np.asarray(img))
    _TEX_CACHE[name] = ref
    return ref


def straw_material(seed=21):
    return Material(color="#ffffff", roughness=1.0,
                    texture=_straw_texture(seed), bump_strength=0.7,
                    tex_repeat=(2.0, 2.0), name="arch4_straw")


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


def _box_part(w, h, d, uv_tile=True):
    """Box centred at origin, UVs in tile units per face (brick scale
    correct on every face). Outward winding."""
    pos, uv, idx = [], [], []
    faces = [(2, 1, 0, 1, w, h, d / 2), (2, -1, 0, 1, w, h, d / 2),
             (0, 1, 2, 1, d, h, w / 2), (0, -1, 2, 1, d, h, w / 2),
             (1, 1, 0, 2, w, d, h / 2), (1, -1, 0, 2, w, d, h / 2)]
    for axis, sign, ua, va, su, sv, depth in faces:
        base = len(pos)
        for (fu, fv) in [(0, 0), (1, 0), (1, 1), (0, 1)]:
            p = np.zeros(3)
            p[ua] = (fu - 0.5) * su
            p[va] = (fv - 0.5) * sv
            p[axis] = sign * depth
            pos.append(tuple(p))
            uv.append((fu * su / TILE_W, fv * sv / TILE_H) if uv_tile
                      else (fu, fv))
        orient = 1 if (axis, ua, va) in [(2, 0, 1), (0, 1, 2), (1, 2, 0)] \
            else -1
        if sign * orient > 0:
            idx += [base, base + 1, base + 2, base, base + 2, base + 3]
        else:
            idx += [base, base + 2, base + 1, base, base + 3, base + 2]
    return np.asarray(pos), np.asarray(uv), np.asarray(idx, np.uint32)


def _grid_box(w, h, d, nx=6, ny=5, nz=5, jitter=0.0, chamfer=0.0, seed=2,
              name="arch4_box"):
    """Subdivided chamfered box (buttresses, beams ends, steps), tile UVs."""
    pos, uv, idx = [], [], []
    faces = [(2, 1, 0, 1, nx, ny, w, h, d / 2),
             (2, -1, 0, 1, nx, ny, w, h, d / 2),
             (0, 1, 2, 1, nz, ny, d, h, w / 2),
             (0, -1, 2, 1, nz, ny, d, h, w / 2),
             (1, 1, 0, 2, nx, nz, w, d, h / 2),
             (1, -1, 0, 2, nx, nz, w, d, h / 2)]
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
                uv.append((fu * su / TILE_W, fv * sv / TILE_H))
        orient = 1 if (axis, ua, va) in [(2, 0, 1), (0, 1, 2), (1, 2, 0)] \
            else -1
        for j in range(nv):
            for i in range(nu):
                q = base + j * (nu + 1) + i
                b = q + nu + 1
                idx += [q, q + 1, b, q + 1, b + 1, b] \
                    if sign * orient > 0 else [q, b, q + 1, q + 1, b, b + 1]
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def _lathe(profile, seg=64, name="arch4_lathe", u_tiles=None,
           radial_noise=0.0, seed=3, flip=False):
    """Revolve [(radius, y)] bottom->top about Y. UV: u in tiles around
    (u_tiles defaults to circumference/TILE_W rounded to an integer so the
    brick pattern seams), v = arc length / TILE_H (true course height).
    radial_noise adds hand-built unevenness (metres, low frequency)."""
    profile = [(float(r), float(y)) for r, y in profile]
    arc = [0.0]
    for i in range(1, len(profile)):
        arc.append(arc[-1] + math.hypot(profile[i][0] - profile[i - 1][0],
                                        profile[i][1] - profile[i - 1][1]))
    if u_tiles is None:
        r_mean = float(np.mean([r for r, _ in profile]))
        u_tiles = max(1, round(2 * math.pi * r_mean / TILE_W))
    pos, uv, idx = [], [], []
    angs = np.linspace(0, 2 * math.pi, seg + 1)
    for j, (r, y) in enumerate(profile):
        if radial_noise > 0 and r > 0.05:
            n = _fbm2(np.cos(angs) * 1.6 + 3,
                      np.sin(angs) * 1.6 + y * 0.22, seed=seed, octaves=3)
            rr = r + (n - 0.5) * 2 * radial_noise
            rr[-1] = rr[0]                      # seam continuity
        else:
            rr = np.full(seg + 1, r)
        for i in range(seg + 1):
            pos.append((rr[i] * math.cos(angs[i]), y,
                        rr[i] * math.sin(angs[i])))
            uv.append((i / seg * u_tiles, arc[j] / TILE_H))
    for j in range(len(profile) - 1):
        for i in range(seg):
            q = j * (seg + 1) + i
            b = q + seg + 1
            idx += [q, q + 1, b, q + 1, b + 1, b] if flip \
                else [q, b, q + 1, q + 1, b, b + 1]
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def _tube_part(p0, p1, r0, r1=None, seg=10):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    r1 = r0 if r1 is None else r1
    axis = p1 - p0
    ln = max(np.linalg.norm(axis), 1e-9)
    axis = axis / ln
    ref = np.array([0, 1, 0.]) if abs(axis[1]) < 0.9 \
        else np.array([1, 0, 0.])
    u = np.cross(axis, ref); u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    pos, uv, idx = [], [], []
    for j, (c, r) in enumerate(((p0, r0), (p1, r1))):
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            pos.append(tuple(c + r * (math.cos(a) * u + math.sin(a) * v)))
            uv.append((i / seg * 2 * math.pi * r / TILE_W,
                       j * ln / TILE_H))
    for i in range(seg):
        idx += (i, i + 1, i + seg + 1, i + 1, i + seg + 2, i + seg + 1)
    return np.asarray(pos), np.asarray(uv), np.asarray(idx, np.uint32)


def _ellipsoid_part(center, radii, seg=10, rings=7):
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


def _place(items, matrix):
    out = []
    for it in items:
        out.append(Item(it.mesh, it.material, matrix @ it.matrix,
                        highlight=it.highlight, cast_shadow=it.cast_shadow,
                        transparent=it.transparent, clip=it.clip,
                        depth_write=it.depth_write, outline=it.outline,
                        write_gbuffer=it.write_gbuffer, name=it.name))
    return out


def _blob_shadow(rx, rz, opacity=0.38):
    name = "arch4_blob"
    if name not in _TEX_CACHE:
        size = 128
        yy, xx = np.mgrid[0:size, 0:size]
        d = np.sqrt(((xx - size / 2) / (size / 2)) ** 2
                    + ((yy - size / 2) / (size / 2)) ** 2)
        img = np.zeros((size, size, 4), np.uint8)
        img[..., 3] = (np.clip(1 - d, 0, 1) ** 1.7 * 255).astype(np.uint8)
        _TEX_CACHE[name] = _tex(name, img, wrap="clamp")
    mat = Material(color="#1a140e", roughness=1.0, alpha=opacity,
                   alpha_mode=ALPHA_BLEND, texture=_TEX_CACHE[name],
                   name="arch4_blob")
    pos = [(-rx, 0, -rz), (rx, 0, -rz), (rx, 0, rz), (-rx, 0, rz)]
    mesh = _mesh(pos, [(0, 1, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)],
                 [0, 2, 1, 0, 3, 2], "arch4_blob")
    return Item(mesh, mat, T(0, 0.025, 0), cast_shadow=False,
                depth_write=False, name="arch4_blob_shadow")


# ---------------------------------------------------------------------- arch
def arched_opening(w=1.55, h=2.2, depth=0.42, mats=None, door=True,
                   door_ajar=0.0, seed=5):
    """Arched doorway in local space: opening faces +Z, sill at y=0,
    centred x=0. Jambs + individual voussoir wedges (alternating tones),
    keystone, dark recess, optional plank double door with iron studs and
    ring handles (door_ajar 0..1 opens the right leaf). Returns items.
    mats: optional dict overriding adobe/wood/dark/iron materials."""
    mats = mats or {}
    m_adobe = mats.get("adobe", adobe_material(seed=seed))
    m_adobe2 = mats.get("adobe2",
                        adobe_material(seed=seed, tint="#e3d3b8"))
    m_wood = mats.get("wood", wood_material())
    m_dark = mats.get("dark", Material(color="#2e2118", roughness=1.0,
                                       name="arch4_recess"))
    m_iron = mats.get("iron", Material(color="#3a3a40", roughness=0.55,
                                       metallic=0.75, name="arch4_iron"))
    items = []
    jamb_w = 0.24
    for sgn in (-1, 1):
        items.append(Item(
            _grid_box(jamb_w, h, depth, 2, 8, 2, jitter=0.006,
                      chamfer=0.03, seed=seed + sgn, name="arch4_jamb"),
            m_adobe, T(sgn * (w / 2 + jamb_w / 2 - 0.02), h / 2, 0),
            name="arch4_jamb"))
    # Voussoirs: wedge stones around the semicircular arch.
    n_v = 11
    r_in = w / 2
    for i in range(n_v):
        a = math.pi * (i + 0.5) / n_v
        keystone = (i == n_v // 2)
        stone_w = 2 * math.pi * (r_in + 0.14) / (2 * n_v) * 0.92
        stone_h = 0.34 if keystone else 0.28
        mesh = _grid_box(stone_w, stone_h, depth, 2, 2, 1, jitter=0.005,
                         chamfer=0.025, seed=seed + i, name="arch4_voussoir")
        cx = math.cos(a) * (r_in + stone_h / 2 - 0.02)
        cy = h + math.sin(a) * (r_in + stone_h / 2 - 0.02)
        items.append(Item(mesh, m_adobe2 if i % 2 else m_adobe,
                          T(cx, cy, 0) @ RZ(a - math.pi / 2),
                          name="arch4_keystone" if keystone
                          else "arch4_voussoir"))
    # Recess back + tunnel sides (dark interior behind the arch).
    items.append(Item(_merge_parts([_box_part(w + 0.3, h + w / 2, 0.1)],
                                   "arch4_recess"),
                      m_dark, T(0, (h + w / 2) / 2, -depth - 0.18),
                      name="arch4_recess"))
    if door:
        leaf_w = w / 2 - 0.015
        for sgn in (-1, 1):
            # Plank leaf with arch-following top (local origin at sill
            # centre of the leaf): each plank height follows the arch
            # curve so corners never poke through the voussoirs.
            parts = []
            for k in range(3):
                cx_local = (k - 1) * leaf_w / 3
                cx_open = sgn * leaf_w / 2 + cx_local
                top = h + math.sqrt(max((w / 2) ** 2 - cx_open ** 2, 0.0)) \
                    - 0.04
                part = _box_part(leaf_w / 3 - 0.008, top, 0.055,
                                 uv_tile=False)
                off = np.array([cx_local, top / 2, 0])
                parts.append((part[0] + off,
                              part[1] * np.array([0.34, top / 1.8]),
                              part[2]))
            for by in (h * 0.28, h * 0.78):
                part = _box_part(leaf_w - 0.04, 0.16, 0.03, uv_tile=False)
                parts.append((part[0] + np.array([0, by, 0.045]),
                              part[1], part[2]))
            leaf = _merge_parts(parts, "arch4_door_leaf")
            hinge_x = sgn * w / 2
            open_a = -sgn * door_ajar * 0.85 if sgn > 0 else 0.0
            m = T(hinge_x, 0.02, -depth * 0.45) \
                @ RY(open_a) @ T(-sgn * leaf_w / 2, 0, 0)
            items.append(Item(leaf, m_wood, m, name="arch4_door"))
            # Iron studs + ring handle follow the leaf matrix.
            stud_parts = []
            for sx in (-0.32, 0.0, 0.32):
                for sy in (0.35, 0.85, 1.35, 1.85):
                    if sy > h + 0.2:
                        continue
                    stud_parts.append(_ellipsoid_part(
                        (sx * leaf_w, sy, 0.055),
                        (0.022, 0.022, 0.016), seg=7, rings=5))
            ring_c = np.array([-sgn * leaf_w * 0.36, h * 0.52, 0.10])
            for k in range(10):
                a0 = k / 10 * 2 * math.pi
                a1 = (k + 1) / 10 * 2 * math.pi
                stud_parts.append(_tube_part(
                    ring_c + np.array([0.075 * math.cos(a0),
                                       0.075 * math.sin(a0), 0]),
                    ring_c + np.array([0.075 * math.cos(a1),
                                       0.075 * math.sin(a1), 0]),
                    0.011, seg=5))
            items.append(Item(_merge_parts(stud_parts, "arch4_door_iron"),
                              m_iron, m, name="arch4_door_iron"))
    # Threshold step.
    items.append(Item(
        _grid_box(w + 0.7, 0.16, depth + 0.55, 5, 1, 2, jitter=0.006,
                  chamfer=0.04, seed=seed, name="arch4_threshold"),
        stone_material(), T(0, 0.08, depth * 0.35), name="arch4_threshold"))
    return items


# ------------------------------------------------------------------ yakhchal
# Dome profile (radius, y): cylindrical drum, shoulder, pointed-ish cone
# dome — the classic yakhchal silhouette (cf. Meybod). Smoother than the
# V12 13-point profile; radial noise breaks the perfect lathe.
YK_PROFILE = [(5.72, 0.0), (5.68, 0.8), (5.62, 1.8), (5.55, 2.8),
              (5.44, 3.7), (5.26, 4.5), (4.98, 5.3), (4.58, 6.05),
              (4.08, 6.75), (3.50, 7.38), (2.86, 7.95), (2.18, 8.45),
              (1.50, 8.88), (0.86, 9.22), (0.34, 9.46), (0.10, 9.60)]


def _buttress_mesh(seed=4):
    """Tapered buttress: wide base, sloped weathering top, chamfered.
    Local: base at y=0, depth along +Z (outward), width X."""
    # Cross-section (z, y) extruded across width with slight taper.
    section = [(-0.55, 0.0), (0.62, 0.0), (0.55, 2.55), (0.18, 3.30),
               (-0.42, 3.42)]
    widths = [0.62, 0.58, 0.50, 0.44, 0.44]     # half-width per section pt
    pos, uv, idx = [], [], []
    for sgn in (-1, 1):
        for (z, y), hw in zip(section, widths):
            pos.append((sgn * hw, y, z))
            uv.append(((z + 0.6) / TILE_W, y / TILE_H))
    n = len(section)
    # Skin strips between the two side profiles (bottom, front, slope,
    # back) + end caps. Winding checked by the module self-test.
    for i in range(n - 1):
        a, b = i, i + 1
        c, d = i + n, i + n + 1
        idx += (a, c, b, b, c, d)
    for base, flip in ((0, False), (n, True)):
        for i in range(1, n - 1):
            idx += (base, base + i + 1, base + i) if flip \
                else (base, base + i, base + i + 1)
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, "arch4_buttress")


def yakhchal_v4(center=(0, 0, -9), clip=None, interior=False, seed=5,
                door_ajar=0.35, blob=True):
    """Procedural yakhchal: small-course adobe dome (true 0.28x0.09 m
    bricks), string courses, 10 tapered buttresses, voussoir arched door
    (facing +Z), 8 vents, stone plinth + apron, finial. clip=(nx,ny,nz,w)
    cutaway plane applied to shell parts only (renderer discards
    dot(n,world)+w<0). interior=True adds inner shell, ice pit with
    stacked ice blocks + straw layers, roof beams, ladder, storage jars —
    for cutaway shots; pair with clip. Returns list[Item]."""
    cx, cy, cz = center
    m_adobe = adobe_material(seed=seed, double_sided=True)
    m_adobe_dark = adobe_material(seed=seed, tint="#d8c6a4",
                                  weathering=0.85, double_sided=True)
    m_plaster = plaster_material(seed=seed + 2)
    m_stone = stone_material()
    m_dark = Material(color="#2e2118", roughness=1.0, name="arch4_recess")
    items = []
    dome = Item(_lathe(YK_PROFILE, seg=72, name="arch4_dome",
                       radial_noise=0.035, seed=seed),
                m_adobe, T(cx, cy, cz), clip=clip, name="arch4_dome")
    items.append(dome)
    # Plastered shoulder band (many yakhchals are mud-plastered up top).
    band_profile = [(r + 0.015, y) for r, y in YK_PROFILE[6:12]]
    items.append(Item(_lathe(band_profile, seg=72, name="arch4_dome_band",
                             radial_noise=0.02, seed=seed + 1),
                      m_plaster, T(cx, cy, cz), clip=clip,
                      name="arch4_dome_band"))
    # String courses.
    for (r, y, hh) in [(5.60, 2.78, 0.20), (5.12, 4.92, 0.15),
                       (3.98, 6.86, 0.13), (2.30, 8.36, 0.11)]:
        prof = [(r, y), (r + 0.07, y + hh / 2), (r, y + hh)]
        items.append(Item(_lathe(prof, seg=72, name="arch4_course"),
                          m_adobe_dark, T(cx, cy, cz), clip=clip,
                          name="arch4_course"))
    # Buttresses (skip the door sector at +Z).
    butt = _buttress_mesh(seed)
    for k in range(10):
        a = k * 2 * math.pi / 10 + math.pi / 2 + 0.314
        if abs((a - math.pi / 2 + math.pi) % (2 * math.pi) - math.pi) < 0.45:
            continue
        x, z = cx + 5.55 * math.cos(a), cz + 5.55 * math.sin(a)
        items.append(Item(butt, m_adobe_dark,
                          T(x, cy, z) @ RY(-a + math.pi / 2),
                          clip=clip, name="arch4_buttress"))
    # Plinth + apron.
    items.append(Item(_lathe([(6.15, 0.0), (6.15, 0.42), (5.85, 0.55)],
                             seg=72, name="arch4_plinth"),
                      m_stone, T(cx, cy, cz), clip=clip,
                      name="arch4_plinth"))
    apron = _lathe([(8.6, 0.015), (6.15, 0.05)], seg=64,
                   name="arch4_apron")
    items.append(Item(apron, m_stone, T(cx, cy, cz), cast_shadow=False,
                      name="arch4_apron"))
    # Door on +Z face.
    door_items = arched_opening(1.55, 2.2, 0.46,
                                mats={"adobe": m_adobe_dark,
                                      "adobe2": m_adobe},
                                door_ajar=door_ajar, seed=seed)
    items += _place(door_items, T(cx, cy + 0.42, cz + 5.48))
    if clip is not None:
        for it in items[-len(door_items):]:
            if it.name != "arch4_threshold":
                it.clip = clip
    # Vents: small arched niches high on the dome, tilted to the surface.
    # Merged 2 items per vent (frame + dark inset), not a full doorway.
    for k in range(8):
        a = k * math.pi / 4 + 0.39
        r, y = 4.42, 6.18
        x, z = cx + r * math.cos(a), cz + r * math.sin(a)
        frame_parts = []
        for sgn in (-1, 1):
            part = _box_part(0.11, 0.52, 0.14)
            frame_parts.append((part[0] + np.array([sgn * 0.235, 0.26, 0]),
                                part[1], part[2]))
        for i in range(7):
            va = math.pi * (i + 0.5) / 7
            part = _box_part(0.17, 0.15, 0.14)
            rot = RZ(va - math.pi / 2)[:3, :3]
            centre = np.array([math.cos(va) * 0.235,
                               0.52 + math.sin(va) * 0.235, 0])
            frame_parts.append(((rot @ part[0].T).T + centre,
                                part[1], part[2]))
        inset = _box_part(0.38, 0.78, 0.06)
        m = T(x, cy + y, z) @ RY(-a + math.pi / 2) @ RX(-0.52)
        vent_items = [
            Item(_merge_parts(frame_parts, "arch4_vent_frame"),
                 m_adobe_dark, m, clip=clip, name="arch4_vent"),
            Item(_merge_parts([(inset[0] + np.array([0, 0.36, -0.05]),
                                inset[1], inset[2])], "arch4_vent_dark"),
                 m_dark, m, clip=clip, name="arch4_vent_dark"),
        ]
        items += vent_items
    # Finial.
    items.append(Item(_lathe([(0.20, 0), (0.13, 0.16), (0.05, 0.38),
                              (0.015, 0.52)], seg=16, name="arch4_finial"),
                      m_adobe_dark, T(cx, cy + 9.52, cz), clip=clip,
                      name="arch4_finial"))
    if blob:
        items.append(_place([_blob_shadow(7.8, 7.8, 0.38)],
                            T(cx, cy, cz))[0])
    if interior:
        items += _yakhchal_interior(center, seed, clip=clip)
    return items


def _yakhchal_interior(center, seed=5, clip=None):
    """Cutaway interior: inner shell (flipped lathe, dark plaster), sunken
    ice pit with stacked blocks + straw insulation, roof beams, ladder,
    rope + hook, storage jars. Not clipped (contents stay visible)."""
    cx, cy, cz = center
    items = []
    inner_profile = [(max(r - 0.55, 0.08), y) for r, y in YK_PROFILE]
    m_inner = plaster_material(seed=seed + 4, tint="#8a7458",
                               double_sided=True)
    items.append(Item(_lathe(inner_profile, seg=56, name="arch4_inner",
                             flip=True),
                      m_inner, T(cx, cy, cz), cast_shadow=False,
                      clip=clip, name="arch4_inner_shell"))
    # Soil section + pit.
    m_soil = Material(color="#6e5136", roughness=1.0, bump_strength=0.7,
                      name="arch4_soil")
    items.append(Item(_grid_box(9.4, 2.0, 9.4, 6, 2, 6, jitter=0.03,
                                chamfer=0.1, seed=seed, name="arch4_soil"),
                      m_soil, T(cx, cy - 1.02, cz), cast_shadow=False,
                      clip=clip, name="arch4_soil_section"))
    items.append(Item(_lathe([(3.55, -1.95), (3.55, 0.25)], seg=48,
                             name="arch4_pit_wall", flip=True),
                      adobe_material(seed=seed, double_sided=True),
                      T(cx, cy, cz), cast_shadow=False,
                      clip=clip, name="arch4_ice_pit_wall"))
    items.append(Item(_lathe([(0.05, -1.95), (3.55, -1.95)], seg=48,
                             name="arch4_pit_floor"),
                      stone_material(), T(cx, cy, cz), cast_shadow=False,
                      name="arch4_ice_pit_floor"))
    # Stacked ice with straw layers (ice_water_v4 blocks).
    try:
        from ice_water_v4 import ice_block_v4
    except Exception:
        ice_block_v4 = None
    m_straw = straw_material()
    rng = np.random.default_rng(seed + 60)
    n = 0
    for layer in range(4):
        y = cy - 1.68 + layer * 0.50
        for gx in (-2.05, -0.70, 0.68, 2.02):
            for gz in (-1.45, -0.15, 1.18):
                if math.hypot(gx, gz) > 2.75:
                    continue
                jitter_yaw = rng.uniform(-0.05, 0.05)
                if ice_block_v4 is not None:
                    block = ice_block_v4(1.05, 0.44, 0.92, seed=n + 2,
                                         bubbles=0, detail="simple")
                    items += _place(block, T(cx + gx, y, cz + gz)
                                    @ RY(jitter_yaw))
                items.append(Item(
                    _grid_box(1.14, 0.09, 1.0, 4, 1, 4, jitter=0.02,
                              chamfer=0.04, seed=n, name="arch4_straw"),
                    m_straw, T(cx + gx, y - 0.27, cz + gz) @ RY(jitter_yaw),
                    cast_shadow=False, name="arch4_straw_layer"))
                n += 1
    # Roof beams across the chamber + central post.
    m_wood = wood_material()
    beam_parts = []
    for i, bz in enumerate((-2.6, -1.3, 0.0, 1.3, 2.6)):
        y = cy + 5.6 - abs(bz) * 0.35
        beam_parts.append(_tube_part((cx - 4.4, y, cz + bz),
                                     (cx + 4.4, y, cz + bz), 0.11,
                                     seg=9))
    beam_parts.append(_tube_part((cx, cy - 1.9, cz), (cx, cy + 5.6, cz),
                                 0.16, 0.13, seg=10))
    items.append(Item(_merge_parts(beam_parts, "arch4_beams"), m_wood,
                      np.eye(4), clip=clip, name="arch4_beams"))
    # Rope + hook hanging from centre beam.
    m_rope = Material(color="#a8895e", roughness=1.0, name="arch4_rope")
    rope_parts = [_tube_part((cx, cy + 5.55, cz), (cx, cy + 2.6, cz),
                             0.022, seg=6)]
    for k in range(8):
        a0 = k / 8 * math.pi
        a1 = (k + 1) / 8 * math.pi
        rope_parts.append(_tube_part(
            (cx + 0.14 * math.cos(a0), cy + 2.6 - 0.14 * math.sin(a0), cz),
            (cx + 0.14 * math.cos(a1), cy + 2.6 - 0.14 * math.sin(a1), cz),
            0.018, seg=5))
    items.append(Item(_merge_parts(rope_parts, "arch4_rope"), m_rope,
                      np.eye(4), cast_shadow=False, name="arch4_rope_hook"))
    # Ladder down into the pit.
    ladder_parts = []
    lx, lz = cx + 3.1, cz + 0.9
    for sgn in (-1, 1):
        ladder_parts.append(_tube_part(
            (lx, cy + 0.3, lz + sgn * 0.24),
            (lx - 0.85, cy - 1.85, lz + sgn * 0.24), 0.035, seg=7))
    for k in range(7):
        f = k / 6
        px = lx - 0.85 * f
        py = cy + 0.3 - 2.15 * f
        ladder_parts.append(_tube_part((px, py, lz - 0.24),
                                       (px, py, lz + 0.24), 0.026, seg=6))
    items.append(Item(_merge_parts(ladder_parts, "arch4_ladder"), m_wood,
                      np.eye(4), name="arch4_ladder"))
    # Storage jars against the wall (lathe amphora profile).
    jar_profile = [(0.02, 0), (0.20, 0.02), (0.34, 0.22), (0.40, 0.52),
                   (0.34, 0.82), (0.18, 1.02), (0.15, 1.14), (0.20, 1.22)]
    m_clay = Material(color="#a9744f", roughness=0.85, bump_strength=0.35,
                      name="arch4_clay")
    for (jx, jz, sc) in [(-4.3, 1.8, 1.0), (-4.55, 0.9, 0.8),
                         (4.35, -1.6, 0.9)]:
        items.append(Item(_lathe(jar_profile, seg=24, name="arch4_jar"),
                          m_clay, T(cx + jx, cy + 0.02, cz + jz) @ S(sc),
                          name="arch4_storage_jar"))
    return items


# ------------------------------------------------------------- Persian house
def _lattice_texture(seed=29, size=256):
    """Wooden lattice screen (mashrabiya-style): diamond grid, alpha MASK."""
    name = f"arch4_lattice_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    step = size // 6
    for k in range(-6, 13):
        dr.line([(k * step, 0), (k * step + size, size)],
                fill=(110, 82, 54, 255), width=7)
        dr.line([(k * step, 0), (k * step - size, size)],
                fill=(96, 70, 46, 255), width=7)
    dr.rectangle([0, 0, size - 1, size - 1], outline=(90, 66, 42, 255),
                 width=10)
    ref = _tex(name, np.asarray(img), wrap="clamp")
    _TEX_CACHE[name] = ref
    return ref


def persian_house(center=(14, 0, -14), yaw=-0.5, w=8.5, d=7.0, h=4.2,
                  windcatcher=True, seed=9, blob=True):
    """Persian mud-brick house: flat roof + parapet, blind-arch niches,
    lattice windows, arched door, protruding roof-beam ends, decorative
    brick band, and a badgir windcatcher tower with four-sided openings
    and divider fins. Front faces local +Z before yaw. Background/
    midground detail (not hero close-up). Returns list[Item]."""
    cx, cy, cz = center
    m_adobe = adobe_material(seed=seed, weathering=0.5)
    m_plaster = plaster_material(seed=seed + 1)
    m_wood = wood_material()
    m_dark = Material(color="#2e2118", roughness=1.0, name="arch4_recess")
    m_lattice = Material(color="#ffffff", roughness=0.95,
                         texture=_lattice_texture(seed),
                         alpha_mode=ALPHA_MASK, alpha_test=0.45,
                         double_sided=True, name="arch4_lattice")
    items = []
    # Main block + plinth + parapet.
    items.append(Item(_grid_box(w, h, d, 10, 6, 8, jitter=0.015,
                                chamfer=0.06, seed=seed, name="arch4_house"),
                      m_adobe, T(0, h / 2, 0), name="arch4_house"))
    items.append(Item(_grid_box(w + 0.5, 0.5, d + 0.5, 8, 1, 6,
                                jitter=0.01, chamfer=0.05, seed=seed,
                                name="arch4_house_plinth"),
                      stone_material(), T(0, 0.25, 0),
                      name="arch4_house_plinth"))
    parapet_h = 0.55
    for (pw, pd, px, pz) in [(w + 0.24, 0.24, 0, d / 2),
                             (w + 0.24, 0.24, 0, -d / 2),
                             (0.24, d + 0.24, w / 2, 0),
                             (0.24, d + 0.24, -w / 2, 0)]:
        items.append(Item(_grid_box(pw, parapet_h, pd, 8, 1, 1,
                                    jitter=0.008, chamfer=0.04,
                                    seed=seed, name="arch4_parapet"),
                          m_plaster, T(px, h + parapet_h / 2, pz),
                          name="arch4_parapet"))
    # Roof slab (slightly domed mud roof read via plaster + beam ends).
    items.append(Item(_grid_box(w - 0.2, 0.22, d - 0.2, 8, 1, 6,
                                jitter=0.02, chamfer=0.08, seed=seed,
                                name="arch4_roof"),
                      m_plaster, T(0, h + 0.08, 0), name="arch4_roof"))
    beam_parts = []
    for bx in np.linspace(-w / 2 + 0.6, w / 2 - 0.6, 9):
        beam_parts.append(_tube_part((bx, h - 0.28, d / 2 - 0.4),
                                     (bx, h - 0.28, d / 2 + 0.42),
                                     0.075, seg=8))
    items.append(Item(_merge_parts(beam_parts, "arch4_beam_ends"), m_wood,
                      np.eye(4), name="arch4_beam_ends"))
    # Decorative brick band under the parapet (front).
    items.append(Item(_grid_box(w + 0.1, 0.42, 0.1, 12, 1, 1,
                                jitter=0.004, chamfer=0.02, seed=seed,
                                name="arch4_band"),
                      adobe_material(seed=seed + 3, tint="#cbb894"),
                      T(0, h - 0.62, d / 2 + 0.03), name="arch4_band"))
    # Door (front, offset left) + blind niches + lattice windows.
    door = arched_opening(1.25, 2.05, 0.34,
                          mats={"adobe": m_adobe, "adobe2": m_plaster},
                          door_ajar=0.15, seed=seed)
    items += _place(door, T(-w * 0.26, 0.42, d / 2 + 0.02))
    for nx in (w * 0.08, w * 0.34):
        niche = arched_opening(0.85, 1.55, 0.16,
                               mats={"adobe": m_plaster, "adobe2": m_adobe},
                               door=False, seed=seed + 2)
        niche = [it for it in niche if it.name != "arch4_threshold"]
        items += _place(niche, T(nx, 1.15, d / 2 + 0.02))
        # Lattice screen inside the niche.
        screen = _merge_parts([_box_part(0.78, 1.85, 0.04, uv_tile=False)],
                              "arch4_lattice")
        items.append(Item(screen, m_lattice,
                          T(nx, 1.15 + 0.92, d / 2 + 0.10),
                          name="arch4_lattice_window"))
    # Side window (small, high).
    side = arched_opening(0.6, 0.9, 0.14,
                          mats={"adobe": m_plaster, "adobe2": m_adobe},
                          door=False, seed=seed + 4)
    side = [it for it in side if it.name != "arch4_threshold"]
    items += _place(side, T(w / 2 + 0.02, 2.3, -0.8) @ RY(math.pi / 2))
    if windcatcher:
        items += _windcatcher(w * 0.24, h + 0.15, -d * 0.18, seed,
                              m_adobe, m_plaster, m_dark)
    if blob:
        items.append(_place([_blob_shadow(w * 0.72, d * 0.72, 0.34)],
                            T(0, 0, 0))[0])
    return _place(items, T(cx, cy, cz) @ RY(yaw))


def _windcatcher(x, base_y, z, seed, m_adobe, m_plaster, m_dark):
    """Badgir tower: tapered shaft, four-sided louvred openings with
    divider fins near the top, pyramidal cap. Local placement at (x,z),
    base at base_y (roof level)."""
    items = []
    shaft_h = 3.6
    # Tapered shaft via lathe-like square profile: use grid box scaled —
    # build from 4 trapezoid walls merged for a true taper.
    def trapezoid_wall(w0, w1, hh, thick=0.14):
        pos = [(-w0 / 2, 0, 0), (w0 / 2, 0, 0), (w1 / 2, hh, 0),
               (-w1 / 2, hh, 0),
               (-w0 / 2, 0, -thick), (w0 / 2, 0, -thick),
               (w1 / 2, hh, -thick), (-w1 / 2, hh, -thick)]
        uv = [(0, 0), (w0 / TILE_W, 0), (w1 / TILE_W, hh / TILE_H),
              (0, hh / TILE_H)] * 2
        idx = [0, 1, 2, 0, 2, 3,          # outer
               5, 4, 7, 5, 7, 6,          # inner
               4, 0, 3, 4, 3, 7,          # left edge
               1, 5, 6, 1, 6, 2,          # right edge
               3, 2, 6, 3, 6, 7]          # top edge
        return np.asarray(pos, float), np.asarray(uv, float), \
            np.asarray(idx, np.uint32)

    w_base, w_top = 1.7, 1.35
    walls = []
    for k in range(4):
        part = trapezoid_wall(w_base, w_top, shaft_h)
        rot = RY(k * math.pi / 2)[:3, :3]
        pos = (rot @ (part[0] + np.array([0, 0, w_base / 2])).T).T
        walls.append((pos, part[1], part[2]))
    items.append(Item(_merge_parts(walls, "arch4_badgir_shaft"), m_adobe,
                      T(x, base_y, z), name="arch4_badgir_shaft"))
    # Opening band: dark recess box + vertical divider fins on 4 sides.
    open_y = base_y + shaft_h - 1.05
    items.append(Item(_grid_box(w_top - 0.06, 0.95, w_top - 0.06, 3, 3, 3,
                                jitter=0.0, chamfer=0.02, seed=seed,
                                name="arch4_badgir_dark"),
                      m_dark, T(x, open_y + 0.48, z),
                      name="arch4_badgir_opening"))
    fin_parts = []
    for k in range(4):
        rot = RY(k * math.pi / 2)[:3, :3]
        for fx in (-w_top / 6, w_top / 6):
            part = _box_part(0.09, 0.98, 0.16)
            pos = (rot @ (part[0] + np.array([fx, 0, w_top / 2 - 0.02])).T).T
            fin_parts.append((pos, part[1], part[2]))
        # Sill + lintel strips.
        for fy in (-0.52, 0.52):
            part = _box_part(w_top + 0.12, 0.13, 0.2)
            pos = (rot @ (part[0] + np.array([0, fy, w_top / 2 - 0.02])).T).T
            fin_parts.append((pos, part[1], part[2]))
    items.append(Item(_merge_parts(fin_parts, "arch4_badgir_fins"),
                      m_plaster, T(x, open_y + 0.48, z),
                      name="arch4_badgir_fins"))
    # Pyramidal cap.
    cap_profile = [(0.98, 0), (0.86, 0.14), (0.30, 0.62), (0.05, 0.78)]
    items.append(Item(_lathe(cap_profile, seg=4, name="arch4_badgir_cap"),
                      m_plaster,
                      T(x, base_y + shaft_h + 0.02, z) @ RY(math.pi / 4),
                      name="arch4_badgir_cap"))
    return items


def village_wall(length=12.0, h=2.1, seed=15, matrix=None):
    """Mud-brick courtyard wall with coping and a small arched gate.
    Local: runs along X, gate at centre facing +Z."""
    m_adobe = adobe_material(seed=seed, weathering=0.7)
    items = []
    for sgn in (-1, 1):
        seg_len = length / 2 - 0.85
        items.append(Item(
            _grid_box(seg_len, h, 0.42, 10, 5, 1, jitter=0.014,
                      chamfer=0.05, seed=seed + sgn, name="arch4_wall"),
            m_adobe, T(sgn * (0.85 + seg_len / 2), h / 2, 0),
            name="arch4_wall"))
        items.append(Item(
            _grid_box(seg_len + 0.1, 0.16, 0.56, 10, 1, 1, jitter=0.008,
                      chamfer=0.05, seed=seed, name="arch4_wall_coping"),
            plaster_material(seed=seed),
            T(sgn * (0.85 + seg_len / 2), h + 0.08, 0),
            name="arch4_wall_coping"))
    gate = arched_opening(1.3, 1.85, 0.4, mats={"adobe": m_adobe},
                          door_ajar=0.5, seed=seed)
    items += gate
    items.append(Item(_grid_box(2.6, 0.5, 0.5, 4, 1, 1, jitter=0.01,
                                chamfer=0.05, seed=seed,
                                name="arch4_gate_top"),
                      m_adobe, T(0, h + 0.18, 0), name="arch4_gate_top"))
    if matrix is not None:
        items = _place(items, matrix)
    return items


def item_stats(items):
    return len(items), sum(it.mesh.tri_count for it in items)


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
            assert it.mesh.tri_count > 0, (label, it.name)
        return item_stats(items)

    # Brick scale: tile holds 12x20 bricks of 0.28x0.09 m.
    assert abs(TILE_W / 12 - BRICK_L) < 1e-9
    assert abs(TILE_H / 20 - BRICK_H) < 1e-9
    albedo, normal, ao = _adobe_textures(7)
    tex_hash = hashlib.sha256(np.asarray(albedo.array).tobytes()) \
        .hexdigest()[:12]
    assert albedo.array.shape == (512, 512, 4)
    # Mortar joints darker in AO than brick faces.
    ao_r = np.asarray(ao.array)[..., 0].astype(float)
    assert ao_r.min() < 190 and ao_r.max() > 240

    # Lathe UV: v spans arc/TILE_H (course scale), u integer tiles.
    dome_mesh = _lathe(YK_PROFILE, seg=72, name="t")
    uv = np.asarray(dome_mesh.uv, float)
    assert abs(uv[:, 0].max() - round(uv[:, 0].max())) < 1e-6
    assert 5.5 < uv[:, 1].max() < 7.2, uv[:, 1].max()   # ~12 m arc / 1.8
    # Dome normals point outward (radial dot).
    pos = np.asarray(dome_mesh.pos, float)
    norm = np.asarray(dome_mesh.norm, float)
    radial = pos.copy(); radial[:, 1] = 0
    dots = np.einsum("ij,ij->i", norm, radial)
    assert (dots > -0.02).mean() > 0.95, "dome normals inward"

    # Buttress normals: front face (+Z) and slope face point outward/up.
    butt = _buttress_mesh()
    bp = np.asarray(butt.pos, float)
    bn = np.asarray(butt.norm, float)
    front = bp[:, 2] > 0.45
    assert bn[front, 2].mean() > 0.3, bn[front].mean(axis=0)

    # Arch: voussoirs present, door leaves below arch curve.
    arch = arched_opening(door_ajar=0.4)
    check(arch, "arch")
    names = [it.name for it in arch]
    assert names.count("arch4_voussoir") == 10
    assert "arch4_keystone" in names and "arch4_door" in names

    # Yakhchal exterior + interior + clip.
    yk = yakhchal_v4(center=(0, 0, -9))
    stats_yk = check(yk, "yakhchal")
    assert sum(1 for it in yk if it.name == "arch4_buttress") == 8  # 10 slots, 2 skipped at door
    yk_in = yakhchal_v4(center=(0, 0, -9), interior=True,
                        clip=(1, 0, 0, 0.0))
    stats_in = check(yk_in, "yakhchal_interior")
    in_names = [it.name for it in yk_in]
    assert "arch4_ice_pit_wall" in in_names
    assert in_names.count("arch4_straw_layer") >= 20
    assert any(n.startswith("ice4_block") for n in in_names), \
        "interior ice blocks missing (ice_water_v4 import?)"
    dome_item = [it for it in yk_in if it.name == "arch4_dome"][0]
    assert dome_item.clip == (1, 0, 0, 0.0)
    pit = [it for it in yk_in if it.name == "arch4_ice_pit_wall"][0]
    assert pit.clip is None, "interior contents must not be clipped"

    # House + wall.
    house = persian_house()
    stats_house = check(house, "house")
    h_names = [it.name for it in house]
    assert "arch4_badgir_shaft" in h_names
    assert "arch4_lattice_window" in h_names
    wall = village_wall(matrix=T(-8, 0, 6) @ RY(0.4))
    check(wall, "wall")
    print(f"architecture_v4 self-test OK: adobe_tex_hash={tex_hash} "
          f"yakhchal={stats_yk} yakhchal_interior={stats_in} "
          f"house={stats_house}")


if __name__ == "__main__":
    _self_test()
