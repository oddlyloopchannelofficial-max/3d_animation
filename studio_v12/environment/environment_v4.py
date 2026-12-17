"""Environment V4 (V13 hero correction) — natural desert environment builders.

Replaces the V12 Test-06 environment that FAILED inspection (cone mountains
from capability_tests.mountain(), dune arches, cartoon GLB palm). Everything
here is procedural, deterministic (seeded), numpy/PIL only, and returns
renderer_v3 Item / InstancedItem / Material objects. No GL context is created
and nothing is rendered by this module; the coordinator owns renders.

Import (coordinator):
    import sys
    sys.path += ["<studio>/renderer", "<studio>/environment"]
    from environment_v4 import (desert_environment, mountain_range,
        mountain_ridge, dune_field, terrain, path_ribbon, palm_tree,
        palm_grove, rock_scatter, vegetation_scatter, haze_material,
        apply_haze, fog_density_for_visibility)

Conventions (identical to quality_control/capability_tests.py so its
place()/asset_bounds() helpers work on these items unchanged):
  * Matrices are 4x4 float64, column-vector convention, Y up, metres.
  * T/RX/RY/RZ/S below are byte-compatible re-implementations (this module
    deliberately does NOT import capability_tests: no circular import, and
    capability_tests stays read-only).
  * Item.name is prefixed "env4_" so scene audits can tell V4 from V12.

Renderer facts this design is built around (renderer_v3.py, read 2026-12-17):
  * MeshV3 has NO vertex-colour attribute. Slope/height colouring is therefore
    BAKED into a dedicated albedo texture addressed by non-tiling UVs
    (mountain ridges), while tiling detail (sand grain, ripples) rides on
    separate meshes/materials with world-scale UVs.
  * Fog is exponential-squared on distance plus a fixed height-haze term and
    sun inscatter (fragment shader). haze_material()/apply_haze() only tune
    material colour / Environment fields to cooperate with that shader;
    they cannot change its shape.
  * Alpha MASK + alpha_test gives cutout cards with alpha-tested shadows;
    used for palm fronds, grass and shrubs (double_sided=True).
  * Normal maps use the cotangent frame; generated maps follow the OpenGL
    (+Y / green-up) convention, same as the library GLB normal maps. If a
    preview shows relief inverted, flip G in _normal_from_height (one line).

Anti-repetition measures: multi-octave value-noise fBm everywhere (never a
single sine), meandering crests, per-instance rotation/scale/seed variation,
3 rock variants, 3 frond tone groups, baked non-tiling mountain colour.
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

from renderer_v3 import (ALPHA_BLEND, ALPHA_MASK, InstancedItem, Item,  # noqa: E402
                         Material, MeshV3, TextureRef, hex_color)

__all__ = [
    "T", "RX", "RY", "RZ", "S", "fbm2", "ridged_fbm2",
    "sand_material", "rock_material", "mountain_ridge", "mountain_range",
    "dune_field", "terrain", "path_ribbon", "palm_tree", "palm_grove",
    "rock_scatter", "vegetation_scatter", "haze_material", "apply_haze",
    "fog_density_for_visibility", "desert_environment", "item_stats",
]

# --------------------------------------------------------------------- math
# Identical formulas to capability_tests.T/RX/RY/RZ/S (verified by eye against
# that file); duplicated to avoid a circular import.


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
    # Supports reversed edges (a > b) for falloff masks.
    denom = (b - a) if abs(b - a) > 1e-12 else 1e-12
    f = _clamp01((x - a) / denom)
    return f * f * (3 - 2 * f)


def _lerp(a, b, f):
    return a + (b - a) * f


def _f1(arr):
    """Scalar from a 1x1 noise result (numpy>=2 rejects float() on it)."""
    return float(np.asarray(arr, dtype=float).ravel()[0])


# --------------------------------------------------------------------- noise
def _hash2(ix, iz, seed):
    """Deterministic integer lattice hash -> [0,1). Vectorised."""
    h = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263
         + int(seed) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float64) / float(0x1000000)


def _value_noise(x, z, seed, period=None):
    """Smooth value noise. period (in lattice cells) makes it tileable."""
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


def fbm2(x, z, seed=0, octaves=5, lacunarity=2.03, gain=0.5, period=None):
    """Fractal value noise in [0,1] (approx). x/z are array-like, same shape.

    period: base lattice period for tileable textures; octave k then uses
    period*2^k cells and the caller must scale coordinates so the tile spans
    exactly `period` base cells. Non-integer lacunarity breaks tiling, so a
    period forces lacunarity=2.
    """
    x = np.asarray(x, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    if period is not None:
        lacunarity = 2.0
    total, amp, norm, freq = 0.0, 1.0, 0.0, 1.0
    for k in range(int(octaves)):
        p = None if period is None else int(period) * (2 ** k)
        total = total + amp * _value_noise(x * freq, z * freq,
                                           seed + k * 101, period=p)
        norm += amp
        amp *= gain
        freq *= lacunarity
    return total / norm


def ridged_fbm2(x, z, seed=0, octaves=5, lacunarity=2.11, gain=0.52):
    """Ridged fBm in [0,1]: sharp crests (1-|2n-1|)^2 per octave, squared
    falloff on later octaves so detail concentrates near crests. This is the
    anti-cone: crests are branching lines, not a radial profile."""
    x = np.asarray(x, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    total, amp, norm, freq = 0.0, 1.0, 0.0, 1.0
    weight = 1.0
    for k in range(int(octaves)):
        n = _value_noise(x * freq, z * freq, seed + k * 131)
        r = 1.0 - np.abs(2.0 * n - 1.0)
        r = r * r * weight
        weight = _clamp01(r * 1.6)
        total = total + amp * r
        norm += amp
        amp *= gain
        freq *= lacunarity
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
    """Height (float array, row0 = top = v=1) -> tangent-space normal map.
    OpenGL convention: G points toward +v (up in the image)."""
    h = np.asarray(height, dtype=np.float64)
    if tileable:
        dx = np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
        dy = np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
    else:
        dx = np.gradient(h, axis=1) * 2.0
        dy = np.gradient(h, axis=0) * 2.0
    # dh/dv = -dh/drow, so n = (-dh/du, -dh/dv, 1) = (-dx, +dy, 1)
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / ln, ny / ln, nz / ln], axis=2) * 0.5 + 0.5
    out = np.zeros(h.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb * 255, 0, 255).astype(np.uint8)
    out[..., 3] = 255
    return out


def _grid_uv(size, period):
    """Coordinate grids spanning exactly `period` lattice cells (tileable)."""
    c = (np.arange(size) + 0.5) / size * period
    return np.meshgrid(c, c)


def _sand_textures(seed=4, size=512):
    """Tileable sand: multi-scale tone patches + wind ripples + grain.
    Returns (albedo_ref, normal_ref). One tile = 6 m at the repeat used by
    sand_material(); ripple wavelength ~0.35 m."""
    name = f"env4_sand_{seed}_{size}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 8
    gx, gz = _grid_uv(size, period)
    patch = fbm2(gx, gz, seed=seed, octaves=5, period=period)
    fine = fbm2(gx * 4, gz * 4, seed=seed + 7, octaves=3, period=period * 4)
    # Wind ripples: sine whose phase is warped by noise so crests wander and
    # merge instead of forming a corduroy pattern. 17 cycles/tile = tileable.
    warp = (fbm2(gx * 2, gz * 2, seed=seed + 13, octaves=3,
                 period=period * 2) - 0.5) * 2.4
    ripple = np.sin((gx / period * 17 + warp * 0.35
                     + gz / period * 2) * 2 * math.pi)
    ripple = np.sign(ripple) * np.abs(ripple) ** 0.7   # sharper crests
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (size, size))
    grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1)) / 3.0
    base = np.array([216.0, 188.0, 142.0])          # warm desert sand (sRGB)
    tone = 0.90 + 0.20 * patch + 0.07 * (fine - 0.5) + 0.045 * ripple
    img = np.zeros((size, size, 4), np.float64)
    img[..., :3] = base[None, None, :] * tone[..., None]
    img[..., :3] += grain[..., None] * 5.0
    # Sparse darker pebble / shell flecks.
    fleck = _hash2(np.arange(size)[None, :].repeat(size, 0) // 3,
                   np.arange(size)[:, None].repeat(size, 1) // 3, seed + 21)
    img[..., :3] *= np.where(fleck > 0.985, 0.72, 1.0)[..., None]
    img[..., 3] = 255
    height = ripple * 0.55 + (fine - 0.5) * 0.5 + grain * 0.12
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 0.55)))
    _TEX_CACHE[name] = pair
    return pair


def sand_material(seed=4, tile_m=6.0, tint="#ffffff"):
    """Tiling sand. Mesh UVs must be in metres (terrain/dunes do this);
    tex_repeat then converts metres -> tiles."""
    albedo, normal = _sand_textures(seed)
    return Material(color=tint, roughness=1.0, texture=albedo,
                    normal_texture=normal, normal_strength=0.85,
                    tex_repeat=(1.0 / tile_m, 1.0 / tile_m),
                    name="env4_sand")


def _rock_textures(seed=21, size=512):
    """Tileable stratified rock: sedimentary bands warped by noise, fractured
    by ridged-noise cracks, granular detail. (albedo, normal) refs."""
    name = f"env4_rock_{seed}_{size}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 6
    gx, gz = _grid_uv(size, period)
    warp = (fbm2(gx, gz, seed=seed, octaves=4, period=period) - 0.5) * 1.6
    bands = 0.5 + 0.5 * np.sin((gz / period * 9 + warp) * 2 * math.pi)
    bands = bands ** 1.6
    patch = fbm2(gx * 2, gz * 2, seed=seed + 3, octaves=5, period=period * 2)
    crack = ridged_fbm2(gx * 3, gz * 3, seed=seed + 5, octaves=4)
    crack = _smoothstep(0.86, 0.97, crack)          # thin dark fractures
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (size, size))
    lo = np.array([128.0, 104.0, 82.0])             # shadowed strata
    hi = np.array([188.0, 162.0, 128.0])            # sun-bleached strata
    img = np.zeros((size, size, 4), np.float64)
    img[..., :3] = _lerp(lo[None, None, :], hi[None, None, :],
                         (0.35 * bands + 0.65 * patch)[..., None])
    img[..., :3] *= (1.0 - 0.45 * crack)[..., None]
    img[..., :3] += grain[..., None] * 6.0
    img[..., 3] = 255
    height = bands * 0.35 + patch * 0.5 - crack * 0.8 + grain * 0.05
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 0.9)))
    _TEX_CACHE[name] = pair
    return pair


def rock_material(seed=21, tile_m=5.0, tint="#ffffff"):
    """Tiling rock for boulders/buttresses. UVs in metres."""
    albedo, normal = _rock_textures(seed)
    return Material(color=tint, roughness=0.97, texture=albedo,
                    normal_texture=normal, normal_strength=0.9,
                    tex_repeat=(1.0 / tile_m, 1.0 / tile_m),
                    name="env4_rock")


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


def _heightfield_mesh(xs, zs, heights, uv_mode="metres", name="heightfield"):
    """Grid mesh from 1-D xs/zs and 2-D heights[j, i] (j over zs).
    Winding matches capability_tests.displaced_disc (normal +Y)."""
    xs = np.asarray(xs, float); zs = np.asarray(zs, float)
    h = np.asarray(heights, float)
    nx, nz = len(xs), len(zs)
    gx, gz = np.meshgrid(xs, zs)
    pos = np.stack([gx.ravel(), h.ravel(), gz.ravel()], axis=1)
    if uv_mode == "metres":
        uv = np.stack([gx.ravel(), gz.ravel()], axis=1)
    else:                                            # unit square
        uu = np.linspace(0, 1, nx); vv = np.linspace(0, 1, nz)
        gu, gv = np.meshgrid(uu, vv)
        uv = np.stack([gu.ravel(), gv.ravel()], axis=1)
    idx = []
    for j in range(nz - 1):
        row, nxt = j * nx, (j + 1) * nx
        for i in range(nx - 1):
            q, b = row + i, nxt + i
            idx += (q, b, q + 1, q + 1, b, b + 1)
    idx = np.asarray(idx, np.uint32)
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def _merge_parts(parts, name):
    """parts: list of (pos, uv, idx) arrays -> one MeshV3, smooth normals.
    Parts must not share vertices (hard seams stay hard)."""
    pos_l, uv_l, idx_l, base = [], [], [], 0
    for pos, uv, idx in parts:
        pos = np.asarray(pos, float); uv = np.asarray(uv, float)
        idx = np.asarray(idx, np.uint32).reshape(-1)
        pos_l.append(pos); uv_l.append(uv); idx_l.append(idx + base)
        base += len(pos)
    pos = np.vstack(pos_l); uv = np.vstack(uv_l)
    idx = np.concatenate(idx_l)
    return _mesh(pos, _smooth_normals(pos, idx), uv, idx, name)


def _tube_along(points, radii, seg=10, uv_v_scale=1.0, cap_start=False,
                cap_end=False):
    """Tube along a 3-D polyline with per-point radius. Returns part tuple.
    Frames are parallel-transported-ish (fixed up reference, fine for the
    gentle curves used here: trunks, stems, branches)."""
    pts = [np.asarray(p, float) for p in points]
    pos, uv, idx = [], [], []
    dist = 0.0
    for j, c in enumerate(pts):
        if j > 0:
            dist += float(np.linalg.norm(c - pts[j - 1]))
        if j == 0:
            axis = pts[1] - pts[0]
        elif j == len(pts) - 1:
            axis = pts[-1] - pts[-2]
        else:
            axis = pts[j + 1] - pts[j - 1]
        axis = axis / max(np.linalg.norm(axis), 1e-9)
        ref = np.array([0, 1, 0.]) if abs(axis[1]) < 0.9 \
            else np.array([1, 0, 0.])
        u = np.cross(axis, ref); u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            pos.append(tuple(c + radii[j] * (math.cos(a) * u
                                             + math.sin(a) * v)))
            uv.append((i / seg, dist * uv_v_scale))
    ring = seg + 1
    for j in range(len(pts) - 1):
        for i in range(seg):
            q = j * ring + i; b = q + ring
            # Winding verified outward for this frame convention (u = axis
            # x ref, v = axis x u) by the module self-test radial check.
            idx += (q, q + 1, b, q + 1, b + 1, b)
    return np.asarray(pos), np.asarray(uv), np.asarray(idx, np.uint32)


def _ellipsoid(center, radii, seg=10, rings=7, rot=None):
    """Low-poly ellipsoid part (berries, rocks base, crown bulb)."""
    center = np.asarray(center, float)
    pos, uv, idx = [], [], []
    for j in range(rings + 1):
        phi = -math.pi / 2 + j / rings * math.pi
        for i in range(seg + 1):
            th = i / seg * 2 * math.pi
            p = np.array([radii[0] * math.cos(phi) * math.cos(th),
                          radii[1] * math.sin(phi),
                          radii[2] * math.cos(phi) * math.sin(th)])
            if rot is not None:
                p = rot @ p
            pos.append(tuple(center + p))
            uv.append((i / seg, j / rings))
    for j in range(rings):
        for i in range(seg):
            q = j * (seg + 1) + i; b = q + seg + 1
            idx += (q, b, q + 1, q + 1, b, b + 1)
    return np.asarray(pos), np.asarray(uv), np.asarray(idx, np.uint32)


# ----------------------------------------------------------------- mountains
def _mountain_heights(length, width, height, seed, nx, nz, snowline):
    """Height + baked colour for one ridge. Returns (xs, zs, h, albedo_img).

    Shape recipe (the anti-cone):
      * Crest line meanders in Z with low-frequency noise; crest HEIGHT varies
        along X with ridged fBm -> multiple peaks and saddles, never one apex.
      * Cross profile is an asymmetric power falloff (steeper front face),
        modulated by ridged noise so spurs and re-entrants break the slope.
      * Erosion gullies: noise stretched along the fall line (high frequency
        across, low along) carves channels that converge downhill; gully
        floors are darkened in the baked colour.
      * Slight strata terracing on mid slopes.
    Colour recipe (baked, since MeshV3 has no vertex colours): sand apron on
    low/flat ground, stratified rock on steeps, scree on mid slopes, snow
    above `snowline` (fraction of height) only where slope allows and noise
    breaks the edge. Persian-plateau default snowline is high (0.78); pass
    snowline>1 for bare desert ranges.
    """
    xs = np.linspace(-length / 2, length / 2, nx)
    zs = np.linspace(-width / 2, width / 2, nz)
    gx, gz = np.meshgrid(xs, zs)
    # Crest meander + crest height profile.
    meander = (fbm2(xs / length * 3.0, np.zeros_like(xs), seed=seed + 1,
                    octaves=3) - 0.5) * width * 0.34
    crest_h = 0.42 + 0.58 * ridged_fbm2(xs / length * 4.5,
                                        np.full_like(xs, 0.37),
                                        seed=seed + 2, octaves=4)
    crest_h *= _smoothstep(0.0, 0.16, np.linspace(0, 1, nx)) \
        * _smoothstep(1.0, 0.84, np.linspace(0, 1, nx)) + 0.04
    d = (gz - meander[None, :]) / (width / 2)          # -1..1 across ridge
    front = d > 0                                       # +Z face steeper
    profile = np.where(front, np.maximum(1 - np.abs(d), 0) ** 1.55,
                       np.maximum(1 - np.abs(d), 0) ** 2.3)
    spur = ridged_fbm2(gx / length * 9, gz / width * 3.2, seed=seed + 3,
                       octaves=5)
    detail = fbm2(gx / length * 22, gz / width * 9, seed=seed + 4, octaves=5)
    h = height * crest_h[None, :] * profile
    h *= 0.72 + 0.55 * spur                             # spurs / re-entrants
    h += height * 0.05 * (detail - 0.5) * profile
    # Erosion gullies: channels running down the fall line.
    gully_n = ridged_fbm2(gx / length * 34, gz / width * 2.2,
                          seed=seed + 5, octaves=4)
    gully = _smoothstep(0.62, 0.95, gully_n) * profile * (1 - profile) * 4
    h -= height * 0.045 * gully
    # Strata terracing on mid slopes (subtle, noise-broken).
    terr = np.sin(h / max(height, 1e-6) * 26 + detail * 3.0)
    h += height * 0.006 * terr * profile
    h = np.maximum(h, 0.0)
    # ---- baked colour -------------------------------------------------
    dzdx = np.gradient(h, xs, axis=1)
    dzdz = np.gradient(h, zs, axis=0)
    slope = np.sqrt(dzdx ** 2 + dzdz ** 2)              # rise/run
    steep = _smoothstep(0.45, 1.15, slope)
    alt = h / max(height, 1e-6)
    strata = 0.5 + 0.5 * np.sin(alt * 34 + detail * 4.0)
    sand = np.array([214.0, 186.0, 140.0])
    scree = np.array([172.0, 146.0, 112.0])
    rock_lo = np.array([96.0, 76.0, 58.0])
    rock_hi = np.array([150.0, 124.0, 96.0])
    snow = np.array([242.0, 246.0, 250.0])
    rock = _lerp(rock_lo[None, None, :], rock_hi[None, None, :],
                 (0.3 + 0.45 * strata + 0.25 * detail)[..., None])
    col = _lerp(sand[None, None, :], scree[None, None, :],
                 _smoothstep(0.04, 0.30, alt)[..., None])
    col = _lerp(col, rock, steep[..., None])
    snow_f = _smoothstep(snowline, snowline + 0.10,
                         alt + (detail - 0.5) * 0.10) \
        * (1 - _smoothstep(0.9, 1.6, slope))
    col = _lerp(col, snow[None, None, :], snow_f[..., None])
    col *= (1 - 0.28 * _clamp01(gully))[..., None]      # gully shading
    col *= (0.92 + 0.16 * detail)[..., None]
    # Image row0 = v=1 = +Z edge (zs[-1]); flip so UV (0..1, 0..1) matches.
    img = np.zeros((nz, nx, 4), np.uint8)
    img[..., :3] = np.clip(col[::-1], 0, 255).astype(np.uint8)
    img[..., 3] = 255
    return xs, zs, h, img


_MTN_CACHE = {}


def mountain_ridge(length=170.0, width=64.0, height=26.0, seed=1,
                   snowline=0.78, nx=144, nz=60, matrix=None, tint="#ffffff",
                   name="env4_mountain_ridge"):
    """One natural ridge running along local X, front (+Z) face steeper.
    Returns a single Item (cast_shadow=False: backdrop scale). Place with
    `matrix` (e.g. T(0,-1,-95) @ RY(0.06)); build ranges with
    mountain_range(). Mesh+texture cached per parameter set."""
    key = (length, width, height, seed, snowline, nx, nz)
    if key not in _MTN_CACHE:
        xs, zs, h, img = _mountain_heights(length, width, height, seed,
                                           nx, nz, snowline)
        mesh = _heightfield_mesh(xs, zs, h, uv_mode="unit",
                                 name=f"env4_ridge_{seed}")
        tex = _tex(f"env4_ridge_col_{seed}_{length}_{width}_{height}",
                   img, wrap="clamp")
        _MTN_CACHE[key] = (mesh, tex)
    mesh, tex = _MTN_CACHE[key]
    mat = Material(color=tint, roughness=1.0, texture=tex,
                   bump_strength=0.35, name="env4_mountain")
    return Item(mesh, mat, np.eye(4) if matrix is None else matrix,
                cast_shadow=False, name=name)


def mountain_range(seed=1, snowline=1.05, fog_density=0.0045,
                   fog_color="#d8dcc8", layers=None):
    """Layered backdrop ranges with atmospheric perspective: farther layers
    are taller, paler (haze_material) and rely on renderer fog on top.
    Default layout suits a village at origin looking toward -Z (Test 06
    framing); pass `layers` = [(matrix, length, width, height, seed_off)]
    to restage. Returns list[Item]."""
    if layers is None:
        layers = [
            (T(-38, -1.5, -108) @ RY(0.05), 230, 78, 21, 11),
            (T(52, -2.0, -138) @ RY(-0.10), 300, 96, 27, 23),
            (T(-118, -1.5, -52) @ RY(0.85), 200, 70, 17, 37),
            (T(122, -1.5, -40) @ RY(-0.95), 210, 72, 16, 41),
            (T(6, -2.5, 132) @ RY(3.05), 280, 90, 30, 53),
        ]
    items = []
    for matrix, length, width, height, off in layers:
        dist = float(np.linalg.norm(matrix[:3, 3]))
        it = mountain_ridge(length, width, height, seed=seed + off,
                            snowline=snowline, matrix=matrix)
        it.material = haze_material(it.material, dist, fog_density,
                                    fog_color)
        items.append(it)
    return items


# --------------------------------------------------------------------- dunes
def _dune_heights(length, width, height, seed, nx, nz, wind_angle=0.0):
    """Asymmetric dune field: gentle windward slope, steep slip face
    (~32 deg), sharp noise-broken crest, secondary cross-dunes. The crest
    line meanders; slip-face position follows it, so no arch/tube look."""
    xs = np.linspace(-length / 2, length / 2, nx)
    zs = np.linspace(-width / 2, width / 2, nz)
    gx, gz = np.meshgrid(xs, zs)
    ca, sa = math.cos(wind_angle), math.sin(wind_angle)
    u = gx * ca - gz * sa            # along-crest coordinate
    v = gx * sa + gz * ca            # cross-crest (wind blows toward +v)
    crest_v = (fbm2(u / length * 2.6, np.zeros_like(u), seed=seed + 1,
                    octaves=3) - 0.5) * width * 0.30
    crest_h = 0.55 + 0.45 * fbm2(u / length * 3.4, np.full_like(u, 0.61),
                                 seed=seed + 2, octaves=3)
    d = (v - crest_v) / (width / 2)                      # -1 windward..1 lee
    # Windward: long convex rise. Lee: short steep slip face then apron.
    windward = np.maximum(1 + d, 0) ** 1.7               # d in [-1, 0]
    lee = np.exp(-np.maximum(d, 0) * 5.2)                # d in [0, 1]
    profile = np.where(d < 0, windward, lee)
    edge = _smoothstep(0.0, 0.14, np.linspace(0, 1, nx))[None, :] \
        * _smoothstep(1.0, 0.86, np.linspace(0, 1, nx))[None, :]
    h = height * crest_h * profile * (0.25 + 0.75 * edge)
    # Secondary smaller dunes + surface undulation (not on slip face).
    sec = fbm2(u / length * 7, v / width * 5, seed=seed + 3, octaves=4)
    h += height * 0.10 * (sec - 0.5) * np.where(d < 0.1, 1.0, 0.25)
    # Crest sharpening: lift a narrow band right at the crest line.
    h += height * 0.05 * np.exp(-(d * 14) ** 2) * crest_h
    return xs, zs, np.maximum(h, 0.0)


def dune_field(length=120.0, width=46.0, height=7.5, seed=6, wind_angle=0.35,
               nx=128, nz=64, matrix=None, tint="#f2e2c4"):
    """One dune ridge (Item, cast_shadow=False). Sand material carries
    wind-ripple normal detail; geometry carries the slip-face profile.
    Default tint lightens the sand albedo slightly vs terrain so dune and
    flat read as different surfaces. Place 2-3 at varied yaw/scale behind
    the village; do not instance the identical mesh side by side."""
    xs, zs, h = _dune_heights(length, width, height, seed, nx, nz,
                              wind_angle)
    mesh = _heightfield_mesh(xs, zs, h, uv_mode="metres",
                             name=f"env4_dunes_{seed}")
    return Item(mesh, sand_material(seed=6, tint=tint),
                np.eye(4) if matrix is None else matrix,
                cast_shadow=False, name="env4_dune_field")


# ------------------------------------------------------------------- terrain
def terrain(size=200.0, seg=112, flat_radius=26.0, amp=2.6, seed=8,
            center=(0.0, 0.0), matrix=None):
    """Village ground: fBm undulation flattened inside flat_radius (smooth
    mask, so buildings sit level), rising gently to the horizon. UVs in
    metres for tiling sand. Returns one Item, cast_shadow=False.
    Height function is exposed via terrain_height() for placing props."""
    xs = np.linspace(-size / 2, size / 2, seg + 1)
    zs = np.linspace(-size / 2, size / 2, seg + 1)
    gx, gz = np.meshgrid(xs, zs)
    h = _terrain_height_grid(gx, gz, flat_radius, amp, seed, center)
    mesh = _heightfield_mesh(xs, zs, h, uv_mode="metres", name="env4_terrain")
    return Item(mesh, sand_material(seed=4),
                np.eye(4) if matrix is None else matrix,
                cast_shadow=False, name="env4_terrain")


def _terrain_height_grid(gx, gz, flat_radius, amp, seed, center):
    r = np.hypot(gx - center[0], gz - center[1])
    mask = _smoothstep(flat_radius, flat_radius + 34.0, r) ** 1.4
    base = fbm2(gx / 46.0, gz / 46.0, seed=seed, octaves=5) - 0.5
    detail = fbm2(gx / 9.0, gz / 9.0, seed=seed + 9, octaves=4) - 0.5
    rim = _smoothstep(0.62, 1.0, r / max(np.max(r), 1e-6)) * amp * 0.9
    return (base * 2 * amp + detail * amp * 0.22) * mask + rim - 0.02


def terrain_height(x, z, flat_radius=26.0, amp=2.6, seed=8,
                   center=(0.0, 0.0)):
    """Ground height at (x, z) matching terrain() defaults; use to seat
    palms/rocks/houses outside the flat village disc."""
    gx = np.asarray([[float(x)]]); gz = np.asarray([[float(z)]])
    # rim term needs the field size; approximate with size=200 default.
    r = math.hypot(x - center[0], z - center[1])
    mask = _f1(_smoothstep(flat_radius, flat_radius + 34.0,
                             np.asarray(r))) ** 1.4
    base = _f1(fbm2(gx / 46.0, gz / 46.0, seed=seed, octaves=5)) - 0.5
    detail = _f1(fbm2(gx / 9.0, gz / 9.0, seed=seed + 9,
                        octaves=4)) - 0.5
    rim = _f1(_smoothstep(0.62, 1.0, np.asarray(r / 141.4))) * amp * 0.9
    return (base * 2 * amp + detail * amp * 0.22) * mask + rim - 0.02


def _path_textures(seed=17, size=256):
    name = f"env4_path_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 8
    gx, gz = _grid_uv(size, period)
    patch = fbm2(gx, gz, seed=seed, octaves=5, period=period)
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (size, size))
    base = np.array([186.0, 156.0, 112.0])       # packed, trodden earth
    img = np.zeros((size, size, 4), np.float64)
    img[..., :3] = base[None, None, :] * (0.88 + 0.24 * patch)[..., None]
    img[..., :3] += grain[..., None] * 5.0
    # Alpha fades at ribbon edges (u across width) + worn centre line.
    u = (np.arange(size) + 0.5) / size
    edge = np.sin(u * math.pi) ** 0.65
    worn = 0.82 + 0.18 * np.exp(-((u - 0.5) / 0.16) ** 2)
    img[..., 3] = (edge * worn * 255)[None, :]
    # Footprint-ish darker dashes along the centre (v direction).
    dash = (np.sin(np.arange(size) / size * 2 * math.pi * 14) > 0.55)
    img[dash, :, :3] *= 0.94
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(patch + grain * 0.05, 0.4)))
    _TEX_CACHE[name] = pair
    return pair


def path_ribbon(points, width=2.2, seed=17, lift=0.035, flat_radius=26.0,
                amp=2.6, terrain_seed=8):
    """Packed-earth path following terrain_height() along a polyline of
    (x, z) points (Catmull-Rom smoothed). Alpha-faded edges, BLEND,
    depth_write=False, raised `lift` m. Returns one Item."""
    pts = [np.array([float(p[0]), float(p[1])]) for p in points]
    if len(pts) < 2:
        raise ValueError("path_ribbon needs >= 2 points")
    # Catmull-Rom resample at ~0.8 m spacing.
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    samples = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n = max(2, int(np.linalg.norm(p2 - p1) / 0.8))
        for k in range(n):
            t = k / n
            samples.append(0.5 * ((2 * p1) + (-p0 + p2) * t
                                  + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    samples.append(pts[-1])
    rng = np.random.default_rng(seed)
    pos, uv, idx = [], [], []
    dist = 0.0
    for j, p in enumerate(samples):
        if j > 0:
            dist += float(np.linalg.norm(p - samples[j - 1]))
        q = samples[min(j + 1, len(samples) - 1)] \
            - samples[max(j - 1, 0)]
        side = np.array([-q[1], q[0]])
        side /= max(np.linalg.norm(side), 1e-9)
        w = width * (0.9 + 0.2 * _f1(fbm2(np.asarray([[dist / 7.0]]),
                                            np.asarray([[0.3]]),
                                            seed=seed, octaves=3)))
        for sgn, uu in ((-1, 0.0), (1, 1.0)):
            xz = p + side * sgn * w / 2
            y = terrain_height(xz[0], xz[1], flat_radius, amp,
                               terrain_seed) + lift
            pos.append((xz[0], y, xz[1]))
            uv.append((uu, dist / 3.0))
    for j in range(len(samples) - 1):
        q = j * 2
        idx += (q, q + 1, q + 2, q + 1, q + 3, q + 2)
    mesh = _mesh(pos, _smooth_normals(pos, idx), uv, idx, "env4_path")
    albedo, normal = _path_textures(seed)
    mat = Material(color="#ffffff", roughness=1.0, texture=albedo,
                   normal_texture=normal, normal_strength=0.5,
                   alpha_mode=ALPHA_BLEND, name="env4_path")
    return Item(mesh, mat, np.eye(4), cast_shadow=False, depth_write=False,
                name="env4_path")


# ---------------------------------------------------------------------- palm
def _frond_texture(seed=31, size=256):
    """Alpha card for one date-palm frond: central rachis with many thin
    angled leaflets, drawn with PIL. u = along frond (0 base, 1 tip),
    v = across. Leaflets shorten toward base and tip, droop in texture
    space, and vary in tone; alpha MASK cutout does the silhouette work."""
    name = f"env4_frond_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    cy = size / 2
    # Rachis (tapered): drawn as segments.
    for i in range(40):
        u0, u1 = i / 40, (i + 1) / 40
        w = max(1.0, 5.0 * (1 - u0) ** 0.8)
        dr.line([(u0 * size, cy), (u1 * size, cy)],
                fill=(96, 88, 52, 255), width=int(w))
    n_leaf = 64
    for i in range(n_leaf):
        u = 0.04 + 0.94 * i / (n_leaf - 1)
        x = u * size
        length = size * 0.46 * math.sin(math.pi * (0.12 + 0.80 * u)) ** 0.8
        length *= rng.uniform(0.88, 1.05)
        for sgn in (-1, 1):
            ang = math.radians(rng.uniform(38, 52))   # from rachis, tipward
            tip_x = x + length * math.cos(ang) * 0.62
            tip_y = cy + sgn * length * math.sin(ang)
            # Slight downward bow via a mid control point.
            mid_x = x + length * math.cos(ang) * 0.34
            mid_y = cy + sgn * length * math.sin(ang) * 0.52
            tone = rng.uniform(0.78, 1.12)
            dry = rng.random() < 0.10                 # a few straw leaflets
            col = (int(150 * tone), int(128 * tone), int(70 * tone), 255) \
                if dry else (int(74 * tone), int(112 * tone),
                             int(58 * tone), 255)
            w = 3 if u < 0.75 else 2
            dr.line([(x, cy), (mid_x, mid_y)], fill=col, width=w)
            dr.line([(mid_x, mid_y), (tip_x, tip_y)], fill=col,
                     width=max(1, w - 1))
    arr = np.asarray(img)
    ref = _tex(name, arr, wrap="clamp")
    _TEX_CACHE[name] = ref
    return ref


def _trunk_texture(seed=33, size=256):
    """Ringed date-palm trunk: diamond leaf-scar pattern + fibre noise.
    Tileable in u (around trunk); v runs along trunk length."""
    name = f"env4_trunk_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 8
    gx, gz = _grid_uv(size, period)
    fibre = fbm2(gx * 3, gz * 1, seed=seed, octaves=4, period=period * 3)
    # Leaf scars: offset rows of diamonds.
    u = (np.arange(size) + 0.5) / size
    v = (np.arange(size) + 0.5) / size
    gu, gv = np.meshgrid(u, v)
    row = np.floor(gv * 10)
    du = np.abs(((gu * 8 + (row % 2) * 0.5) % 1.0) - 0.5)
    dv = np.abs((gv * 10 % 1.0) - 0.5)
    scar = _smoothstep(0.46, 0.30, du + dv)           # 1 inside diamond
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (size, size))
    base = np.array([128.0, 104.0, 76.0])
    img = np.zeros((size, size, 4), np.float64)
    tone = 0.82 + 0.30 * fibre + 0.16 * scar
    img[..., :3] = base[None, None, :] * tone[..., None]
    img[..., :3] *= (1 - 0.30 * (1 - scar))[..., None]
    img[..., :3] += grain[..., None] * 6.0
    img[..., 3] = 255
    height = scar * 0.7 + fibre * 0.3 + grain * 0.04
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 1.1)))
    _TEX_CACHE[name] = pair
    return pair


def _frond_part(length, width, droop, roll, seed):
    """One frond strip in crown-local space: base at origin, extends +X,
    arcs up then droops. Three verts across (V-fold: centre ridge raised)
    so the card catches light like a real pinnate frond, not a flat plane.
    UV: u along, v across (matches _frond_texture)."""
    rng = np.random.default_rng(seed)
    seg = 14
    pos, uv, idx = [], [], []
    # Centreline: pitch starts +38 deg, ends at -droop deg (quadratic blend).
    pitch0 = math.radians(rng.uniform(30, 46))
    pitch1 = -math.radians(droop)
    x = y = 0.0
    step = length / seg
    centres = [(0.0, 0.0)]
    for j in range(seg):
        f = (j + 0.5) / seg
        pitch = _lerp(pitch0, pitch1, f ** 1.35)
        x += step * math.cos(pitch)
        y += step * math.sin(pitch)
        centres.append((x, y))
    cr, sr = math.cos(roll), math.sin(roll)
    for j, (cx, cy) in enumerate(centres):
        f = j / seg
        w = width * math.sin(math.pi * (0.10 + 0.82 * f)) ** 0.75 + 0.01
        fold = 0.16 * w                                # V-fold height
        for sgn, vv in ((-1, 0.0), (0, 0.5), (1, 1.0)):
            ly = fold if sgn == 0 else 0.0
            lz = sgn * w / 2
            pos.append((cx, cy + ly * cr - lz * sr, ly * sr + lz * cr))
            uv.append((f, vv))
    for j in range(seg):
        q = j * 3
        for k in range(2):
            idx += (q + k, q + k + 3, q + k + 1,
                    q + k + 1, q + k + 3, q + k + 4)
    return np.asarray(pos), np.asarray(uv), np.asarray(idx, np.uint32)


_PALM_CACHE = {}


def _palm_geometry(height, lean, seed, fronds, dates):
    """Cached (trunk_mesh, crown_parts, crown_pos). Crown parts are in
    crown-local space (origin at crown centre) grouped by material role:
    frond0/1/2 tone groups, dead skirt, dates, crown bulb."""
    key = (round(height, 3), round(lean, 3), seed, fronds, dates)
    if key in _PALM_CACHE:
        return _PALM_CACHE[key]
    rng = np.random.default_rng(seed)
    # Trunk: quadratic-bezier spine leaning toward +X, ring-bulged radius.
    lean_x = lean * height
    spine, radii = [], []
    n = 22
    for j in range(n + 1):
        f = j / n
        x = lean_x * f * f
        y = height * f
        z = 0.06 * height * math.sin(f * 2.2 + seed) * f
        spine.append((x, y, z))
        r = _lerp(0.30, 0.17, f ** 0.8) * (height / 9.0) ** 0.35
        r *= 1.0 + 0.10 * math.sin(f * height * 7.5)   # ring bulges
        r *= 1.0 + 0.35 * math.exp(-f * 14)            # root flare
        radii.append(r)
    trunk = _merge_parts([_tube_along(spine, radii, seg=12,
                                      uv_v_scale=0.55)],
                         f"env4_palm_trunk_{seed}")
    crown_pos = np.array(spine[-1]) + np.array([0, 0.12, 0])
    # Crown: fronds in three tone groups + dead hanging skirt.
    groups = {0: [], 1: [], 2: [], "dead": []}
    for i in range(fronds):
        az = i * 2.39996 + rng.uniform(-0.14, 0.14)    # golden angle
        tier = i / max(fronds - 1, 1)                  # 0 top .. 1 bottom
        length = height * rng.uniform(0.30, 0.40) * (1.06 - 0.25 * tier)
        droop = _lerp(18, 74, tier) + rng.uniform(-7, 7)
        part = _frond_part(length, length * 0.34, droop,
                           rng.uniform(-0.35, 0.35), seed * 1000 + i)
        rot = RY(-az)[:3, :3]
        pos = (rot @ part[0].T).T
        groups[i % 3].append((pos, part[1], part[2]))
    for i in range(max(4, fronds // 4)):               # dead skirt
        az = rng.uniform(0, 2 * math.pi)
        length = height * rng.uniform(0.16, 0.24)
        part = _frond_part(length, length * 0.30, rng.uniform(105, 135),
                           rng.uniform(-0.5, 0.5), seed * 2000 + i)
        rot = RY(-az)[:3, :3]
        groups["dead"].append(((rot @ part[0].T).T, part[1], part[2]))
    crown = {}
    for gname, parts in groups.items():
        if parts:
            crown[gname] = _merge_parts(parts, f"env4_palm_crown_{gname}")
    # Crown bulb (crownshaft base) + date clusters.
    bulb = _ellipsoid((0, -0.10, 0), (0.30, 0.34, 0.30), seg=12, rings=8)
    crown["bulb"] = _merge_parts([bulb], "env4_palm_bulb")
    if dates:
        berry_parts, stem_parts = [], []
        for c in range(3):
            az = c * 2.1 + rng.uniform(-0.3, 0.3)
            top = np.array([0.34 * math.cos(az), -0.28,
                            0.34 * math.sin(az)])
            stem_parts.append(_tube_along(
                [(0, -0.05, 0), tuple(top * 0.7 + [0, -0.12, 0]),
                 tuple(top)], [0.035, 0.028, 0.02], seg=6))
            for b in range(34):
                f = rng.random()
                ang = rng.uniform(0, 2 * math.pi)
                rad = 0.13 * math.sin(math.pi * (0.15 + 0.7 * f)) \
                    * rng.uniform(0.4, 1.0)
                centre = top + np.array([rad * math.cos(ang),
                                         -0.12 - 0.55 * f,
                                         rad * math.sin(ang)])
                berry_parts.append(_ellipsoid(
                    centre, (0.034, 0.055, 0.034), seg=5, rings=4))
        crown["dates"] = _merge_parts(berry_parts, "env4_palm_dates")
        crown["stems"] = _merge_parts(stem_parts, "env4_palm_stems")
    out = (trunk, crown, crown_pos)
    _PALM_CACHE[key] = out
    return out


def _palm_materials(seed=31):
    frond = _frond_texture(seed)
    tones = ["#cfe0bc", "#ffffff", "#a9c48e"]   # multiplied over texture
    mats = {}
    for i, tint in enumerate(tones):
        mats[i] = Material(color=tint, roughness=0.92, texture=frond,
                           alpha_mode=ALPHA_MASK, alpha_test=0.42,
                           double_sided=True, translucency=0.22,
                           name=f"env4_frond_{i}")
    mats["dead"] = Material(color="#c9a86a", roughness=1.0, texture=frond,
                            alpha_mode=ALPHA_MASK, alpha_test=0.42,
                            double_sided=True, name="env4_frond_dead")
    trunk_albedo, trunk_normal = _trunk_texture()
    mats["trunk"] = Material(color="#ffffff", roughness=0.98,
                             texture=trunk_albedo,
                             normal_texture=trunk_normal,
                             normal_strength=0.9, name="env4_palm_trunk")
    mats["bulb"] = Material(color="#7a6a44", roughness=0.95,
                            bump_strength=0.4, name="env4_palm_bulb")
    mats["dates"] = Material(color="#c96a1e", roughness=0.42,
                             clearcoat=0.35, spec_boost=1.2,
                             name="env4_dates")
    mats["stems"] = Material(color="#a8894e", roughness=0.95,
                             name="env4_date_stems")
    return mats


def palm_tree(height=9.0, lean=0.10, seed=31, fronds=26, dates=True,
              matrix=None, sway_amp=0.0, sway_phase=0.0, time_s=0.0):
    """Hero date palm: curved ringed trunk, 20+ drooping alpha-leaflet
    fronds in 3 tone groups, dead skirt, date clusters. Returns list[Item]
    (trunk + crown parts). Crown parts pivot at the crown centre, so wind
    sway is a matrix rotation only (geometry cached): pass sway_amp
    (radians, ~0.01-0.03), sway_phase and time_s each frame; trunk stays
    planted. Lean is toward local +X; rotate with `matrix`."""
    trunk, crown, crown_pos = _palm_geometry(height, lean, seed, fronds,
                                             dates)
    mats = _palm_materials(seed)
    base = np.eye(4) if matrix is None else np.asarray(matrix, float)
    items = [Item(trunk, mats["trunk"], base, name="env4_palm_trunk")]
    sway = np.eye(4)
    if sway_amp:
        a = sway_amp * math.sin(time_s * 0.9 + sway_phase)
        b = sway_amp * 0.7 * math.sin(time_s * 0.63 + sway_phase * 1.7)
        sway = RZ(a) @ RX(b)
    crown_m = base @ T(*crown_pos) @ sway
    for gname, mesh in crown.items():
        items.append(Item(mesh, mats[gname], crown_m,
                          name=f"env4_palm_{gname}"))
    return items


def palm_grove(placements, seed=31):
    """Instanced grove. placements: [(matrix, height, lean, seed_off)].
    Builds <=3 geometry variants and instances each part (trunk, frond
    tones, dead, bulb, dates, stems) — one draw per part per variant.
    No per-instance sway (InstancedItem limit); use palm_tree() for hero
    palms near camera. Returns list[InstancedItem]."""
    variants = {}
    for matrix, height, lean, off in placements:
        vkey = (round(height), round(lean, 1), off % 3)
        variants.setdefault(vkey, []).append(
            (np.asarray(matrix, float), height, lean, seed + off))
    items = []
    for (h_round, lean_r, _), places in variants.items():
        height = float(np.mean([p[1] for p in places]))
        lean = float(np.mean([p[2] for p in places]))
        trunk, crown, crown_pos = _palm_geometry(height, lean,
                                                 places[0][3], 22, True)
        mats = _palm_materials(places[0][3])
        # Per-placement scale absorbs height differences within the variant.
        trunk_mats, crown_mats = [], []
        for matrix, h_i, _l, _s in places:
            sc = h_i / height
            trunk_mats.append(matrix @ S(sc))
            crown_mats.append(matrix @ S(sc) @ T(*crown_pos))
        items.append(InstancedItem(trunk, mats["trunk"],
                                   np.array(trunk_mats),
                                   name="env4_palm_trunk_inst"))
        for gname, mesh in crown.items():
            items.append(InstancedItem(mesh, mats[gname],
                                       np.array(crown_mats),
                                       name=f"env4_palm_{gname}_inst"))
    return items


# ------------------------------------------------------- rocks & vegetation
_ROCK_CACHE = {}


def _rock_mesh(seed, detail=2):
    """Displaced icosphere-ish rock: ellipsoid subdivided by rings, radius
    modulated by ridged fBm over direction, flattened base. Flat-ish facets
    come from smooth normals over coarse rings (detail=2 -> ~600 tris)."""
    if seed in _ROCK_CACHE:
        return _ROCK_CACHE[seed]
    seg, rings = 14, 10
    pos, uv, idx = [], [], []
    for j in range(rings + 1):
        phi = -math.pi / 2 + j / rings * math.pi
        for i in range(seg + 1):
            th = i / seg * 2 * math.pi
            d = np.array([math.cos(phi) * math.cos(th), math.sin(phi),
                          math.cos(phi) * math.sin(th)])
            n = ridged_fbm2(np.asarray([[d[0] * 1.6 + d[1]]]),
                            np.asarray([[d[2] * 1.6 - d[1]]]),
                            seed=seed, octaves=4)
            r = 0.72 + 0.55 * _f1(n)
            p = d * r
            p[1] *= 0.72
            if p[1] < -0.42:
                p[1] = -0.42 - (abs(p[1]) - 0.42) * 0.2   # seated base
            pos.append(tuple(p))
            uv.append((p[0] * 0.8, p[2] * 0.8 + p[1] * 0.4))
    for j in range(rings):
        for i in range(seg):
            q = j * (seg + 1) + i; b = q + seg + 1
            idx += (q, b, q + 1, q + 1, b, b + 1)
    mesh = _mesh(pos, _smooth_normals(pos, idx), uv, idx,
                 f"env4_rock_{seed}")
    _ROCK_CACHE[seed] = mesh
    return mesh


def rock_scatter(count=70, radius=30.0, seed=12, avoid_radius=9.0,
                 center=(0.0, 0.0), flat_radius=26.0, amp=2.6,
                 terrain_seed=8, scale_range=(0.14, 0.85)):
    """Instanced boulders/stones (3 variants), seated on terrain_height(),
    sunk 25%, varied yaw/scale (non-uniform). Avoids the village centre.
    Returns list[InstancedItem]."""
    rng = np.random.default_rng(seed)
    per_variant = {0: [], 1: [], 2: []}
    placed = 0
    guard = 0
    while placed < count and guard < count * 30:
        guard += 1
        a = rng.uniform(0, 2 * math.pi)
        r = avoid_radius + (radius - avoid_radius) * rng.random() ** 0.7
        x, z = center[0] + r * math.cos(a), center[1] + r * math.sin(a)
        sc = rng.uniform(*scale_range) * (1.6 if rng.random() < 0.08 else 1)
        y = terrain_height(x, z, flat_radius, amp, terrain_seed) \
            + sc * 0.18
        m = T(x, y, z) @ RY(rng.uniform(0, 2 * math.pi)) \
            @ S(sc * rng.uniform(0.8, 1.3), sc * rng.uniform(0.7, 1.0),
                sc * rng.uniform(0.8, 1.3))
        per_variant[placed % 3].append(m)
        placed += 1
    mat = rock_material()
    return [InstancedItem(_rock_mesh(seed + v), mat, np.array(mats),
                          name=f"env4_rocks_{v}")
            for v, mats in per_variant.items() if mats]


def _blade_texture(seed=41, size=256, shrub=False):
    """Alpha card: dry grass blades (or shrub leaf spray if shrub=True)."""
    name = f"env4_{'shrub' if shrub else 'grass'}_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    if shrub:
        for _ in range(46):                    # twiggy branches
            x0 = size / 2 + rng.normal(0, size * 0.08)
            y0 = size
            ang = -math.pi / 2 + rng.normal(0, 0.55)
            length = size * rng.uniform(0.45, 0.95)
            x1 = x0 + length * math.cos(ang)
            y1 = y0 + length * math.sin(ang)
            dr.line([(x0, y0), (x1, y1)], fill=(92, 74, 52, 255), width=2)
            for _ in range(9):                 # small grey-green leaves
                f = rng.uniform(0.35, 1.0)
                lx = x0 + (x1 - x0) * f + rng.normal(0, 7)
                ly = y0 + (y1 - y0) * f + rng.normal(0, 7)
                tone = rng.uniform(0.75, 1.15)
                r = rng.uniform(4, 9)
                dr.ellipse([lx - r, ly - r * 0.6, lx + r, ly + r * 0.6],
                           fill=(int(96 * tone), int(110 * tone),
                                 int(70 * tone), 255))
    else:
        for _ in range(90):                    # dry grass blades
            x0 = size / 2 + rng.normal(0, size * 0.16)
            lean = rng.normal(0, size * 0.20)
            hgt = size * rng.uniform(0.55, 1.0)
            tone = rng.uniform(0.8, 1.15)
            col = (int(178 * tone), int(150 * tone), int(92 * tone), 255)
            pts = [(x0 + lean * (k / 6) ** 2, size - hgt * k / 6)
                   for k in range(7)]
            dr.line(pts, fill=col, width=3)
            if rng.random() < 0.3:             # seed head
                dr.ellipse([pts[-1][0] - 3, pts[-1][1] - 8,
                            pts[-1][0] + 3, pts[-1][1] + 2],
                           fill=(196, 168, 104, 255))
    ref = _tex(name, np.asarray(img), wrap="clamp")
    _TEX_CACHE[name] = ref
    return ref


def _card_cluster_mesh(seed, cards=3, w=0.9, h=0.7):
    """Crossed alpha cards (one merged mesh) for instancing."""
    parts = []
    rng = np.random.default_rng(seed)
    for c in range(cards):
        az = c * math.pi / cards + rng.uniform(-0.2, 0.2)
        ca, sa = math.cos(az), math.sin(az)
        pos, uv, idx = [], [], []
        for (lx, ly, uu, vv) in [(-w/2, 0, 0, 0), (w/2, 0, 1, 0),
                                 (w/2, h, 1, 1), (-w/2, h, 0, 1)]:
            pos.append((lx * ca, ly, -lx * sa))
            uv.append((uu, vv))
        idx += (0, 1, 2, 0, 2, 3)
        parts.append((np.asarray(pos), np.asarray(uv),
                      np.asarray(idx, np.uint32)))
    return _merge_parts(parts, f"env4_cards_{seed}")


def vegetation_scatter(grass_count=130, shrub_count=36, radius=30.0, seed=14,
                       avoid_radius=7.0, center=(0.0, 0.0),
                       flat_radius=26.0, amp=2.6, terrain_seed=8):
    """Instanced dry-grass tufts + grey-green shrubs, seated on terrain,
    clustered by noise (not uniform confetti). Alpha MASK cards,
    double-sided. Returns list[InstancedItem]."""
    rng = np.random.default_rng(seed)
    items = []

    def placements(count, smin, smax):
        mats, placed, guard = [], 0, 0
        while placed < count and guard < count * 40:
            guard += 1
            a = rng.uniform(0, 2 * math.pi)
            r = avoid_radius + (radius - avoid_radius) * rng.random() ** 0.8
            x = center[0] + r * math.cos(a)
            z = center[1] + r * math.sin(a)
            clump = _f1(fbm2(np.asarray([[x / 13.0]]),
                               np.asarray([[z / 13.0]]),
                               seed=seed + 3, octaves=3))
            if rng.random() > 0.25 + 0.75 * clump:
                continue
            y = terrain_height(x, z, flat_radius, amp, terrain_seed) - 0.02
            sc = rng.uniform(smin, smax)
            mats.append(T(x, y, z) @ RY(rng.uniform(0, 2 * math.pi))
                        @ S(sc, sc * rng.uniform(0.8, 1.2), sc))
            placed += 1
        return mats

    grass_mat = Material(color="#e8d9b0", roughness=1.0,
                         texture=_blade_texture(seed, shrub=False),
                         alpha_mode=ALPHA_MASK, alpha_test=0.4,
                         double_sided=True, translucency=0.3,
                         name="env4_grass")
    shrub_mat = Material(color="#ffffff", roughness=1.0,
                         texture=_blade_texture(seed + 1, shrub=True),
                         alpha_mode=ALPHA_MASK, alpha_test=0.4,
                         double_sided=True, name="env4_shrub")
    gm = placements(grass_count, 0.5, 1.1)
    if gm:
        items.append(InstancedItem(_card_cluster_mesh(seed, 3, 0.85, 0.62),
                                   grass_mat, np.array(gm),
                                   name="env4_grass_inst"))
    sm = placements(shrub_count, 0.8, 1.7)
    if sm:
        items.append(InstancedItem(_card_cluster_mesh(seed + 1, 4, 1.15, 0.9),
                                   shrub_mat, np.array(sm),
                                   name="env4_shrub_inst"))
    return items


# ------------------------------------------------------------ atmosphere
def fog_density_for_visibility(visibility_m, transmittance=0.05):
    """Renderer fog factor = 1-exp(-(density*dist)^2). Solve for the density
    at which `visibility_m` is reduced to `transmittance` of its contrast.
    E.g. visibility 260 m -> density ~0.0067 (Test-06 used 0.006)."""
    return math.sqrt(-math.log(transmittance)) / max(visibility_m, 1e-6)


def haze_material(material, distance_m, fog_density=0.0045,
                  fog_color="#d8dcc8", strength=0.55):
    """Copy of `material` with base colour pre-mixed toward the haze colour
    by the renderer's own fog factor at `distance_m` (scaled by `strength`,
    because the shader will apply real fog on top — full pre-mix would
    double-fog). Use for backdrop layers so they separate by value even
    where shader fog is weak. Baked-texture materials: colour multiplies
    the texture, so mixing colour toward fog colour tints correctly only
    if the texture averages near white; for mountain bakes (mid-tone) use
    strength<=0.6, as mountain_range does."""
    f = 1.0 - math.exp(-(fog_density * distance_m) ** 2)
    f = min(f * strength, 0.85)
    fog_lin = np.array(hex_color(fog_color))
    base = np.array(material.color, float)
    # For textured materials base is usually white; approximate the visible
    # colour as base*0.62 (typical bake mean) before mixing, then divide
    # back so the product lands on the haze mix.
    approx = base * 0.62 if material.texture is not None else base
    mixed = approx * (1 - f) + fog_lin * f
    out = material.copy()
    out.color = tuple(np.clip(mixed / 0.62, 0, 1.6)) \
        if material.texture is not None else tuple(mixed)
    return out


def apply_haze(env, fog_density=0.0045, fog_color="#d8dcc8",
               sky_horizon=None):
    """Set fog fields on a renderer_v3 Environment (duck-typed, mutated and
    returned). Keeps fog colour close to sky horizon so ridges dissolve
    into the sky instead of silhouetting against it."""
    env.fog_density = float(fog_density)
    env.fog_color = tuple(np.array(hex_color(fog_color)) * 0.98)
    if sky_horizon is not None:
        env.sky_horizon = tuple(np.array(hex_color(sky_horizon)) * 1.0)
    return env


# ------------------------------------------------------------- composition
def desert_environment(seed=8, fog_density=0.0045, snowline=1.05,
                       palms=True, path=True):
    """Full Test-06 replacement set: terrain + layered ranges + dunes +
    palm grove + hero palms + rocks + vegetation + village path.
    Village centre (origin) is kept clear for dome/houses/basin.
    Returns list[Item|InstancedItem]. Pair with apply_haze(env)."""
    items = [terrain(seed=seed)]
    items += mountain_range(seed=seed, snowline=snowline,
                            fog_density=fog_density)
    items.append(dune_field(seed=seed + 2, matrix=T(-46, -0.4, -64)
                            @ RY(0.35), height=8.5, length=130))
    items.append(dune_field(seed=seed + 5, matrix=T(58, -0.6, -58)
                            @ RY(-0.5) @ S(0.85), height=7.0, length=115))
    items.append(dune_field(seed=seed + 9, matrix=T(-72, -0.8, 18)
                            @ RY(1.25) @ S(0.9), height=6.0, length=110))
    if path:
        items.append(path_ribbon(
            [(1.5, 26), (0.8, 14), (-0.6, 6), (0.0, -2.5), (0.0, -13.5)],
            width=2.4, terrain_seed=seed))
    if palms:
        grove = []
        rng = np.random.default_rng(seed + 40)
        for (x, z) in [(13, -4), (-14, -7), (17, 6), (-18, 7), (11, -15),
                       (-10, -16), (21, -13), (-23, -3), (15, 13),
                       (-16, 15)]:
            y = terrain_height(x, z, seed=seed) - 0.05
            grove.append((T(x, y, z) @ RY(rng.uniform(0, 6.28)),
                          float(rng.uniform(7.5, 10.5)),
                          float(rng.uniform(0.04, 0.16)),
                          int(rng.integers(0, 6))))
        items += palm_grove(grove, seed=seed + 23)
        # Two hero palms with sway-ready crown pivots near the village.
        for (x, z, h, lean, yaw) in [(9.5, 3.0, 9.2, 0.12, 0.7),
                                     (-11.0, 0.0, 8.4, 0.09, 2.4)]:
            y = terrain_height(x, z, seed=seed) - 0.05
            items += palm_tree(height=h, lean=lean, seed=seed + 31,
                               matrix=T(x, y, z) @ RY(yaw))
    items += rock_scatter(seed=seed + 4, terrain_seed=seed)
    items += vegetation_scatter(seed=seed + 6, terrain_seed=seed)
    return items


def item_stats(items):
    """(draw_items, instances, triangles) for scene audits. Instanced
    triangles count once per instance (GPU cost), items once."""
    draws = len(items)
    instances, tris = 0, 0
    for it in items:
        if isinstance(it, InstancedItem):
            instances += it.count
            tris += it.mesh.tri_count * it.count
        else:
            instances += 1
            tris += it.mesh.tri_count
    return draws, instances, tris


# ---------------------------------------------------------------- self-test
def _self_test():
    import hashlib

    def check_items(items, label):
        assert items, label
        for it in items:
            pos = np.asarray(it.mesh.pos, float)
            norm = np.asarray(it.mesh.norm, float)
            uv = np.asarray(it.mesh.uv, float)
            idx = np.asarray(it.mesh.idx)
            assert np.isfinite(pos).all(), (label, it.name, "pos NaN")
            assert np.isfinite(norm).all(), (label, it.name, "norm NaN")
            assert np.isfinite(uv).all(), (label, it.name, "uv NaN")
            assert idx.max() < len(pos), (label, it.name, "idx range")
            assert it.mesh.tri_count > 0, (label, it.name, "empty")
        return item_stats(items)

    # Noise: range + determinism + tiling seam.
    gx, gz = _grid_uv(64, 8)
    n1 = fbm2(gx, gz, seed=3, octaves=4, period=8)
    assert n1.min() >= 0 and n1.max() <= 1
    assert np.allclose(n1, fbm2(gx, gz, seed=3, octaves=4, period=8))
    edge = fbm2(np.asarray([[0.0, 8.0]]), np.asarray([[1.3, 1.3]]),
                seed=3, octaves=4, period=8)
    assert abs(edge[0, 0] - edge[0, 1]) < 1e-9, "fbm tiling seam"
    r = ridged_fbm2(gx, gz, seed=3)
    assert r.min() >= 0 and r.max() <= 1

    # Textures deterministic.
    a1, _ = _sand_textures(4)
    sand_hash = hashlib.sha256(np.asarray(a1.array).tobytes()).hexdigest()[:12]
    assert a1.array.shape == (512, 512, 4)

    # Mountain: non-conical silhouette = several crest peaks along X and
    # crest height varies strongly; normals mostly up/outward.
    ridge = mountain_ridge(seed=5)
    check_items([ridge], "ridge")
    pos = np.asarray(ridge.mesh.pos, float)
    nx = 144
    heights = pos[:, 1].reshape(-1, nx)
    crest = heights.max(axis=0)
    peaks = sum(1 for i in range(2, nx - 2)
                if crest[i] > crest[i - 1] and crest[i] >= crest[i + 1]
                and crest[i] > 0.55 * crest.max())
    assert peaks >= 3, f"ridge crest peaks={peaks} (cone regression?)"
    assert crest.max() > 12 and crest.std() > 2.0
    assert (np.asarray(ridge.mesh.norm)[:, 1] > -0.2).mean() > 0.9

    # Dunes: slip face steeper than windward face.
    xs, zs, h = _dune_heights(120, 46, 7.5, 6, 128, 64, wind_angle=0.0)
    mid = h[:, 64]
    crest_j = int(np.argmax(mid))
    dz = zs[1] - zs[0]
    # Near-crest gradient over ~3 m each side (slip face vs windward).
    k = max(1, int(round(3.0 / dz)))
    wind_slope = (mid[crest_j] - mid[max(crest_j - k, 0)]) / (k * dz)
    lee_slope = (mid[crest_j] - mid[min(crest_j + k, len(mid) - 1)]) \
        / (k * dz)
    assert lee_slope > wind_slope * 1.6, (wind_slope, lee_slope)
    check_items([dune_field(seed=6)], "dunes")

    # Terrain flat at centre, height fn agrees with mesh.
    terr = terrain(seed=8)
    check_items([terr], "terrain")
    assert abs(terrain_height(0, 0, seed=8) + 0.02) < 0.05
    assert abs(terrain_height(60, -40, seed=8)) > 0.1

    # Path follows terrain, finite, alpha texture present.
    p = path_ribbon([(0, 20), (2, 8), (0, -6)])
    check_items([p], "path")
    assert p.material.alpha_mode == ALPHA_BLEND
    assert np.asarray(p.mesh.norm)[:, 1].mean() > 0.5, "path winding"

    # Palm: >=20 fronds worth of geometry, crown above trunk top, sway
    # moves crown items only, dates present.
    palm = palm_tree(height=9.0, seed=31, sway_amp=0.02, time_s=1.3)
    stats = check_items(palm, "palm")
    names = [it.name for it in palm]
    assert "env4_palm_dates" in names and "env4_palm_dead" in names
    frond_tris = sum(it.mesh.tri_count for it in palm
                     if it.name.startswith("env4_palm_")
                     and it.name[-1].isdigit())
    assert frond_tris >= 20 * 14 * 4 * 0.8, frond_tris
    trunk_top = np.asarray(palm[0].mesh.pos)[:, 1].max()
    assert 8.5 < trunk_top < 9.6, trunk_top
    palm0 = palm_tree(height=9.0, seed=31)
    assert not np.allclose(palm[1].matrix, palm0[1].matrix), "sway no-op"
    assert np.allclose(palm[0].matrix, palm0[0].matrix), "trunk moved"
    # Trunk normals point outward (radial dot > 0 for most verts).
    tp = np.asarray(palm[0].mesh.pos, float)
    tn = np.asarray(palm[0].mesh.norm, float)
    radial = tp.copy(); radial[:, 1] = 0
    # Subtract lean-shifted spine centre x = lean*height*(y/height)^2.
    radial[:, 0] -= 0.10 * 9.0 * (tp[:, 1] / 9.0) ** 2
    dots = np.einsum("ij,ij->i", tn, radial)
    assert (dots > -0.05).mean() > 0.85, "trunk normals inward?"

    # Grove instancing + scatter counts.
    grove = palm_grove([(T(10, 0, -5), 9.0, 0.1, 0),
                        (T(-12, 0, 3) @ RY(1.0), 8.0, 0.06, 1),
                        (T(15, 0, 8) @ RY(2.0), 10.0, 0.14, 2)])
    check_items(grove, "grove")
    rocks = rock_scatter(count=40, seed=12)
    check_items(rocks, "rocks")
    assert sum(it.count for it in rocks) == 40
    veg = vegetation_scatter(grass_count=60, shrub_count=20, seed=14)
    check_items(veg, "veg")
    assert sum(it.count for it in veg) == 80

    # Haze helpers.
    d = fog_density_for_visibility(260)
    assert 0.005 < d < 0.009, d
    m0 = mountain_ridge(seed=7).material
    m1 = haze_material(m0, 130, 0.0045)
    assert not np.allclose(m0.color, m1.color)

    # Full composition.
    env_items = desert_environment(seed=8)
    draws, inst, tris = check_items(env_items, "desert_environment")
    print(f"environment_v4 self-test OK: sand_tex_hash={sand_hash} "
          f"ridge_peaks={peaks} palm={stats} "
          f"desert_environment draws={draws} instances={inst} tris={tris}")


if __name__ == "__main__":
    _self_test()
