"""Clothing V3 (V12 studio) — garments, headwear, beard.

Two garment routes, per HUMAN_CLOTHING_AUDIT.md §4 and YAKHCHAL_CANDIDATES.md:

1. Skinned library garments (CLO_039 Persian robe / CLO_040 tunic).
   Measured 2026-12-16: their skeleton is name-for-name identical to the
   HUM_IND_001/002 hosts (same 20 joints, same hierarchy, identity rest
   rotations, Walk rotations within 2.45 deg), only bone lengths differ
   (garment host ~0.93x HUM_IND_001). So the correct fit is SHARED-POSE
   skinning: garment verts skinned with the HOST's posed joint matrices
   and the garment's own inverse-bind matrices. That stretches the garment
   onto the host's proportions instead of leaving it at its tailored size
   (which would sit ~6 cm low on HUM_IND_001 and poke through).
   `skin_prims(..., mode="shared")` does this; `garment_fit_report()`
   quantifies the match. A `mode="delta"` retarget (host joint delta
   rotations applied to garment rest pose, via a canonical bone map) is
   provided for mismatched rigs (e.g. MPFB2) but is approximate — the
   character builder falls back to the procedural tunic there by default.

2. Procedural fold tunic V3 (fallback / MPFB2 route), fixing V2 defects:
   - rings follow the spine joint chain (position + orientation), not a
     fixed-y profile offset by pelvis x/z (audit §3.5);
   - sleeves/trousers are ONE continuous capped bent tube each with a
     smooth radius profile and a joint bulge ring >= neighbouring radii —
     no uncapped tube + undersized sphere pinch at knee/elbow (§3.4);
   - hem/collar/sleeve/trouser openings fold inward (inner return rings)
     so openings never read as hollow shells;
   - sash parented to the pelvis frame, knot + hanging ends included.

Headwear (turban/scarf/cap) and beard are sized from MEASURED head bounds
(head-weighted body verts) and oriented by the head joint matrix delta
from rest — not fixed radii/tilts (audit §3.1: V2 turban was ~0.29 m wide
on a ~0.17 m head and ignored head pitch/yaw).

All procedural meshes are built in character-local space for one pose and
returned as renderer_v3 Items with dynamic=True (transient VAO). Headwear/
beard meshes are static in head-local space; only their item matrix moves.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "renderer"))
sys.path.insert(0, os.path.join(_HERE, "..", "asset_import"))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from renderer_v3 import Item, Material, MeshV3, TextureRef  # noqa: E402
from glb_loader_v3 import trs_matrix  # noqa: E402
import fabric_v4 as fab4  # noqa: E402  (V13 hero correction surface detail)

# --------------------------------------------------------------------- math
def _norm(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def _frame(tangent, forward_hint=(0, 0, 1)):
    """Orthonormal (side, up=tangent, forward) frame for a spine/tube ring."""
    up = _norm(tangent)
    fwd = np.asarray(forward_hint, float)
    fwd = fwd - up * np.dot(fwd, up)
    if np.linalg.norm(fwd) < 1e-6:
        fwd = np.array([0.0, 0, 1]) - up * up[2]
    fwd = _norm(fwd)
    side = _norm(np.cross(up, fwd))
    fwd = _norm(np.cross(side, up))
    return side, up, fwd


def _smooth_normals(pos, idx):
    pos = np.asarray(pos, float)
    idx = np.asarray(idx).reshape(-1, 3)
    norm = np.zeros_like(pos)
    tri = pos[idx]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for k in range(3):
        np.add.at(norm, idx[:, k], fn)
    ln = np.linalg.norm(norm, axis=1, keepdims=True)
    norm = norm / np.maximum(ln, 1e-12)
    norm[ln[:, 0] < 1e-12] = (0, 1, 0)
    return norm.astype(np.float32)


def _mesh(pos, uv, idx, name):
    pos = np.asarray(pos, np.float32).reshape(-1, 3)
    return MeshV3(pos, _smooth_normals(pos, idx),
                  np.asarray(uv, np.float32).reshape(-1, 2),
                  np.asarray(idx, np.uint32).reshape(-1), name=name)


def _merge(parts, name):
    """Merge [(pos, uv, idx), ...] into one MeshV3."""
    pos, uv, idx, base = [], [], [], 0
    for p, u, i in parts:
        p = np.asarray(p, float).reshape(-1, 3)
        pos.append(p)
        uv.append(np.asarray(u, float).reshape(-1, 2))
        idx.append(np.asarray(i, np.int64).reshape(-1) + base)
        base += len(p)
    return _mesh(np.vstack(pos), np.vstack(uv), np.concatenate(idx), name)


# --------------------------------------------------------------------- textures
def _blur2d(img, radius):
    """Box blur (H,W,...) via cumulative sums; radius in px."""
    if radius < 1:
        return img
    out = img.astype(np.float64)
    for axis in (0, 1):
        pad = [(0, 0)] * out.ndim
        pad[axis] = (radius, radius)
        p = np.pad(out, pad, mode="edge")
        c = np.cumsum(p, axis=axis)
        c = np.pad(c, [(1, 0) if i == axis else (0, 0)
                       for i in range(out.ndim)], mode="constant")
        hi = [slice(None)] * out.ndim
        lo = [slice(None)] * out.ndim
        hi[axis] = slice(2 * radius + 1, None)
        lo[axis] = slice(None, -(2 * radius + 1))
        out = (c[tuple(hi)] - c[tuple(lo)]) / (2 * radius + 1)
    return out


_TEX_CACHE = {}


def fabric_texture(name, base_rgb, seed=3, size=256, trim_rgb=None):
    """Procedural woven fabric albedo (V4: thread shading matched to the
    normal-map weave + dye mottling; see fabric_v4). Cached there."""
    return fab4.fabric_albedo_v4(name, base_rgb, seed=seed, size=size,
                                 trim_rgb=trim_rgb)


def hair_texture(name, base_rgb, seed=5, size=256):
    """Strand-clump hair/beard albedo (V4; see fabric_v4)."""
    return fab4.hair_albedo_v4(name, base_rgb, seed=seed, size=size)


def fabric_material(name, base_rgb, seed=3, trim_rgb=None, roughness=0.94,
                    bump=0.35, translucency=0.08, tex_repeat=(2, 2)):
    """Cloth material with a real tangent-space normal map (renderer_v3
    normal_texture slot). NOTE: the shader skips luminance bump when a
    normal texture is present, so bump_strength is set 0 here instead of
    carrying a dead parameter; `bump` now scales normal_strength."""
    return Material(color="#ffffff", roughness=roughness,
                    texture=fabric_texture(name, base_rgb, seed,
                                           trim_rgb=trim_rgb),
                    normal_texture=fab4.fabric_normal_texture(name, seed),
                    normal_strength=max(0.15, min(1.2, bump * 1.8)),
                    tex_repeat=tex_repeat, bump_strength=0.0,
                    translucency=translucency, double_sided=True,
                    name=name)


def hair_material(name, base_rgb, seed=5, roughness=0.96,
                  tex_repeat=(3, 2)):
    """Hair/beard material: strand albedo + strand normal map."""
    return Material(color="#ffffff", roughness=roughness,
                    texture=hair_texture(name, base_rgb, seed),
                    normal_texture=fab4.hair_normal_texture(name, seed),
                    normal_strength=0.85, tex_repeat=tex_repeat,
                    bump_strength=0.0, double_sided=True, name=name)


# --------------------------------------------------------------------- primitives
def lathe(profile, seg=36, ellipse=(1.0, 1.0), fold_amp=0.0, fold_lobes=9,
          fold_twist=0.0, name="lathe"):
    """Surface of revolution. profile = [(radius, y), ...] bottom->top.

    Elliptical cross-section (rx scale, rz scale); optional sinusoidal
    fold displacement growing where the caller bakes it into the profile
    via per-station amplitude — here fold_amp is a scalar or per-station.
    Returns (pos, uv, idx) for _merge, or a MeshV3 if name given alone.
    """
    prof = [(float(r), float(y)) for r, y in profile]
    amps = (list(fold_amp) if isinstance(fold_amp, (list, tuple, np.ndarray))
            else [float(fold_amp)] * len(prof))
    pos, uv, idx = [], [], []
    for j, (r, y) in enumerate(prof):
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            fold = 1.0 + (amps[j] / max(r, 0.01)) * (
                math.sin(a * fold_lobes + y * fold_twist)
                + 0.35 * math.sin(a * (fold_lobes + 8) - y * fold_twist * 1.7))
            pos.append((math.cos(a) * r * ellipse[0] * fold, y,
                        math.sin(a) * r * ellipse[1] * fold))
            uv.append((i / seg, j / max(len(prof) - 1, 1)))
    for j in range(len(prof) - 1):
        for i in range(seg):
            a = j * (seg + 1) + i
            b = a + seg + 1
            idx += [a, b, a + 1, a + 1, b, b + 1]
    return pos, uv, idx


def _rings_mesh(centers, radii, frames, seg=20, cap_start=False,
                cap_end=False, fold_amp=0.0, fold_lobes=7, name="tube",
                v_scale=1.0, fold_amps=None, fold_twist=0.7):
    """Tube through ring stations. radii = [(rx, rz), ...] per station.

    Caps are inward-folded return rings + centre fan, so openings read as
    cloth hems, not hollow shells (audit §3.4 uncapped-tube defect).
    """
    centers = [np.asarray(c, float) for c in centers]
    stations = list(zip(centers, radii, frames))
    if cap_start:
        c, (rx, rz), fr = stations[0]
        inward = fr[1] * min(rx, rz) * 0.9
        stations = [(c + inward, (rx * 0.82, rz * 0.82), fr),
                    (c + inward * 0.35, (rx * 0.97, rz * 0.97), fr)] + stations
    if cap_end:
        c, (rx, rz), fr = stations[-1]
        inward = fr[1] * min(rx, rz) * 0.9
        stations = stations + [(c - inward * 0.35, (rx * 0.97, rz * 0.97), fr),
                               (c - inward, (rx * 0.82, rz * 0.82), fr)]
    pos, uv, idx = [], [], []
    n = len(stations)
    # per-station fold amplitude (V4: hem folds stronger than collar —
    # previously a scalar mean was used and the profile amps were lost).
    # Cap return stations inherit the nearest end amp, damped.
    if fold_amps is None:
        amps = [fold_amp] * n
    else:
        amps = list(fold_amps)
        if cap_start:
            amps = [amps[0] * 0.4, amps[0] * 0.7] + amps
        if cap_end:
            amps = amps + [amps[-1] * 0.7, amps[-1] * 0.4]
        amps = (amps + [fold_amp] * n)[:n]
    for j, (c, (rx, rz), (side, up, fwd)) in enumerate(stations):
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            fold = 1.0 + amps[j] * (
                math.sin(a * fold_lobes + j * fold_twist)
                + 0.35 * math.sin(a * (fold_lobes + 6) - j * fold_twist * 1.6)) / 1.35
            p = c + side * (math.cos(a) * rx * fold) \
                + fwd * (math.sin(a) * rz * fold)
            pos.append(tuple(p))
            uv.append((i / seg, j / max(n - 1, 1) * v_scale))
    for j in range(n - 1):
        for i in range(seg):
            a = j * (seg + 1) + i
            b = a + seg + 1
            idx += [a, b, a + 1, a + 1, b, b + 1]
    # centre fans closing the folded caps
    def fan(station, ring_base, flip):
        c = station[0]
        ci = len(pos)
        pos.append(tuple(c))
        uv.append((0.5, 0.5))
        for i in range(seg):
            if flip:
                idx.extend([ci, ring_base + i + 1, ring_base + i])
            else:
                idx.extend([ci, ring_base + i, ring_base + i + 1])
    if cap_start:
        fan(stations[0], 0, flip=True)
    if cap_end:
        fan(stations[-1], (n - 1) * (seg + 1), flip=False)
    return pos, uv, idx


def bent_tube(points, radius_profile, seg=18, cap_start=True, cap_end=True,
              samples_per_span=5, fold_amp=0.012, name="bent_tube",
              wrinkle_amp=0.030):
    """Continuous tube along a joint polyline (shoulder-elbow-wrist etc).

    radius_profile: [(t_along_whole_tube 0..1, radius), ...] — interpolated
    smoothly (Catmull-Rom-ish via cosine easing between keys) so the
    silhouette never pinches; callers put a bulge key at the joint with
    radius >= both neighbours. Path is smoothed with a quadratic Bezier
    through each interior joint (control = joint, ends = span midpoints),
    giving smooth bend segments instead of a kink + sphere.
    Returns MeshV3 in character-local space.
    """
    pts = [np.asarray(p, float) for p in points]
    # Catmull-Rom centreline through the joints, sampled by arc length
    # (~every 3.5 cm) so radius profile + folds have stations everywhere,
    # and bends are smooth segments rather than a kink at the joint.
    total_len = sum(np.linalg.norm(pts[i + 1] - pts[i])
                    for i in range(len(pts) - 1))
    n_samples = max(10, int(total_len / 0.020),
                    samples_per_span * (len(pts) - 1))
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]] \
        if len(pts) > 1 else pts
    samples = []
    for s_i in range(n_samples + 1):
        u = s_i / n_samples * (len(pts) - 1)
        k = min(int(math.floor(u)), len(pts) - 2)
        f = u - k
        p0, p1, p2, p3 = ext[k], ext[k + 1], ext[k + 2], ext[k + 3]
        samples.append(0.5 * ((2 * p1) + (-p0 + p2) * f
                              + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3))
    # de-duplicate near-identical samples
    clean = [samples[0]]
    for p in samples[1:]:
        if np.linalg.norm(p - clean[-1]) > 1e-5:
            clean.append(p)
    samples = clean
    seg_len = [np.linalg.norm(samples[i + 1] - samples[i])
               for i in range(len(samples) - 1)]
    total = sum(seg_len) or 1.0
    cum = np.concatenate([[0], np.cumsum(seg_len)]) / total

    def radius_at(t):
        keys = radius_profile
        if t <= keys[0][0]:
            return keys[0][1]
        for (t0, r0), (t1, r1) in zip(keys, keys[1:]):
            if t <= t1:
                f = (t - t0) / max(t1 - t0, 1e-9)
                f = 0.5 - 0.5 * math.cos(f * math.pi)   # smoothstep-ish
                return r0 * (1 - f) + r1 * f
        return keys[-1][1]

    # parallel-transport frames (no twist flips at bends)
    tangents = []
    for i in range(len(samples)):
        a = samples[max(i - 1, 0)]
        b = samples[min(i + 1, len(samples) - 1)]
        tangents.append(_norm(b - a))
    side, up, fwd = _frame(tangents[0])
    frames = []
    for tan in tangents:
        side = _norm(side - tan * np.dot(side, tan)) \
            if abs(np.dot(side, tan)) < 0.999 else _frame(tan)[0]
        fwd = _norm(np.cross(side, tan))
        side = _norm(np.cross(tan, fwd))
        frames.append((side.copy(), tan.copy(), fwd.copy()))
    # V4 bend wrinkles: fold amplitude grows with centreline curvature
    # (cloth compresses on the inside of a knee/elbow bend), plus a
    # shallow radius ripple (compression rings) near interior joints.
    # Radius itself never pinches: ripple is +-2.5% around the smooth
    # profile, whose joint bulge key stays >= neighbours.
    curv = np.zeros(len(samples))
    for i in range(1, len(samples) - 1):
        curv[i] = np.linalg.norm(tangents[i + 1] - tangents[i - 1])
    if len(curv) > 2:
        curv[0], curv[-1] = curv[1], curv[-2]
    joint_ts = []
    for jp in pts[1:-1]:
        d = [np.linalg.norm(sm - jp) for sm in samples]
        joint_ts.append(float(cum[int(np.argmin(d))]))
    radii, fold_amps = [], []
    for i, t in enumerate(cum):
        r = radius_at(t)
        for jt in joint_ts:
            dt = t - jt
            r *= 1.0 - 0.025 * math.exp(-(dt / 0.10) ** 2) \
                * math.cos(dt * 55.0)
        radii.append((r, r * 0.94))
        fold_amps.append(fold_amp + wrinkle_amp * min(1.0, curv[i] * 2.2))
    parts = _rings_mesh(samples, radii, frames, seg=seg,
                        cap_start=cap_start, cap_end=cap_end,
                        fold_amp=fold_amp, fold_amps=fold_amps,
                        fold_twist=0.55, name=name)
    return _mesh(*parts, name)


def ellipsoid(radii, seg=20, rings=14, name="ellipsoid", squash_bottom=0.0):
    """UV ellipsoid centred at origin. squash_bottom flattens lower pole."""
    rx, ry, rz = radii
    pos, uv, idx = [], [], []
    for j in range(rings + 1):
        phi = j / rings * math.pi          # 0 top .. pi bottom
        y = math.cos(phi) * ry
        if squash_bottom and y < 0:
            y *= (1 - squash_bottom)
        r = math.sin(phi)
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            pos.append((math.cos(a) * r * rx, y, math.sin(a) * r * rz))
            uv.append((i / seg, j / rings))
    for j in range(rings):
        for i in range(seg):
            a = j * (seg + 1) + i
            b = a + seg + 1
            idx += [a, b, a + 1, a + 1, b, b + 1]
    return pos, uv, idx


def ribbon_drape(top_center, width, length, frame, bend=0.25, seg_w=6,
                 seg_l=8, taper=0.85, wave=0.012, name="drape"):
    """Cloth strip hanging from top_center, curving with `bend` (rad total
    toward -forward at the bottom) + edge wave. Double-sided material
    expected. frame = (side, up, forward)."""
    side, up, fwd = frame
    pos, uv, idx = [], [], []
    for j in range(seg_l + 1):
        t = j / seg_l
        drop = -up * (length * t)
        sway = -fwd * (bend * length * t * t * 0.5)
        w = width * (1 - (1 - taper) * t) / 2
        for i in range(seg_w + 1):
            s = i / seg_w * 2 - 1
            p = (np.asarray(top_center, float) + drop + sway + side * (s * w)
                 + fwd * (wave * math.sin(s * 3.1 + t * 5.0) * t))
            pos.append(tuple(p))
            uv.append((i / seg_w, t))
    for j in range(seg_l):
        for i in range(seg_w):
            a = j * (seg_w + 1) + i
            b = a + seg_w + 1
            idx += [a, b, a + 1, a + 1, b, b + 1]
    return pos, uv, idx


# --------------------------------------------------------------------- skinned garments
def rest_world_matrices(asset):
    """{node_name: 4x4} at bind/rest pose from base TRS."""
    world = {}

    def compute(i):
        if i not in world:
            local = trs_matrix(*asset.base_trs[i])
            p = asset.parents.get(i)
            world[i] = compute(p) @ local if p is not None else local
        return world[i]

    for i in range(len(asset.node_names)):
        compute(i)
    return {asset.node_names[i]: world[i] for i in world}


def garment_fit_report(garment, host):
    """Skeleton-match evidence for a garment/host pair (no rendering).

    Returns dict: name_match (fraction of garment joints present in host),
    hierarchy_match, rest_rotation_max_deg, bone_length_ratio min/max/mean
    (garment/host), joint_position_max_diff_m. Shared-pose skinning is
    sound when name+hierarchy match and rest rotations agree; bone-length
    ratios away from 1 are absorbed by the shared-pose stretch.
    """
    g_rest, h_rest = rest_world_matrices(garment), rest_world_matrices(host)
    g_joints = []
    for skin in garment.g.skins or []:
        g_joints += [garment.node_names[j] for j in skin.joints]
    g_joints = sorted(set(g_joints))
    matched = [n for n in g_joints if n in host.node_by_name]
    hier_ok = True
    for n in matched:
        gp = garment.parents.get(garment.node_by_name[n])
        hp = host.parents.get(host.node_by_name[n])
        gpn = garment.node_names[gp] if gp is not None else None
        hpn = host.node_names[hp] if hp is not None else None
        if gpn != hpn:
            hier_ok = False
    rot_max, pos_max, ratios = 0.0, 0.0, []
    for n in matched:
        Rg, Rh = g_rest[n][:3, :3], h_rest[n][:3, :3]
        # strip any scale before comparing rotations
        Rg = Rg / np.maximum(np.linalg.norm(Rg, axis=0), 1e-12)
        Rh = Rh / np.maximum(np.linalg.norm(Rh, axis=0), 1e-12)
        d = Rh @ Rg.T
        ang = math.degrees(math.acos(max(-1, min(1, (np.trace(d) - 1) / 2))))
        rot_max = max(rot_max, ang)
        pos_max = max(pos_max, float(np.linalg.norm(
            g_rest[n][:3, 3] - h_rest[n][:3, 3])))
        gp = garment.parents.get(garment.node_by_name[n])
        if gp is not None and garment.node_names[gp] in matched:
            pn = garment.node_names[gp]
            gl = np.linalg.norm(g_rest[n][:3, 3] - g_rest[pn][:3, 3])
            hl = np.linalg.norm(h_rest[n][:3, 3] - h_rest[pn][:3, 3])
            if hl > 1e-6:
                ratios.append(gl / hl)
    return {
        "garment_joints": len(g_joints),
        "matched_joints": len(matched),
        "name_match": len(matched) / max(len(g_joints), 1),
        "hierarchy_match": hier_ok,
        "rest_rotation_max_deg": round(rot_max, 3),
        "joint_position_max_diff_m": round(pos_max, 4),
        "bone_length_ratio_min": round(min(ratios), 3) if ratios else None,
        "bone_length_ratio_max": round(max(ratios), 3) if ratios else None,
        "bone_length_ratio_mean": round(float(np.mean(ratios)), 3)
        if ratios else None,
        "shared_pose_ok": bool(len(matched) == len(g_joints) and hier_ok
                               and rot_max < 5.0),
    }


def skin_prims(asset, world_by_name, materials_by_name=None,
               hidden_names=frozenset(), bone_map=None, mode="shared",
               host_rest_by_name=None, inflate_m=0.0, prim_filter=None):
    """CPU-skin an asset's prims with an external pose.

    mode="shared": joint matrix = host_world[mapped] @ garment_ibm.
        Correct when skeletons match (library robe/tunic on HUM_IND hosts):
        garment rest geometry is re-proportioned onto the host skeleton.
    mode="delta": joint matrix = (host_world @ inv(host_rest)) @
        garment_rest_world @ garment_ibm, with bone_map translating garment
        joint names to host joint names. Approximate retarget for
        mismatched rigs; garment keeps its own proportions, so pre-scale
        via the item matrix if heights differ.
    Returns list[Item] in character-local space (identity item matrices).
    """
    bone_map = bone_map or {}
    g_rest = rest_world_matrices(asset) if mode == "delta" else None
    items = []
    for prim in asset.skinned_prims:
        mat_idx = prim["material"]
        name = asset.material_names[mat_idx] if mat_idx is not None else ""
        if name in hidden_names:
            continue
        if prim_filter is not None and not prim_filter(asset, prim, name):
            continue
        if materials_by_name is not None and name in materials_by_name:
            mat = materials_by_name[name]
        elif mat_idx is not None:
            mat = asset.materials[mat_idx]
        else:
            mat = Material(name="")
        joint_mats = []
        for k, j in enumerate(prim["joints"]):
            jname = asset.node_names[j]
            host_name = bone_map.get(jname, jname)
            if mode == "shared":
                jm = world_by_name[host_name] @ prim["ibm"][k]
            elif mode == "delta":
                delta = world_by_name[host_name] @ np.linalg.inv(
                    host_rest_by_name[host_name])
                jm = delta @ g_rest[jname] @ prim["ibm"][k]
            else:
                raise ValueError(f"unknown skin mode {mode!r}")
            joint_mats.append(jm)
        joint_mats = np.array(joint_mats)
        sm = np.einsum("vk,vkij->vij", prim["jw"], joint_mats[prim["jidx"]])
        pos_h = np.hstack([prim["pos"], np.ones((len(prim["pos"]), 1))])
        pos = np.einsum("vij,vj->vi", sm, pos_h)[:, :3]
        norm = np.einsum("vij,vj->vi", sm[:, :3, :3], prim["norm"])
        norm /= np.maximum(np.linalg.norm(norm, axis=1, keepdims=True), 1e-9)
        if inflate_m:
            pos = pos + norm * inflate_m
        mesh = MeshV3(pos.astype(np.float32), norm.astype(np.float32),
                      prim["uv"], prim["idx"], name=f"skinned:{name}")
        items.append(Item(mesh, mat, np.eye(4), dynamic=True))
    return items


# --------------------------------------------------------------------- procedural tunic v3
def procedural_tunic_items(joints, mats, body_scale=1.0, hem_sway=(0, 0, 0),
                           sleeve_frac=0.62, trousers=True, sash=True):
    """Fold tunic + sleeves + trousers + sash for one pose.

    joints: canonical name -> position (pelvis, spine_low, chest, neck,
    shoulder_L/R, elbow_L/R, wrist_L/R, hip_L/R, knee_L/R, ankle_L/R).
    mats: dict with robe/sash/trouser Materials.
    body_scale: character height / 1.70, scales radii/profile heights.
    Returns list[Item] (dynamic) in character-local space.
    """
    s = body_scale
    pelvis, chest, neck = joints["pelvis"], joints["chest"], joints["neck"]
    spine_low = joints.get("spine_low", (pelvis + chest) / 2)
    items = []

    # --- tunic body: rings along pelvis->neck spine curve, hem below pelvis
    # stations: (curve_t, rx, rz, fold_amp) curve_t<0 extends below pelvis
    curve = [pelvis - (spine_low - pelvis) * 1.9,      # hem anchor (extrapolated)
             pelvis - (spine_low - pelvis) * 0.9,
             pelvis, spine_low, chest,
             chest + (neck - chest) * 0.55, neck]
    # smooth curve samples (Catmull-Rom)
    def curve_at(t):
        # t in [0, len(curve)-1]
        i = min(int(math.floor(t)), len(curve) - 2)
        f = t - i
        p0 = curve[max(i - 1, 0)]
        p1, p2 = curve[i], curve[i + 1]
        p3 = curve[min(i + 2, len(curve) - 1)]
        return 0.5 * ((2 * p1) + (-p0 + p2) * f
                      + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2
                      + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)

    # profile keyed by curve parameter: hem flare -> waist -> chest -> collar
    prof = [(0.0, 0.265, 0.212, 0.020), (0.7, 0.248, 0.200, 0.016),
            (1.6, 0.230, 0.188, 0.012), (2.6, 0.222, 0.183, 0.010),
            (3.6, 0.232, 0.190, 0.008), (4.6, 0.228, 0.186, 0.006),
            (5.4, 0.185, 0.158, 0.004), (5.85, 0.118, 0.106, 0.002),
            (6.0, 0.082, 0.076, 0.0)]
    centers, radii, frames, fold_amps = [], [], [], []
    sway = np.asarray(hem_sway, float)
    for ct, rx, rz, fold in prof:
        c = curve_at(ct)
        # hem sway (secondary motion) fading up the body
        c = c + sway * max(0.0, 1.0 - ct / 2.2)
        tan = curve_at(min(ct + 0.08, 6.0)) - curve_at(max(ct - 0.08, 0.0))
        fr = _frame(tan)
        # V4 front/back asymmetry: chest/belly sit forward of the spine
        # line, hem hangs slightly back — a centred ellipse reads as a
        # barrel/cone (V11 robe defect).
        fwd_off = (0.018 * math.exp(-((ct - 4.2) / 1.3) ** 2)
                   - 0.010 * math.exp(-((ct - 0.4) / 0.9) ** 2)) * s
        centers.append(c + fr[2] * fwd_off)
        radii.append((rx * s, rz * s))
        frames.append(fr)
        # fold displacement as fraction of radius: strong at hem,
        # near-zero at collar (profile `fold` is absolute metres)
        fold_amps.append(min(0.11, fold / max(rx, 0.05) * 1.15))
    parts = _rings_mesh(centers, radii, frames, seg=44, cap_start=True,
                        cap_end=False, fold_lobes=9, fold_amps=fold_amps,
                        fold_twist=0.45, name="tunic_v3")
    items.append(Item(_mesh(*parts, name="tunic_v3"), mats["robe"],
                      np.eye(4), dynamic=True))
    # hem band: rolled edge with thickness at the tunic opening
    hem_fr = frames[0]
    hem_parts = _rings_mesh(
        [centers[0] - hem_fr[1] * 0.016 * s, centers[0],
         centers[0] + hem_fr[1] * 0.020 * s],
        [(radii[0][0] * 0.99, radii[0][1] * 0.99),
         (radii[0][0] * 1.025, radii[0][1] * 1.025),
         (radii[0][0] * 0.995, radii[0][1] * 0.995)],
        [hem_fr] * 3, seg=44, fold_amps=[fold_amps[0]] * 3,
        fold_lobes=9, name="tunic_hem")
    items.append(Item(_mesh(*hem_parts, name="tunic_hem"), mats["robe"],
                      np.eye(4), dynamic=True))
    # collar roll at neck
    collar_c = centers[-1] + frames[-1][1] * 0.012 * s
    collar = _rings_mesh(
        [collar_c - frames[-1][1] * 0.02 * s, collar_c,
         collar_c + frames[-1][1] * 0.025 * s],
        [(0.088 * s, 0.082 * s), (0.096 * s, 0.090 * s),
         (0.084 * s, 0.078 * s)],
        [frames[-1]] * 3, seg=28, cap_start=False, cap_end=True,
        name="collar_v3")
    items.append(Item(_mesh(*collar, name="collar_v3"), mats["robe"],
                      np.eye(4), dynamic=True))

    # --- sash at pelvis frame + knot + hanging ends
    if sash:
        tan = spine_low - pelvis
        side, up, fwd = _frame(tan)
        waist_c = pelvis + up * 0.055 * s
        sash_parts = _rings_mesh(
            [waist_c - up * 0.045 * s, waist_c, waist_c + up * 0.045 * s],
            [(0.238 * s, 0.198 * s), (0.248 * s, 0.206 * s),
             (0.238 * s, 0.198 * s)],
            [(side, up, fwd)] * 3, seg=40, fold_amp=0.02, fold_lobes=11,
            name="sash_v3")
        items.append(Item(_mesh(*sash_parts, name="sash_v3"), mats["sash"],
                          np.eye(4), dynamic=True))
        knot_c = waist_c + fwd * 0.205 * s + side * 0.085 * s
        # crossed knot: two flattened ellipsoids rotated against each
        # other (a single ball reads as a pom-pom, not tied cloth)
        knot_parts = []
        for ang in (0.6, -0.6):
            knot = ellipsoid((0.058 * s, 0.034 * s, 0.036 * s),
                             seg=14, rings=10)
            ca, sa = math.cos(ang), math.sin(ang)
            knot_parts.append((
                [tuple(knot_c + side * (p[0] * ca - p[1] * sa)
                       + up * (p[0] * sa + p[1] * ca) + fwd * p[2])
                 for p in knot[0]], knot[1], knot[2]))
        items.append(Item(_merge(knot_parts, "sash_knot"), mats["sash"],
                          np.eye(4), dynamic=True))
        for dx, bend, twist in ((0.045, 0.18, 0.35), (0.125, -0.10, -0.5)):
            top = waist_c + fwd * 0.20 * s + side * dx * s - up * 0.03 * s
            drape = fab4.thick_ribbon(top, 0.062 * s, 0.27 * s,
                                      (side, up, fwd), bend=bend,
                                      twist=twist, thickness=0.007 * s)
            items.append(Item(_merge(drape, "sash_end"), mats["sash"],
                              np.eye(4), dynamic=True))

    # --- sleeves + trousers: continuous capped bent tubes, joint bulge
    for side_name in ("L", "R"):
        sh = joints[f"shoulder_{side_name}"]
        el = joints[f"elbow_{side_name}"]
        wr = joints[f"wrist_{side_name}"]
        # sleeve ends partway down the forearm (rolled cuff)
        cuff = el + (wr - el) * sleeve_frac
        # joint parameter along tube for the bulge key
        l1 = np.linalg.norm(el - sh)
        l2 = np.linalg.norm(cuff - el)
        tj = l1 / max(l1 + l2, 1e-9)
        sleeve = bent_tube(
            [sh - _norm(el - sh) * 0.03 * s, sh, el, cuff],
            [(0.0, 0.088 * s), (tj * 0.55, 0.080 * s),
             (tj, 0.082 * s),                       # elbow bulge >= neighbours
             (min(tj + 0.18, 0.97), 0.070 * s), (1.0, 0.066 * s)],
            seg=18, cap_start=True, cap_end=True, name=f"sleeve_{side_name}")
        items.append(Item(sleeve, mats["robe"], np.eye(4), dynamic=True))
        # cuff roll ring
        cuff_dir = _norm(wr - el)
        cuff_frame = _frame(cuff_dir)
        cuff_parts = _rings_mesh(
            [cuff - cuff_dir * 0.028 * s, cuff + cuff_dir * 0.006 * s],
            [(0.072 * s, 0.068 * s), (0.074 * s, 0.070 * s)],
            [cuff_frame] * 2, seg=18, cap_start=False, cap_end=True,
            name=f"cuff_{side_name}")
        items.append(Item(_mesh(*cuff_parts, name=f"cuff_{side_name}"),
                          mats["robe"], np.eye(4), dynamic=True))

        if trousers:
            hip = joints[f"hip_{side_name}"]
            knee = joints[f"knee_{side_name}"]
            ank = joints[f"ankle_{side_name}"]
            top = hip + np.array([0, 0.13 * s, 0])
            hem = ank + np.array([0, 0.055 * s, 0])
            l1 = np.linalg.norm(knee - top)
            l2 = np.linalg.norm(hem - knee)
            tj = l1 / max(l1 + l2, 1e-9)
            # anatomical profile: thigh -> above-knee -> knee bulge
            # (>= both neighbours, no pinch/segmentation) -> calf ->
            # ankle. Extra centreline points keep the profile stations
            # registered to the leg during bend/walk/lift.
            mid_thigh = top + (knee - top) * 0.5
            calf = knee + (hem - knee) * 0.38
            leg = bent_tube(
                [top, hip, mid_thigh, knee, calf, hem],
                [(0.0, 0.110 * s), (tj * 0.45, 0.102 * s),
                 (tj * 0.82, 0.093 * s),
                 (tj, 0.096 * s),                   # knee bulge >= neighbours
                 (min(tj + 0.20, 0.94), 0.085 * s),  # calf
                 (0.97, 0.066 * s), (1.0, 0.063 * s)],
                seg=20, cap_start=True, cap_end=True,
                name=f"trouser_{side_name}")
            items.append(Item(leg, mats["trouser"], np.eye(4), dynamic=True))
            # trouser hem cuff band (thickness at the opening)
            hem_dir = _norm(hem - calf)
            cuff_fr = _frame(hem_dir)
            cuff_parts = _rings_mesh(
                [hem - hem_dir * 0.030 * s, hem - hem_dir * 0.004 * s,
                 hem + hem_dir * 0.004 * s],
                [(0.066 * s, 0.062 * s), (0.069 * s, 0.065 * s),
                 (0.064 * s, 0.060 * s)],
                [cuff_fr] * 3, seg=20, cap_start=False, cap_end=True,
                fold_amp=0.02, fold_lobes=9,
                name=f"trouser_cuff_{side_name}")
            items.append(Item(_mesh(*cuff_parts,
                                    name=f"trouser_cuff_{side_name}"),
                              mats["trouser"], np.eye(4), dynamic=True))
    return items


# --------------------------------------------------------------------- headwear + beard
def measure_head_bounds(asset, head_joint_name, body_material_names):
    """Head bounds from head-weighted body verts (rest pose).

    Returns dict with center/half_extents in character space, plus
    center_offset_head_frame: offset from head joint expressed in the head
    joint's rest frame, so attachments can follow head rotation exactly:
        center_world = head_pos + R_head_world @ R_head_rest^T @ offset_rest
    where offset_rest = center - head_pos_rest (stored as offset_rest).
    Hair/eyes/teeth prims are excluded by material name filter.
    """
    skin = (asset.g.skins or [None])[0]
    if skin is None:
        raise ValueError(f"{asset.path}: no skin, cannot measure head")
    joint_names = [asset.node_names[j] for j in skin.joints]
    if head_joint_name not in joint_names:
        raise ValueError(f"head joint {head_joint_name!r} not in skin joints")
    hi = joint_names.index(head_joint_name)
    pts = []
    for prim in asset.skinned_prims:
        mat_name = (asset.material_names[prim["material"]]
                    if prim["material"] is not None else "")
        if body_material_names and mat_name not in body_material_names:
            continue
        w = np.zeros(len(prim["pos"]))
        for k in range(4):
            m = prim["jidx"][:, k] == hi
            w[m] = np.maximum(w[m], prim["jw"][m, k])
        sel = w > 0.5
        if sel.sum() > 10:
            pts.append(prim["pos"][sel])
    if not pts:
        raise ValueError("no head-weighted body verts found")
    p = np.vstack(pts)
    lo, hi_b = p.min(axis=0), p.max(axis=0)
    center = (lo + hi_b) / 2
    rest = rest_world_matrices(asset)
    head_m = rest[head_joint_name]
    return {
        "min": lo, "max": hi_b, "center": center,
        "half_extents": (hi_b - lo) / 2,
        "width": float(hi_b[0] - lo[0]), "height": float(hi_b[1] - lo[1]),
        "depth": float(hi_b[2] - lo[2]),
        "head_pos_rest": head_m[:3, 3].copy(),
        "head_R_rest": head_m[:3, :3].copy(),
        "offset_rest": center - head_m[:3, 3],
        "vert_count": int(len(p)),
    }


def head_attachment_matrix(head_world_matrix, head_bounds):
    """Matrix placing head-local geometry (built around head centre, +Y up,
    +Z forward at rest) onto the posed head. Follows head pitch/yaw/roll."""
    R_head = head_world_matrix[:3, :3]
    # strip scale (uniform character scale is applied by the caller matrix)
    R_head = R_head / np.maximum(np.linalg.norm(R_head, axis=0), 1e-12)
    R_rest = head_bounds["head_R_rest"]
    R_rest = R_rest / np.maximum(np.linalg.norm(R_rest, axis=0), 1e-12)
    delta = R_head @ R_rest.T
    center = head_world_matrix[:3, 3] + delta @ head_bounds["offset_rest"]
    M = np.eye(4)
    M[:3, :3] = delta
    M[:3, 3] = center
    return M


_HEADWEAR_CACHE = {}


def turban_mesh(head_bounds, wrap=0.017, style="turban"):
    """Headwear sized from measured head bounds (V4 hero correction).

    Turban: authentic wrapped construction, NOT stacked lathe rings
    (V12 chef-stack defect: 4 bulging rings + dome stood ~0.16 m above
    the brow). Now: a low skull-cap shell following the head ellipse,
    three DIAGONAL cloth wraps (elliptical torus bands whose centreline
    rises/falls around the head, flattened band section, fold
    displacement, phases offset so folds never rib), a low gathered
    crown inset between the wraps, a flattened front twist, and a
    thick back tail drape. Total height above brow ~ head half-height
    + wrap, i.e. the turban ends just above the skull.
    Built around head centre (origin), +Z forward. Cached.
    """
    hw, hh, hd = [float(v) for v in head_bounds["half_extents"]]
    key = ("v4", style, round(hw, 3), round(hh, 3), round(hd, 3),
           round(wrap, 3))
    if key in _HEADWEAR_CACHE:
        return _HEADWEAR_CACHE[key]
    rx, rz = hw + wrap, hd + wrap * 0.92
    brow = hh * 0.30
    frame = (np.array([1., 0, 0]), np.array([0., 1, 0]),
             np.array([0., 0, 1]))
    parts = []
    if style == "turban":
        # skull-cap shell: lathe profile hugging the head ellipse from
        # just above the brow to the crown (no ring bulges)
        prof = []
        for t in (0.0, 0.25, 0.5, 0.75, 0.92, 1.0):
            ang = t * math.pi / 2
            prof.append((max(rx * math.cos(ang) ** 0.72, 0.012),
                         brow - 0.008 + (hh + wrap * 0.7 - brow)
                         * math.sin(ang) ** 0.9))
        parts.append(lathe(prof, seg=40, ellipse=(1.0, rz / max(rx, 1e-6)),
                           fold_amp=0.0025, fold_lobes=13, fold_twist=1.5,
                           name="turban_cap"))
        # three diagonal wraps, low to high; each rises toward the back
        # on alternating sides like real wound cloth. Outer radius =
        # centreline + tube stays <= hw + wrap + ~0.013.
        tube = 0.021 + wrap * 0.25
        wraps = [
            # (centre_y, radius_scale, tilt_amp, tilt_phase, fold_phase)
            (brow + 0.012, 0.99, 0.016, 0.4, 0.0),
            (brow + hh * 0.42, 1.00, 0.020, 2.6, 2.1),
            (brow + hh * 0.66, 0.90, 0.015, 5.1, 4.4),
        ]
        for cy, rs, tilt, tphase, fphase in wraps:
            parts.append(fab4.wrap_torus(
                (rx - tube * 0.55) * rs, (rz - tube * 0.55) * rs, tube,
                centre_y=cy, tilt_amp=tilt, tilt_phase=tphase,
                fold_amp=0.13, fold_lobes=9, seed_phase=fphase))
        # low gathered crown between the top wrap (not a dome on top)
        crown = ellipsoid((rx * 0.52, hh * 0.26, rz * 0.52),
                          seg=24, rings=10)
        parts.append(([tuple(np.asarray(q) + (0, brow + hh * 0.70, -0.004))
                       for q in crown[0]], crown[1], crown[2]))
        # flattened front twist where the wrap ends tuck in
        twist = ellipsoid((rx * 0.30, 0.020, rz * 0.20), seg=16, rings=10)
        parts.append(([tuple(np.asarray(q)
                             + (rx * 0.30, brow + hh * 0.40, rz * 0.80))
                       for q in twist[0]], twist[1], twist[2]))
        # back tail: thick cloth strip with twist + fold wave
        parts += fab4.thick_ribbon(
            (rx * 0.22, brow + hh * 0.18, -rz * 0.94),
            rx * 1.35, hh * 1.9, frame, bend=0.38, twist=0.45,
            thickness=0.007)
    elif style == "scarf":
        top_y = hh + 0.026
        prof = [(rx * 1.02, brow - 0.01),
                (rx * 1.05, brow + (top_y - brow) * 0.35),
                (rx * 0.94, brow + (top_y - brow) * 0.68),
                (rx * 0.62, brow + (top_y - brow) * 0.90),
                (rx * 0.18, top_y)]
        shell = lathe(prof, seg=40, ellipse=(1.0, rz / max(rx, 1e-6)),
                      fold_amp=0.005, fold_lobes=11, fold_twist=2.2,
                      name="scarf_shell")
        parts.append(([tuple(np.asarray(q) + (0, 0, -hd * 0.16))
                       for q in shell[0]], shell[1], shell[2]))
        parts += fab4.thick_ribbon((0, brow + hh * 0.3, -rz * 0.98),
                                   rx * 2.0, hh * 3.4, frame, bend=0.30,
                                   twist=0.25, thickness=0.006)
        for sx in (-1, 1):
            # side drapes: width runs front-back, normal faces outward
            side_frame = (np.array([0., 0, 1]), np.array([0., 1, 0]),
                          np.array([float(sx), 0, 0]))
            parts += fab4.thick_ribbon(
                (sx * rx * 0.98, brow + hh * 0.25, -hd * 0.1),
                rx * 0.95, hh * 2.7, side_frame, bend=-0.04,
                twist=sx * 0.18, wave=0.006, thickness=0.006)
    elif style == "cap":
        top_y = hh + 0.020
        prof = [(rx * 0.98, brow + 0.005),
                (rx * 1.0, brow + (top_y - brow) * 0.38),
                (rx * 0.88, brow + (top_y - brow) * 0.70),
                (rx * 0.55, brow + (top_y - brow) * 0.92),
                (rx * 0.16, top_y)]
        # 6 panel seams via fold lobes
        parts.append(lathe(prof, seg=42, ellipse=(1.0, rz / max(rx, 1e-6)),
                           fold_amp=0.0035, fold_lobes=6, name="cap"))
        band = [(rx * 1.01, brow - 0.012), (rx * 1.03, brow + 0.014),
                (rx * 1.0, brow + 0.036)]
        parts.append(lathe(band, seg=42, ellipse=(1.0, rz / max(rx, 1e-6)),
                           fold_amp=0.002, fold_lobes=17, name="cap_band"))
        button = ellipsoid((0.016, 0.010, 0.016), seg=12, rings=8)
        parts.append(([tuple(np.asarray(q) + (0, top_y, 0))
                       for q in button[0]], button[1], button[2]))
    else:
        raise ValueError(f"unknown headwear style {style!r}")
    mesh = _merge(parts, name=f"headwear_{style}")
    _HEADWEAR_CACHE[key] = mesh
    return mesh


def beard_mesh(head_bounds, style="full"):
    """Beard V4: jaw-following shaped shell, not a mask cone.

    Parametric shell over the front/sides only (angular span ~+-118 deg
    from +Z, so it never wraps the back of the neck): the top edge
    rises into sideburns at the sides and dips below the lip at the
    front, tucks inward at the cheek line (no hard mask edge), bulk
    grows from cheek to chin, the bottom edge length follows a
    chin-centred profile and closes under the jaw, and radial strand
    grooves + clump displacement grow toward the tip. Moustache is two
    swept tapered wings with a philtrum gap, not one ellipsoid blob.
    Built around head centre, +Z forward. Cached.
    """
    hw, hh, hd = [float(v) for v in head_bounds["half_extents"]]
    key = ("v4beard", style, round(hw, 3), round(hh, 3), round(hd, 3))
    if key in _HEADWEAR_CACHE:
        return _HEADWEAR_CACHE[key]
    length = {"short": 0.38, "full": 0.68, "long": 1.12}[style]
    bulk = {"short": 0.006, "full": 0.013, "long": 0.017}[style]
    seg_a, seg_r = 44, 12          # angular x row resolution
    span = math.radians(118)
    pos, uv, idx = [], [], []
    for j in range(seg_r + 1):
        t = j / seg_r              # 0 cheek line .. 1 tip
        for i in range(seg_a + 1):
            a = -span + (i / seg_a) * 2 * span   # 0 = front (+Z)
            side_f = abs(a) / span               # 0 front .. 1 sideburn
            front_f = math.cos(min(abs(a), math.pi / 2))
            # top edge: below-lip at front, rising to sideburn at sides
            y_top = -hh * (0.58 - 0.34 * side_f ** 1.6)
            # bottom edge: longest at chin centre, shorter at jaw sides
            drop = hh * (0.52 + length) * (1.0 - 0.45 * side_f ** 2)
            y = y_top - drop * (t ** 0.92)
            # jaw ellipse radius at this height: cheek width -> chin
            # taper -> under-jaw closure (z pulls back at the tip)
            jaw = 1.0 - 0.30 * t ** 1.7
            tuck = 0.90 + 0.10 * min(1.0, t * 4)   # cheek-line tuck-in
            grow = bulk * math.sin(min(t * 1.15, 1.0) * math.pi / 2)
            rx = (hw * 0.94 * jaw + grow) * tuck
            rz = (hd * 0.96 * jaw + grow) * tuck
            # strand grooves + clumps, growing toward the tip
            groove = 1.0 + (0.028 * math.sin(a * 30 + t * 5.0)
                            + 0.045 * math.sin(a * 11 - t * 3.0)) * t
            x = math.sin(a) * rx * groove
            z = math.cos(a) * rz * groove + hd * 0.06
            # tip closes under the chin
            z -= hd * 0.38 * max(0.0, t - 0.78) / 0.22 * front_f
            pos.append((x, y, z))
            uv.append((i / seg_a * 2.0, t))
    for j in range(seg_r):
        for i in range(seg_a):
            a0 = j * (seg_a + 1) + i
            b0 = a0 + seg_a + 1
            idx += [a0, b0, a0 + 1, a0 + 1, b0, b0 + 1]
    parts = [(pos, uv, idx)]
    # moustache: two swept wings angled down-out from the philtrum
    for sx in (-1, 1):
        wing = ellipsoid((hw * 0.30, hh * 0.075, hd * 0.16),
                         seg=16, rings=10)
        ang = sx * 0.42
        ca, sa = math.cos(ang), math.sin(ang)
        centre = np.array([sx * hw * 0.30, -hh * 0.60, hd * 0.88])
        parts.append(([tuple(centre + np.array(
            [q[0] * ca - q[1] * sa, q[0] * sa + q[1] * ca, q[2]]))
            for q in wing[0]], wing[1], wing[2]))
    mesh = _merge(parts, name=f"beard_{style}")
    _HEADWEAR_CACHE[key] = mesh
    return mesh
