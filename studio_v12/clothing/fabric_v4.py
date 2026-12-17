"""Fabric / hair / skin surface detail V4 (V13 hero correction).

Why this module exists (V12 defects): cloth and beard were smooth shells
whose only detail was albedo-luminance bump. The renderer (renderer_v3)
supports a real tangent-space `normal_texture` slot (cotangent frame,
`normal_strength`) and wrap-lighting `translucency`; when a normal texture
is present the luminance bump is skipped in the shader, so V4 materials
use normal maps and set bump_strength=0 rather than pretending both run.

Everything here is procedural, cached, and renderer-agnostic except for
TextureRef. Textures tile (repeat wrap); height fields are built from
periodic components / wrap-aware blurs so seams do not show at repeat.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "renderer"))
from renderer_v3 import TextureRef  # noqa: E402

_CACHE = {}
_HEIGHT_CACHE = {}


def _blur_wrap(img, radius):
    """Box blur with wrap padding (tileable), HxW(xC)."""
    if radius < 1:
        return img.astype(np.float64)
    out = img.astype(np.float64)
    for axis in (0, 1):
        pad = [(0, 0)] * out.ndim
        pad[axis] = (radius, radius)
        p = np.pad(out, pad, mode="wrap")
        c = np.cumsum(p, axis=axis)
        c = np.pad(c, [(1, 0) if i == axis else (0, 0)
                       for i in range(out.ndim)], mode="constant")
        hi = [slice(None)] * out.ndim
        lo = [slice(None)] * out.ndim
        hi[axis] = slice(2 * radius + 1, None)
        lo[axis] = slice(None, -(2 * radius + 1))
        out = (c[tuple(hi)] - c[tuple(lo)]) / (2 * radius + 1)
    return out


def _tileable_noise(rng, size, cells):
    """Low-frequency noise that tiles: random grid, wrap-blurred, upscaled
    by smooth (cosine) interpolation via FFT-free kron+blur."""
    g = rng.normal(0, 1, (cells, cells))
    # nearest-cell upsample by index mapping (works for any cells/size,
    # wraps so the result tiles), then wrap-blur smooths cell edges
    idx = (np.arange(size) * cells // size) % cells
    img = g[np.ix_(idx, idx)]
    img = _blur_wrap(img, max(2, size // cells // 2))
    img /= (np.abs(img).max() + 1e-9)
    return img


def height_to_normal(height, strength=1.0):
    """Tangent-space normal RGB uint8 from a tileable height field.
    Gradient wraps at edges so the normal map tiles with the albedo."""
    h = np.asarray(height, float)
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    n = np.dstack([-gx, gy, np.ones_like(h)])  # +Y up in UV space
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    return np.clip((n * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8)


def _weave_height(size, seed, threads=64):
    key = ("weave", size, seed, threads)
    if key in _HEIGHT_CACHE:
        return _HEIGHT_CACHE[key]
    h = _weave_height_uncached(size, seed, threads)
    _HEIGHT_CACHE[key] = h
    return h


def _weave_height_uncached(size, seed, threads=64):
    """Warp/weft plain-weave height: alternating over/under threads with
    per-thread slub (thickness variation) — the detail that stops cloth
    reading as smooth plastic at close range."""
    rng = np.random.default_rng(seed * 7919 + 13)
    yy, xx = np.mgrid[0:size, 0:size]
    cell = size / threads
    cx, cy = (xx / cell).astype(int), (yy / cell).astype(int)
    over = ((cx + cy) % 2 == 0)
    # thread cross-section: rounded bump across each thread
    fx = (xx % cell) / cell
    fy = (yy % cell) / cell
    warp = np.sin(fx * math.pi) ** 1.5      # vertical threads
    weft = np.sin(fy * math.pi) ** 1.5      # horizontal threads
    h = np.where(over, warp, weft) * 0.75 + np.where(over, weft, warp) * 0.25
    # slub: some threads thicker (tileable low-freq modulation per axis)
    slub_x = _tileable_noise(rng, size, 16)
    slub_y = _tileable_noise(rng, size, 16)
    h *= 1.0 + 0.16 * np.where(over, slub_x, slub_y)
    # fibre fuzz
    h += _blur_wrap(rng.normal(0, 1, (size, size)), 1) * 0.05
    return h


def fabric_normal_texture(name, seed=3, size=256, strength=1.6):
    key = ("fabric_n", name, seed, size, strength)
    if key not in _CACHE:
        h = _weave_height(size, seed)
        # soft large folds baked into normal detail as well as albedo
        rng = np.random.default_rng(seed * 31 + 7)
        h = h + _tileable_noise(rng, size, 6) * 0.35
        rgb = height_to_normal(h, strength)
        arr = np.dstack([rgb, np.full((size, size), 255, np.uint8)])
        _CACHE[key] = TextureRef(name=f"fabric_v4n:{name}:{seed}",
                                 array=arr, wrap_s="repeat",
                                 wrap_t="repeat", srgb=False)
    return _CACHE[key]


def fabric_albedo_v4(name, base_rgb, seed=3, size=256, trim_rgb=None):
    """Woven albedo: thread shading matched to the normal-map weave,
    dye mottling, sun-fade variation, optional woven trim bands."""
    key = ("fabric_a", name, tuple(base_rgb), seed, size,
           tuple(trim_rgb) if trim_rgb else None)
    if key in _CACHE:
        return _CACHE[key]
    rng = np.random.default_rng(seed)
    S = size
    img = np.zeros((S, S, 4), np.float64)
    img[..., :3] = base_rgb
    img[..., 3] = 255
    h = _weave_height(S, seed)
    thread_shade = 0.86 + 0.28 * (h - h.min()) / max(np.ptp(h), 1e-9)
    mottle = _tileable_noise(rng, S, 8)
    fade = _tileable_noise(rng, S, 4)
    img[..., :3] *= (thread_shade * (1 + mottle * 0.07 + fade * 0.05))[..., None]
    # slightly desaturate in the fold valleys (dust / wear)
    grey = img[..., :3].mean(axis=2, keepdims=True)
    img[..., :3] = img[..., :3] * 0.92 + grey * 0.08
    img[..., :3] += rng.normal(0, 2.5, (S, S, 1))
    if trim_rgb is not None:
        for y0 in (S - 30, S - 18):
            img[y0:y0 + 6, :, :3] = np.array(trim_rgb) * thread_shade[y0:y0 + 6, :, None]
        for x in range(0, S, 32):
            img[S - 42:S - 32, x:x + 10, :3] = \
                np.array(trim_rgb) * 0.85 * thread_shade[S - 42:S - 32, x:x + 10, None]
    # colour in the name: renderer cache identity is the name, and two
    # characters may share a seed with different colours
    ref = TextureRef(name=f"fabric_v4:{name}:{seed}:"
                     + "".join(f"{int(v):02x}" for v in base_rgb),
                     array=np.clip(img, 0, 255).astype(np.uint8),
                     wrap_s="repeat", wrap_t="repeat", srgb=True)
    _CACHE[key] = ref
    return ref


def _strand_height(size, seed, clumps=90):
    key = ("strand", size, seed, clumps)
    if key in _HEIGHT_CACHE:
        return _HEIGHT_CACHE[key]
    h = _strand_height_uncached(size, seed, clumps)
    _HEIGHT_CACHE[key] = h
    return h


def _strand_height_uncached(size, seed, clumps=90):
    """Hair strand height: many vertical strands grouped in clumps, each
    strand a rounded ridge with slight waviness down its length."""
    rng = np.random.default_rng(seed * 104729 + 3)
    yy, xx = np.mgrid[0:size, 0:size]
    # clump phase per column, wandering slowly with y (strand wave)
    col_phase = rng.uniform(0, 2 * math.pi, size)
    col_phase = _blur_wrap(col_phase[None, :], 3)[0]
    wave = np.sin(yy / size * 2 * math.pi * 3 + col_phase[None, :]) * 1.5
    strand = np.sin((xx + wave) / size * 2 * math.pi * clumps)
    h = (0.5 + 0.5 * strand) ** 1.6
    clump = _tileable_noise(rng, size, 24)
    h *= 0.75 + 0.45 * (0.5 + 0.5 * clump)
    h += _blur_wrap(rng.normal(0, 1, (size, size)), 1) * 0.04
    return h


def hair_albedo_v4(name, base_rgb, seed=5, size=256):
    """Strand albedo: clump shading + per-strand value variation + a few
    lighter flyaway strands. Root-to-tip gradient is NOT baked (UV v
    direction differs per mesh); geometry displacement carries the form."""
    key = ("hair_a", name, tuple(base_rgb), seed, size)
    if key in _CACHE:
        return _CACHE[key]
    rng = np.random.default_rng(seed)
    S = size
    img = np.zeros((S, S, 4), np.float64)
    img[..., :3] = base_rgb
    img[..., 3] = 255
    h = _strand_height(S, seed)
    shade = 0.55 + 0.75 * h
    # warm/cool variation between clumps
    tint = _tileable_noise(rng, S, 12)
    img[..., :3] *= shade[..., None]
    img[..., 0] *= 1 + tint * 0.10
    img[..., 2] *= 1 - tint * 0.08
    fly = rng.random((S, S)) > 0.997
    img[fly, :3] = np.minimum(img[fly, :3] * 1.8 + 25, 255)
    img[..., :3] += rng.normal(0, 3, (S, S, 1))
    ref = TextureRef(name=f"hair_v4:{name}:{seed}:"
                     + "".join(f"{int(v):02x}" for v in base_rgb),
                     array=np.clip(img, 0, 255).astype(np.uint8),
                     wrap_s="repeat", wrap_t="repeat", srgb=True)
    _CACHE[key] = ref
    return ref


def hair_normal_texture(name, seed=5, size=256, strength=2.0):
    key = ("hair_n", name, seed, size, strength)
    if key not in _CACHE:
        rgb = height_to_normal(_strand_height(size, seed), strength)
        arr = np.dstack([rgb, np.full((size, size), 255, np.uint8)])
        _CACHE[key] = TextureRef(name=f"hair_v4n:{name}:{seed}", array=arr,
                                 wrap_s="repeat", wrap_t="repeat",
                                 srgb=False)
    return _CACHE[key]


def skin_normal_texture(name="skin", seed=11, size=256, strength=0.55):
    """Very subtle pore/fine-line normal detail. Deliberately weak: the
    V2 defect was luminance bump turning a colour mark into relief; this
    is independent of albedo and cannot amplify a blotch."""
    key = ("skin_n", name, seed, size, strength)
    if key not in _CACHE:
        rng = np.random.default_rng(seed * 15485863)
        pores = _blur_wrap(rng.normal(0, 1, (size, size)), 1)
        fine = _tileable_noise(rng, size, 32)
        h = pores * 0.35 + fine * 0.25
        rgb = height_to_normal(h, strength)
        arr = np.dstack([rgb, np.full((size, size), 255, np.uint8)])
        _CACHE[key] = TextureRef(name=f"skin_v4n:{name}:{seed}", array=arr,
                                 wrap_s="repeat", wrap_t="repeat",
                                 srgb=False)
    return _CACHE[key]


# --------------------------------------------------------------------- geometry
def wrap_torus(rx, rz, tube, centre_y=0.0, tilt_amp=0.0, tilt_phase=0.0,
               fold_amp=0.10, fold_lobes=9, seg=48, tube_seg=14,
               squash=0.78, centre=(0.0, 0.0), seed_phase=0.0):
    """One diagonal cloth wrap of a turban: an elliptical torus whose
    centreline rises/falls sinusoidally around the head (diagonal wrap,
    not a stacked lathe ring) with a flattened band cross-section and
    cloth-fold displacement of the tube radius. Returns (pos, uv, idx).

    rx/rz: centreline radii. tube: tube radius (radial); vertical tube
    radius is tube*squash so wraps read as cloth bands, not donuts.
    """
    pos, uv, idx = [], [], []
    for i in range(seg + 1):
        a = i / seg * 2 * math.pi
        ca, sa = math.cos(a), math.sin(a)
        cy = centre_y + tilt_amp * math.sin(a + tilt_phase)
        cx, cz = centre[0] + ca * rx, centre[1] + sa * rz
        # fold displacement: two harmonics, phase-shifted per wrap so
        # folds do not line up into a ribbed stack
        fold = 1.0 + fold_amp * (
            math.sin(a * fold_lobes + seed_phase)
            + 0.45 * math.sin(a * (fold_lobes + 7) - seed_phase * 1.7)) / 1.45
        tr = tube * fold
        for j in range(tube_seg + 1):
            b = j / tube_seg * 2 * math.pi
            # cross-section in (radial, vertical) plane
            radial = math.cos(b) * tr
            vert = math.sin(b) * tr * squash
            # slight cloth sag: underside of the band droops between folds
            vert -= max(0.0, -math.sin(b)) * tube * 0.12 * \
                (0.5 + 0.5 * math.sin(a * fold_lobes + seed_phase))
            pos.append((cx + ca * radial, cy + vert, cz + sa * radial))
            uv.append((i / seg * 3.0, j / tube_seg))
    for i in range(seg):
        for j in range(tube_seg):
            a0 = i * (tube_seg + 1) + j
            b0 = a0 + tube_seg + 1
            idx += [a0, b0, a0 + 1, a0 + 1, b0, b0 + 1]
    return pos, uv, idx


def thick_ribbon(top_center, width, length, frame, bend=0.25, seg_w=8,
                 seg_l=10, taper=0.82, wave=0.014, thickness=0.006,
                 twist=0.0):
    """Hanging cloth strip with real thickness: front + back faces offset
    along the local normal plus edge strips. A zero-thickness ribbon
    reads as paper/card at silhouette; this reads as cloth. Returns a
    list of (pos, uv, idx) parts for merging. frame=(side, up, forward);
    the strip hangs along -up, curving toward -forward by `bend` rad."""
    side, up, fwd = [np.asarray(v, float) for v in frame]
    top = np.asarray(top_center, float)

    def grid(offset):
        pos, uv = [], []
        for j in range(seg_l + 1):
            t = j / seg_l
            drop = -up * (length * t)
            sway = -fwd * (bend * length * t * t * 0.5)
            w = width * (1 - (1 - taper) * t) / 2
            # progressive twist so the tail does not hang like a board
            tw = twist * t
            s_dir = side * math.cos(tw) + fwd * math.sin(tw)
            n_dir = fwd * math.cos(tw) - side * math.sin(tw)
            for i in range(seg_w + 1):
                s = i / seg_w * 2 - 1
                fold = wave * math.sin(s * 3.4 + t * 4.2) * (0.3 + t)
                p = (top + drop + sway + s_dir * (s * w)
                     + n_dir * (fold + offset))
                pos.append(tuple(p))
                uv.append((i / seg_w, t))
        return pos, uv

    parts = []
    grids = []
    for offset, flip in ((thickness / 2, False), (-thickness / 2, True)):
        pos, uv = grid(offset)
        idx = []
        for j in range(seg_l):
            for i in range(seg_w):
                a = j * (seg_w + 1) + i
                b = a + seg_w + 1
                idx += [a, a + 1, b, a + 1, b + 1, b] if flip else \
                    [a, b, a + 1, a + 1, b, b + 1]
        grids.append(pos)
        parts.append((pos, uv, idx))
    # edge strips (left, right, bottom) joining front/back
    front, back = grids
    for edge in ("left", "right", "bottom"):
        if edge == "left":
            fi = [j * (seg_w + 1) for j in range(seg_l + 1)]
        elif edge == "right":
            fi = [j * (seg_w + 1) + seg_w for j in range(seg_l + 1)]
        else:
            fi = [seg_l * (seg_w + 1) + i for i in range(seg_w + 1)]
        pos = [front[k] for k in fi] + [back[k] for k in fi]
        n = len(fi)
        uv = [(k / max(n - 1, 1), 0) for k in range(n)] + \
             [(k / max(n - 1, 1), 0.05) for k in range(n)]
        idx = []
        for k in range(n - 1):
            idx += [k, k + n, k + 1, k + 1, k + n, k + n + 1]
        parts.append((pos, uv, idx))
    return parts
