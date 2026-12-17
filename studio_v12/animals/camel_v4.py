"""Camel V4 (V13 hero correction) — material fix, head detail, pacing gait.

Fixes for the imported ANM_018_Camel (only camel in the library):
  * Woven texture look: the GLB albedo/normal maps are a repeating weave
    (measured 2026-12-17: Mantle/Chest 256px, others 128px, shared normal).
    camel_materials() replaces albedo AND normal with procedural fur
    (anisotropic streak noise, clumps, guard-hair speckle) per material
    role, resolved BY NAME. Geometry/UVs untouched.
  * Tube muzzle: procedural overlays following the Head joint matrix —
    split upper lip lobes, nostril slits, mouth line, chin, eyelid rims,
    inner-ear insets, throat fringe. Subtle, toggleable (overlay=0/1/2).
  * Gait: the library Walk clip (1.303 s) is a lateral-sequence walk
    (measured swing phases Foot0 .81 / Foot1 .31 / Foot2 .08 / Foot3 .58),
    but camels PACE (same-side legs move together). pacing_overrides()
    re-phases the hind legs by +0.27 cycle by sampling their animation
    tracks at shifted times and passing exact quaternions through
    glb_loader_v3 pose(overrides=...) — no clip editing, no re-skinning
    code. Plus root roll/bob/sway (pace_root_matrix) and neck/head pitch
    bob composed into the overrides.

Measured asset facts (CPU inspection, no render, 2026-12-17):
  * Forward +Z, up +Y. Bounds x[-0.41,0.41] y[0,2.65] z[-1.32,1.58].
  * Joints: Chest(origin), Neck(0,1.60,0.60), Head(0,2.42,1.17),
    Tail(0,1.60,-0.85), Limb0..3 (0/2 = +X side, 1/3 = -X side;
    0/1 front, 2/3 hind), Shank, Foot. Rest joint frames are identity
    rotation, so head-local axes = world axes at rest.
  * Materials: Mantle, Chest, Charcoal, Cornea, Ivory, Inner ear, Honey,
    Mane (Chest/Inner ear/Mane have no prims in this GLB; overrides are
    still provided so a re-export does not break).
  * Eyes (Honey/Cornea prims) at x ±0.16, y 2.43-2.47, z 1.28-1.32.
    Muzzle tip z 1.58, y 2.33-2.41 (Charcoal). Ears x ±(0.08..0.25),
    y 2.53-2.65, z 1.07-1.18. Single hump (spine peak y 2.25 at z -0.3).
  * Foot stride (z travel) 0.479 m per 1.303 s cycle.

Import (coordinator):
    import sys
    sys.path += ["<studio>/renderer", "<studio>/asset_import",
                 "<studio>/animals"]
    from camel_v4 import (load_camel, camel_items, camel_materials,
        pacing_overrides, pace_root_matrix, gait_math, camel_saddle)
    asset = load_camel()
    items, info = camel_items(asset, t, matrix)   # pacing by default
    # move root at info["ground_speed_m_s"] along facing to avoid foot slide

Conventions match capability_tests (T/RX/RY/RZ/S duplicated; Item.name
prefixed "camel4_"). Deterministic seeds, numpy/PIL textures, cached.
No GL, no rendering here. This module does not verify the camel visually;
silhouette/hump/gait still need the coordinator's preview pass.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_STUDIO = os.path.dirname(_HERE)
for _p in (os.path.join(_STUDIO, "renderer"),
           os.path.join(_STUDIO, "asset_import")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from renderer_v3 import (ALPHA_BLEND, ALPHA_MASK, Item, Material,  # noqa: E402
                         MeshV3, TextureRef)

CAMEL_PATH = os.path.join(
    _STUDIO, "asset_import", "imported_yakhchal", "ANM_018_Camel.glb")
WALK_DURATION = 1.303          # s, measured from GLB clip
STRIDE_M = 0.479               # foot z-travel per cycle, measured
# Hind-leg phase shift converting lateral walk -> pace (measured swing
# phases; see module docstring). Both hind legs shift by the same amount.
PACE_HIND_SHIFT = 0.27         # cycles

__all__ = [
    "T", "RX", "RY", "RZ", "S", "CAMEL_PATH", "WALK_DURATION", "STRIDE_M",
    "load_camel", "camel_materials", "pacing_overrides", "pace_root_matrix",
    "gait_math", "camel_items", "camel_saddle", "item_stats",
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


def _quat_axis_angle(axis, angle):
    axis = np.asarray(axis, float)
    axis = axis / max(np.linalg.norm(axis), 1e-9)
    s = math.sin(angle / 2)
    return np.array([axis[0] * s, axis[1] * s, axis[2] * s,
                     math.cos(angle / 2)])


def _quat_mul(q1, q2):
    """Hamilton product, xyzw order (glTF convention). Applies q2 then q1
    when used as rotation composition R = R(q1) @ R(q2)."""
    x1, y1, z1, w1 = q1
    x2, y2, z2, w2 = q2
    return np.array([
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2])


def _clamp01(x):
    return np.clip(x, 0.0, 1.0)


def _lerp(a, b, f):
    return a + (b - a) * f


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


def _normal_from_height(height, strength=1.0):
    h = np.asarray(height, dtype=np.float64)
    dx = np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
    dy = np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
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


def _fur_textures(seed=43, size=512, base=(196, 158, 110),
                  dark=(150, 112, 72), light=(226, 196, 152)):
    """Procedural camel fur: anisotropic streaks (noise stretched along v
    so fibres run one way), clump mottling, guard-hair speckle. This is
    the anti-weave: no periodic grid anywhere. Tileable.
    Returns (albedo, normal) refs. UV direction of the GLB is unknown per
    prim, so streaks are kept fine enough to read as fur either way."""
    name = f"camel4_fur_{seed}_{base}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    period = 6
    gx, gz = _grid_uv(size, period)
    clump = _fbm2(gx, gz, seed=seed, octaves=5, period=period)
    # Fibre streaks: high frequency across u, low along v.
    streak = _value_noise(gx * 14, gz * 1.2, seed + 2, period=period * 14)
    streak = 0.55 * streak + 0.45 * _value_noise(
        gx * 28, gz * 2.4, seed + 3, period=period * 28)
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (size, size))
    img = np.zeros((size, size, 4), np.float64)
    tone = 0.30 + 0.45 * clump + 0.35 * streak
    img[..., :3] = _lerp(np.array(dark, float)[None, None, :],
                         np.array(light, float)[None, None, :],
                         _clamp01(tone)[..., None])
    img[..., :3] *= (0.92 + 0.14 * clump)[..., None]
    img[..., :3] += grain[..., None] * 4.5
    # Darker guard hairs + pale tips speckle.
    guard = _hash2(np.arange(size)[None, :].repeat(size, 0) // 2,
                   np.arange(size)[:, None].repeat(size, 1) // 7, seed + 7)
    img[..., :3] *= np.where(guard > 0.93, 0.78, 1.0)[..., None]
    img[..., :3] *= np.where(guard < 0.05, 1.10, 1.0)[..., None]
    img[..., 3] = 255
    height = streak * 0.7 + clump * 0.3 + grain * 0.04
    pair = (_tex(name, np.clip(img, 0, 255).astype(np.uint8)),
            _tex(name + "_n", _normal_from_height(height, 0.45)))
    _TEX_CACHE[name] = pair
    return pair


def _fringe_texture(seed=47, size=256):
    """Alpha card of hanging fur strands (throat fringe / ear tufts)."""
    name = f"camel4_fringe_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for _ in range(240):
        x0 = rng.uniform(0, size)
        ln = size * rng.uniform(0.45, 1.0)
        lean = rng.normal(0, size * 0.05)
        tone = rng.uniform(0.7, 1.1)
        col = (int(168 * tone), int(128 * tone), int(84 * tone), 255)
        pts = [(x0 + lean * (k / 5) ** 2, ln * k / 5) for k in range(6)]
        dr.line(pts, fill=col, width=3)
    ref = _tex(name, np.asarray(img), wrap="clamp")
    _TEX_CACHE[name] = ref
    return ref


# ----------------------------------------------------------------- materials
def camel_materials(seed=43):
    """{material_name: Material} overrides for ANM_018_Camel, by NAME.
    Pass as materials_by_name to pose_items()/static_items() (or use
    camel_items()). Replaces woven albedo+normal with procedural fur;
    eyes get glossy clearcoat; charcoal (nose/hooves) stays dark."""
    fur_albedo, fur_normal = _fur_textures(seed)
    chest_albedo, chest_normal = _fur_textures(
        seed + 1, base=(214, 186, 146), dark=(178, 148, 108),
        light=(238, 220, 188))
    mane_albedo, mane_normal = _fur_textures(
        seed + 2, base=(110, 78, 48), dark=(76, 52, 32),
        light=(146, 110, 72))

    def fur(albedo, normal, rough=0.96):
        return Material(color="#ffffff", roughness=rough, texture=albedo,
                        normal_texture=normal, normal_strength=0.5,
                        tex_repeat=(2.0, 2.0), bump_strength=0.0,
                        translucency=0.08, name="camel4_fur")

    return {
        "Mantle": fur(fur_albedo, fur_normal),
        "Chest": fur(chest_albedo, chest_normal),
        "Mane": fur(mane_albedo, mane_normal, rough=1.0),
        "Charcoal": Material(color="#4a3a2e", roughness=0.72,
                             texture=mane_albedo,
                             normal_texture=mane_normal,
                             normal_strength=0.35, tex_repeat=(2.0, 2.0),
                             name="camel4_charcoal"),
        "Cornea": Material(color="#17100b", roughness=0.08,
                           clearcoat=1.0, clearcoat_roughness=0.05,
                           fresnel_strength=1.3, spec_boost=2.0,
                           reflect_strength=1.5, name="camel4_cornea"),
        "Honey": Material(color="#6e4416", roughness=0.22, clearcoat=0.8,
                          fresnel_strength=1.1, spec_boost=1.6,
                          name="camel4_iris"),
        "Ivory": Material(color="#e8dcc0", roughness=0.55,
                          name="camel4_teeth"),
        "Inner ear": Material(color="#b98a72", roughness=0.9,
                              texture=chest_albedo,
                              normal_texture=chest_normal,
                              normal_strength=0.3, name="camel4_inner_ear"),
    }


def load_camel(path=None):
    """Load the library camel via glb_loader_v3 (CPU only)."""
    import glb_loader_v3
    return glb_loader_v3.load_glb_v3(path or CAMEL_PATH)


# ---------------------------------------------------------------------- gait
def gait_math(phase):
    """Pure pacing-gait math for coordinator/procedural use.
    phase: 0..1 cycle. Returns dict: leg_phase {0..3} (0/2 = +X side,
    1/3 = -X side, 0/1 front, 2/3 hind; same-side legs share phase =
    pace), root_roll_rad, root_yaw_rad, bob_m, sway_m, head_pitch_rad,
    head_bob_m. Amplitudes are conservative starting points for preview
    tuning, not measured camel biomechanics."""
    p = phase % 1.0
    w = 2 * math.pi * p
    return {
        "leg_phase": {0: p, 2: p, 1: (p + 0.5) % 1.0, 3: (p + 0.5) % 1.0},
        "root_roll_rad": 0.028 * math.sin(w),          # weight sway
        "root_yaw_rad": 0.018 * math.sin(w + 0.6),
        "bob_m": 0.022 * math.sin(2 * w + 0.4),        # twice per cycle
        "sway_m": 0.030 * math.sin(w),                 # lateral shift
        "head_pitch_rad": 0.045 * math.sin(w - 0.9),
        "head_bob_m": 0.020 * math.sin(w - 0.9),
        "neck_pitch_rad": 0.030 * math.sin(w - 0.6),
    }


def pace_root_matrix(t, duration=WALK_DURATION, base=None):
    """Root sway matrix for pacing at time t: roll/yaw/bob/lateral sway
    about the ground origin. Coordinator: matrix = placement @
    pace_root_matrix(t) — or pass gait='pace' to camel_items(), which
    applies it internally. Feet will slide slightly with roll; amplitude
    is small (<=1.6 deg) by design."""
    g = gait_math(t / duration)
    m = T(g["sway_m"], g["bob_m"], 0) @ RZ(g["root_roll_rad"]) \
        @ RY(g["root_yaw_rad"])
    return m if base is None else base @ m


def pacing_overrides(asset, t, duration=None, head_bob=True):
    """{node_name: (quat_xyzw, blend)} overrides converting the library
    Walk clip to a pace at time t.

    Method: for each leg node (Limb/Shank/Foot), sample its rotation
    track at t + shift (hind legs +PACE_HIND_SHIFT cycles, front legs
    unshifted) and override with blend=1.0 (exact sampled quaternion).
    Neck/Head sampled at t, then composed with small pitch-bob quats.
    Tail sampled at t + 0.1 cycle for lag. Requires asset.clips['Walk']
    tracks (verified present); raises KeyError listing clips otherwise.
    Pass to asset.pose_items('Walk', t, matrix, overrides=..., 
    overrides_key=('pace', round(t,3))) — note PoseCache keying: use
    cached=False or a time-varying overrides_key, else the cache returns
    a stale pose (camel_items handles this)."""
    if "Walk" not in asset.clips:
        raise KeyError(f"camel asset has no Walk clip; clips="
                       f"{list(asset.clips)}")
    clip = asset.clips["Walk"]
    duration = duration or clip.duration
    tracks = {}
    for track in clip.tracks:
        if track.path == "rotation":
            tracks[asset.node_names[track.node]] = track
    overrides = {}
    leg_shift = {0: 0.0, 1: 0.0, 2: PACE_HIND_SHIFT, 3: PACE_HIND_SHIFT}
    for leg, shift in leg_shift.items():
        for part in ("Limb", "Shank", "Foot"):
            name = f"{part}{leg}"
            track = tracks.get(name)
            if track is None:
                continue
            tt = (t + shift * duration) % duration
            overrides[name] = (np.asarray(track.sample(tt), float), 1.0)
    g = gait_math(t / duration)
    for name, pitch in (("Neck", g["neck_pitch_rad"]),
                        ("Head", g["head_pitch_rad"])):
        track = tracks.get(name)
        if track is None:
            continue
        q = np.asarray(track.sample(t % duration), float)
        if head_bob:
            # Pitch about local X (identity rest frame; +X pitch = nose
            # down). Compose in parent space: q_total = q_bob * q_clip.
            q = _quat_mul(_quat_axis_angle((1, 0, 0), pitch), q)
        overrides[name] = (q, 1.0)
    if "Tail" in tracks:
        tt = (t + 0.1 * duration) % duration
        overrides["Tail"] = (np.asarray(tracks["Tail"].sample(tt), float),
                             1.0)
    return overrides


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


def _ellipsoid_part(center, radii, seg=12, rings=8, rot=None):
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
            q = j * (seg + 1) + i
            b = q + seg + 1
            idx += (q, b, q + 1, q + 1, b, b + 1)
    return np.asarray(pos), np.asarray(uv), np.asarray(idx, np.uint32)


def _tube_part(points, radii, seg=8):
    pts = [np.asarray(p, float) for p in points]
    pos, uv, idx = [], [], []
    for j, c in enumerate(pts):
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
            uv.append((i / seg, j / max(len(pts) - 1, 1)))
    ring = seg + 1
    for j in range(len(pts) - 1):
        for i in range(seg):
            q = j * ring + i
            b = q + ring
            idx += (q, q + 1, b, q + 1, b + 1, b)
    return np.asarray(pos), np.asarray(uv), np.asarray(idx, np.uint32)


def _card_part(center, w, h, rot):
    """Alpha card centred at `center`, oriented by 3x3 rot (local XY)."""
    pos, uv = [], []
    for (lx, ly, uu, vv) in [(-w/2, -h/2, 0, 0), (w/2, -h/2, 1, 0),
                             (w/2, h/2, 1, 1), (-w/2, h/2, 0, 1)]:
        pos.append(tuple(np.asarray(center, float)
                         + rot @ np.array([lx, ly, 0.0])))
        uv.append((uu, vv))
    return np.asarray(pos), np.asarray(uv), np.asarray([0, 1, 2, 0, 2, 3],
                                                       np.uint32)


def _head_overlay_items(head_matrix, level=2, seed=43):
    """Muzzle/eye/ear detail in HEAD-LOCAL space, placed by head_matrix
    (world = placement @ pose.joint_matrices['Head']). Coordinates from
    measured prim bounds relative to Head joint (0, 2.42, 1.17):
    muzzle tip local (0, -0.05, 0.41), eyes (±0.14, 0.03, 0.13),
    ears (±0.16, 0.17, -0.05). level 1 = muzzle only, 2 = + eyes/ears."""
    fur_albedo, fur_normal = _fur_textures(seed)
    m_fur = Material(color="#e6d2b2", roughness=0.97, texture=fur_albedo,
                     normal_texture=fur_normal, normal_strength=0.4,
                     name="camel4_muzzle_fur")
    m_skin = Material(color="#8a6a52", roughness=0.78,
                      texture=fur_albedo, normal_texture=fur_normal,
                      normal_strength=0.3, name="camel4_muzzle_skin")
    m_dark = Material(color="#33241a", roughness=0.65,
                      name="camel4_nostril")
    items = []
    # Split upper lip: two lobes either side of the philtrum groove —
    # the feature that breaks the "tube" read.
    lip_parts = []
    for sgn in (-1, 1):
        lip_parts.append(_ellipsoid_part(
            (sgn * 0.045, -0.085, 0.385), (0.052, 0.042, 0.075),
            seg=12, rings=8, rot=RY(sgn * 0.35)[:3, :3]))
    # Nose bridge pad + chin.
    lip_parts.append(_ellipsoid_part((0, -0.015, 0.375),
                                     (0.075, 0.055, 0.09), seg=12, rings=8))
    lip_parts.append(_ellipsoid_part((0, -0.155, 0.33),
                                     (0.055, 0.04, 0.07), seg=10, rings=7))
    items.append(Item(_merge_parts(lip_parts, "camel4_lips"), m_skin,
                      head_matrix, name="camel4_lips"))
    # Nostril slits: dark flattened ellipsoids angled on the nose front.
    nos_parts = []
    for sgn in (-1, 1):
        rot = (RY(sgn * 0.55) @ RZ(sgn * 0.5))[:3, :3]
        nos_parts.append(_ellipsoid_part(
            (sgn * 0.048, -0.028, 0.442), (0.016, 0.034, 0.012),
            seg=9, rings=6, rot=rot))
    # Mouth line: thin dark tube curving under the lip lobes.
    mouth_pts = [(-0.085, -0.125, 0.36), (-0.045, -0.142, 0.405),
                 (0, -0.132, 0.425), (0.045, -0.142, 0.405),
                 (0.085, -0.125, 0.36)]
    nos_parts.append(_tube_part(mouth_pts, [0.006] * 5, seg=6))
    items.append(Item(_merge_parts(nos_parts, "camel4_nostrils"), m_dark,
                      head_matrix, name="camel4_nostrils"))
    if level >= 2:
        # Eyelid rims: torus-ish tube rings around the existing eyes,
        # tilted to the head sides; plus brow ridge pads.
        lid_parts = []
        for sgn in (-1, 1):
            centre = np.array([sgn * 0.148, 0.032, 0.132])
            ring_pts = []
            for k in range(13):
                a = k / 12 * 2 * math.pi
                # Ring in the YZ plane (facing ±X), slightly oval.
                ring_pts.append(tuple(centre + np.array(
                    [0, 0.036 * math.sin(a), 0.042 * math.cos(a)])))
            lid_parts.append(_tube_part(ring_pts, [0.011] * 13, seg=6))
            lid_parts.append(_ellipsoid_part(
                (sgn * 0.135, 0.085, 0.125), (0.035, 0.028, 0.075),
                seg=10, rings=7, rot=RX(0.2)[:3, :3]))
        items.append(Item(_merge_parts(lid_parts, "camel4_eyelids"),
                          m_fur, head_matrix, name="camel4_eyelids"))
        # Inner-ear insets + fur tuft cards.
        m_inner = Material(color="#c09a80", roughness=0.92,
                           name="camel4_inner_ear_overlay")
        ear_parts = []
        for sgn in (-1, 1):
            ear_parts.append(_ellipsoid_part(
                (sgn * 0.165, 0.175, -0.045), (0.028, 0.062, 0.05),
                seg=10, rings=7, rot=RZ(sgn * -0.35)[:3, :3]))
        items.append(Item(_merge_parts(ear_parts, "camel4_inner_ears"),
                          m_inner, head_matrix, name="camel4_inner_ears"))
        m_fringe = Material(color="#ffffff", roughness=1.0,
                            texture=_fringe_texture(seed + 4),
                            alpha_mode=ALPHA_MASK, alpha_test=0.4,
                            double_sided=True, name="camel4_fringe")
        tuft_parts = []
        for sgn in (-1, 1):
            rot = (RY(sgn * 0.5) @ RX(0.4))[:3, :3]
            tuft_parts.append(_card_part(
                (sgn * 0.17, 0.20, -0.05), 0.13, 0.16, rot))
        items.append(Item(_merge_parts(tuft_parts, "camel4_ear_tufts"),
                          m_fringe, head_matrix, cast_shadow=False,
                          name="camel4_ear_tufts"))
    return items


def _throat_fringe_items(neck_matrix, seed=43):
    """Hanging fur fringe cards along the neck underside (camel throat
    mane), placed by the Neck joint matrix. Neck local: joint at
    (0,1.60,0.60) world-rest; head direction is +Y/+Z diagonal."""
    m_fringe = Material(color="#e8d8bc", roughness=1.0,
                        texture=_fringe_texture(seed + 4),
                        alpha_mode=ALPHA_MASK, alpha_test=0.4,
                        double_sided=True, name="camel4_fringe")
    parts = []
    rng = np.random.default_rng(seed)
    for i in range(7):
        f = i / 6
        # Along the front of the neck from chest toward head (local).
        centre = np.array([rng.normal(0, 0.02), 0.05 + 0.72 * f,
                           0.30 + 0.38 * f])
        rot = (RX(-0.65) @ RY(rng.uniform(-0.25, 0.25)))[:3, :3]
        parts.append(_card_part(centre, 0.34, 0.42, rot))
    return [Item(_merge_parts(parts, "camel4_throat_fringe"), m_fringe,
                 neck_matrix, cast_shadow=False,
                 name="camel4_throat_fringe")]


# -------------------------------------------------------------------- saddle
def _blanket_texture(seed=51, size=256):
    """Woven saddle blanket: striped bands + diamond motif (intentionally
    woven — it is cloth, unlike the fur)."""
    name = f"camel4_blanket_{seed}"
    if name in _TEX_CACHE:
        return _TEX_CACHE[name]
    u = (np.arange(size) + 0.5) / size
    v = (np.arange(size) + 0.5) / size
    gu, gv = np.meshgrid(u, v)
    bands = np.floor(gv * 7) % 3
    palette = np.array([[146.0, 52.0, 40.0], [196.0, 150.0, 84.0],
                        [74.0, 84.0, 96.0]])
    img = np.zeros((size, size, 4), np.float64)
    img[..., :3] = palette[bands.astype(int)]
    diamond = (np.abs(((gu * 6) % 1) - 0.5)
               + np.abs(((gv * 7) % 1) - 0.5)) < 0.22
    img[..., :3] = np.where(diamond[..., None],
                            np.array([232.0, 216.0, 182.0])[None, None, :],
                            img[..., :3])
    rng = np.random.default_rng(seed)
    img[..., :3] += rng.normal(0, 5, (size, size, 1))
    img[..., 3] = 255
    ref = _tex(name, np.clip(img, 0, 255).astype(np.uint8), wrap="clamp")
    _TEX_CACHE[name] = ref
    return ref


def camel_saddle(matrix=None, seed=51):
    """Saddle blanket + girth rope + pack frame, in camel-local space
    (hump peak ~(0, 2.25, -0.3)); place with the same matrix as the camel
    (including pace sway) so it rides the body. Returns list[Item]."""
    # Blanket: draped grid over the hump, edges hanging down the flanks.
    nx, nz = 16, 12
    pos, uv, idx = [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            fx, fz = i / nx, j / nz
            x = (fx - 0.5) * 1.05
            z = -0.30 + (fz - 0.5) * 0.95
            drape = math.cos((fx - 0.5) * math.pi) ** 1.4
            y = 1.62 + 0.72 * drape - 0.10 * abs(fz - 0.5) * 2
            pos.append((x, y, z))
            uv.append((fx, fz))
    for j in range(nz):
        for i in range(nx):
            q = j * (nx + 1) + i
            b = q + nx + 1
            idx += (q, b, q + 1, q + 1, b, b + 1)
    blanket = _mesh(pos, _smooth_normals(pos, idx), uv, idx,
                    "camel4_blanket")
    m_blanket = Material(color="#ffffff", roughness=0.95,
                         texture=_blanket_texture(seed), bump_strength=0.4,
                         double_sided=True, name="camel4_blanket")
    items = [Item(blanket, m_blanket, np.eye(4), name="camel4_blanket")]
    # Girth rope around the barrel + chest strap.
    m_rope = Material(color="#8a6f4c", roughness=1.0, name="camel4_rope")
    rope_parts = []
    for (gz, ry_, rz_) in [(-0.30, 0.78, 0.46), (0.42, 0.72, 0.44)]:
        pts = []
        for k in range(25):
            a = k / 24 * 2 * math.pi
            pts.append((rz_ * math.sin(a), 1.62 + ry_ * math.cos(a), gz))
        rope_parts.append(_tube_part(pts, [0.022] * 25, seg=6))
    items.append(Item(_merge_parts(rope_parts, "camel4_girth"), m_rope,
                      np.eye(4), name="camel4_girth"))
    # Wooden pack frame (two crossed poles each side + top bar).
    m_wood = Material(color="#7a5a3c", roughness=0.92, bump_strength=0.4,
                      name="camel4_frame_wood")
    frame_parts = []
    for sgn in (-1, 1):
        frame_parts.append(_tube_part(
            [(sgn * 0.30, 2.02, -0.62), (sgn * 0.30, 2.52, -0.30),
             (sgn * 0.30, 2.02, 0.02)], [0.03, 0.03, 0.03], seg=7))
    frame_parts.append(_tube_part([(-0.34, 2.50, -0.30), (0.34, 2.50, -0.30)],
                                  [0.032, 0.032], seg=7))
    items.append(Item(_merge_parts(frame_parts, "camel4_pack_frame"),
                      m_wood, np.eye(4), name="camel4_pack_frame"))
    if matrix is not None:
        for it in items:
            it.matrix = matrix @ it.matrix
    return items


# ------------------------------------------------------------------ assembly
def camel_items(asset, t=0.0, matrix=None, gait="pace", overlay=2,
                saddle=False, seed=43):
    """Posed camel items with V4 materials + overlays.

    gait: 'pace' (re-phased hind legs + root sway + head bob, default),
          'walk' (library clip as-is), 'stand' (rest pose, Look clip
          head motion if t>0 via 'look'), 'look'.
    overlay: 0 none, 1 muzzle, 2 muzzle+eyes/ears+throat fringe.
    Returns (items, info) where info has ground_speed_m_s (move the root
    at this speed along facing to minimise foot slide), joint_positions
    (camel-local), phase, duration. PoseCache is bypassed for 'pace'
    (overrides are time-varying; caching them needs a time key)."""
    matrix = np.eye(4) if matrix is None else np.asarray(matrix, float)
    mats = camel_materials(seed)
    duration = WALK_DURATION
    if gait == "pace":
        overrides = pacing_overrides(asset, t)
        root = matrix @ pace_root_matrix(t, duration)
        items, pose = asset.pose_items("Walk", t, root, cached=False,
                                       overrides=overrides,
                                       materials_by_name=mats)
        phase = (t / duration) % 1.0
        speed = STRIDE_M / duration / 0.62   # stance-fraction corrected
    elif gait == "walk":
        items, pose = asset.pose_items("Walk", t, matrix,
                                       materials_by_name=mats)
        phase = (t / duration) % 1.0
        speed = STRIDE_M / duration / 0.62
    elif gait in ("stand", "look"):
        clip = "Look" if gait == "look" and "Look" in asset.clips else None
        items, pose = asset.pose_items(clip, t, matrix, cached=False,
                                       materials_by_name=mats)
        phase, speed = 0.0, 0.0
        root = matrix
    else:
        raise ValueError(f"gait must be pace|walk|stand|look, got {gait!r}")
    if gait != "pace":
        root = matrix
    for it in items:
        if not it.name:
            it.name = "camel4_body"
    if overlay:
        head_m = root @ pose.joint_matrices["Head"]
        items += _head_overlay_items(head_m, level=overlay, seed=seed)
        if overlay >= 2:
            neck_m = root @ pose.joint_matrices["Neck"]
            items += _throat_fringe_items(neck_m, seed=seed)
    if saddle:
        items += camel_saddle(matrix=root, seed=seed + 8)
    info = {
        "ground_speed_m_s": speed,
        "phase": phase,
        "duration": duration,
        "joint_positions": pose.joint_positions,
        "gait": gait,
        "note": "speed = stride/duration/stance_fraction(0.62 est.); "
                "verify foot slide in preview and tune",
    }
    return items, info


def item_stats(items):
    return len(items), sum(it.mesh.tri_count for it in items)


# ---------------------------------------------------------------- self-test
def _self_test():
    import hashlib

    # Pure-math checks (no asset needed).
    g0 = gait_math(0.0)
    assert g0["leg_phase"][0] == g0["leg_phase"][2], "pace: same-side sync"
    assert abs(g0["leg_phase"][1] - 0.5) < 1e-9
    q = _quat_mul(_quat_axis_angle((1, 0, 0), 0.3),
                  _quat_axis_angle((0, 1, 0), -0.2))
    assert abs(np.linalg.norm(q) - 1) < 1e-9
    fur, _ = _fur_textures(43)
    tex_hash = hashlib.sha256(np.asarray(fur.array).tobytes()) \
        .hexdigest()[:12]
    mats = camel_materials()
    assert set(mats) == {"Mantle", "Chest", "Charcoal", "Cornea", "Ivory",
                         "Inner ear", "Honey", "Mane"}
    assert mats["Mantle"].bump_strength == 0.0
    assert mats["Cornea"].clearcoat > 0.5

    if not os.path.exists(CAMEL_PATH):
        print(f"camel_v4 self-test OK (math only; asset missing): "
              f"fur_tex_hash={tex_hash}")
        return
    asset = load_camel()
    assert "Walk" in asset.clips

    def check(items, label):
        assert items, label
        for it in items:
            pos = np.asarray(it.mesh.pos, float)
            assert np.isfinite(pos).all(), (label, it.name)
            assert np.isfinite(np.asarray(it.mesh.norm, float)).all()
            assert np.asarray(it.mesh.idx).max() < len(pos)
        return item_stats(items)

    # Gait phase verification on CPU: swing (max foot height) phases.
    def swing_phases(gait):
        dur = WALK_DURATION
        feet = {i: [] for i in range(4)}
        for k in range(52):
            t = dur * k / 52
            if gait == "pace":
                _, pose = asset.pose_items(
                    "Walk", t, cached=False,
                    overrides=pacing_overrides(asset, t))
            else:
                _, pose = asset.pose_items("Walk", t, cached=False)
            for i in range(4):
                feet[i].append(pose.joint_positions[f"Foot{i}"][1])
        return {i: int(np.argmax(feet[i])) / 52 for i in range(4)}

    walk_ph = swing_phases("walk")
    pace_ph = swing_phases("pace")

    def phase_diff(a, b):
        d = abs(a - b) % 1.0
        return min(d, 1 - d)

    # Pace: same-side feet swing together (0 with 2, 1 with 3), opposite
    # sides half a cycle apart. Walk must NOT satisfy this (regression
    # guard proving the override actually changed the gait).
    assert phase_diff(pace_ph[0], pace_ph[2]) < 0.08, pace_ph
    assert phase_diff(pace_ph[1], pace_ph[3]) < 0.08, pace_ph
    assert phase_diff(pace_ph[0], pace_ph[1]) > 0.35, pace_ph
    assert phase_diff(walk_ph[0], walk_ph[2]) > 0.15, walk_ph

    items, info = camel_items(asset, t=0.45, matrix=T(2, 0, 3) @ RY(0.5),
                              gait="pace", overlay=2, saddle=True)
    stats = check(items, "camel_pace")
    names = [it.name for it in items]
    for expected in ("camel4_lips", "camel4_nostrils", "camel4_eyelids",
                     "camel4_throat_fringe", "camel4_blanket"):
        assert expected in names, expected
    assert 0.4 < info["ground_speed_m_s"] < 0.8, info
    stand, _ = camel_items(asset, gait="stand", overlay=1)
    check(stand, "camel_stand")
    print(f"camel_v4 self-test OK: fur_tex_hash={tex_hash} "
          f"walk_swing={ {k: round(v, 2) for k, v in walk_ph.items()} } "
          f"pace_swing={ {k: round(v, 2) for k, v in pace_ph.items()} } "
          f"items={stats} speed={info['ground_speed_m_s']:.2f} m/s")


if __name__ == "__main__":
    _self_test()
