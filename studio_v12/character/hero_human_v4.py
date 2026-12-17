"""Hero human V4 helpers (V13 hero correction of the V12 code-3D studio).

Pure/array math only — no rendering, no rig mutation. character_v3 wires
these into poses; everything here is unit-testable standalone:

- clean_skin_texture(): cheek-mark / seam / baked-AO blotch reduction on
  a skin albedo by low-frequency contrast compression (detail kept).
- gait_cycle(): walk/run foot-planting math. Stance foot travels
  backward relative to the pelvis at exactly root speed when the root
  translates at gait_speed(), so foot slide is zero by construction
  (not by eyeballing a clip speed). Includes pelvis bob/sway/roll/yaw
  weight transfer, counter-rotating shoulders, arm swing, head
  stabilisation, heel-toe foot pitch, run flight phase.
- measure_face_landmarks() / face_overlay_parts(): eyelid crescents
  (and brow/lip overlays only where the asset lacks those prims),
  placed from MEASURED prim bounds — never guessed blobs. If a landmark
  cannot be measured, that overlay is skipped.
- finger_curl_angles(): per-finger/per-segment curl profile for a
  palms-up carry grip (index flatter, pinky curls most, thumb opposes).
"""
from __future__ import annotations

import math

import numpy as np


# --------------------------------------------------------------------- skin
def _box_blur(img, radius):
    if radius < 1:
        return img.astype(np.float64)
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


def clean_skin_texture(texture_array, strength=0.55, detail_keep=0.88):
    """Reduce cheek mark / UV-seam / baked-AO blotches in a skin albedo.

    Decomposition: low-frequency field (large-radius blur) carries the
    blotch, seams and baked shading; high-frequency detail carries skin
    grain and feature edges. The low field's contrast is compressed
    toward the median skin tone by `strength`, detail is kept at
    `detail_keep`. This cannot erase a painted feature (lips/brows are
    separate prims on MPFB2; feature edges live in the detail band) and
    it also pulls the unused background toward skin tone, which reduces
    mip-bleed halos at UV island edges. Alpha preserved, input untouched.
    Returns (uint8 array, report)."""
    arr = np.asarray(texture_array)
    if arr.ndim != 3 or arr.shape[2] < 3:
        raise ValueError("texture_array must be HxWx3/4")
    rgb = arr[..., :3].astype(np.float64)
    H, W = rgb.shape[:2]
    radius = max(6, min(H, W) // 16)
    low = _box_blur(rgb, radius)
    detail = rgb - _box_blur(rgb, 2)
    mid = _box_blur(rgb, 2) - low
    # median skin tone from warm (skin-like) pixels, not background grey
    warm = (rgb[..., 0] > rgb[..., 2] + 12) & (rgb[..., 0] > 60)
    if warm.sum() > 200:
        median = np.median(rgb[warm], axis=0)
    else:
        median = np.median(rgb.reshape(-1, 3), axis=0)
    low_new = median + (low - median) * (1.0 - strength)
    out = low_new + mid * 0.92 + detail * detail_keep
    lum = np.array([0.299, 0.587, 0.114])
    report = {
        "strength": strength,
        "median_skin_rgb": [round(float(v), 1) for v in median],
        "lowfreq_lum_std_before": round(float((low @ lum).std()), 2),
        "lowfreq_lum_std_after": round(float((low_new @ lum).std()), 2),
        "warm_px_frac": round(float(warm.mean()), 3),
    }
    result = arr.copy()
    result[..., :3] = np.clip(out, 0, 255).astype(np.uint8)
    return result, report


# --------------------------------------------------------------------- gait
def gait_speed(step_length_m, cadence_steps_s):
    """Root speed (m/s) matching a gait: step length x cadence."""
    return step_length_m * cadence_steps_s


def gait_cycle(phase, style="walk", step_length=0.68, clearance=None):
    """One gait cycle (2 steps), phase 0..1. Character-local, +Z forward,
    foot/pelvis offsets relative to the pelvis ground projection.

    Foot planting: during stance (duty fraction of the cycle) the foot
    travels backward relative to the pelvis by 2*duty*step_length over
    duty*cycle_duration, i.e. at exactly 2*step_length/cycle_duration =
    root speed at gait_speed(). Translate the root at that speed and
    the stance foot is stationary in world space (zero slide).
    """
    if style not in ("walk", "run"):
        raise ValueError(f"unknown gait style {style!r}")
    duty = 0.62 if style == "walk" else 0.36
    if clearance is None:
        clearance = 0.055 if style == "walk" else 0.16
    phase = phase % 1.0
    feet = {}
    for side, offset in (("L", 0.0), ("R", 0.5)):
        p = (phase - offset) % 1.0
        half_travel = duty * step_length
        if p < duty:                       # stance: linear backward
            s = p / duty
            z = half_travel - 2 * half_travel * s
            y = 0.0
            # heel strike (toe up) -> flat -> toe-off (heel up)
            pitch = -0.28 + 0.75 * (s ** 2.2) if style == "walk" \
                else -0.10 + 0.65 * (s ** 2.0)
            contact = True
        else:                              # swing: cycloid-ish advance
            s = (p - duty) / (1 - duty)
            adv = s - math.sin(2 * math.pi * s) / (2 * math.pi)
            z = -half_travel + 2 * half_travel * adv
            y = clearance * math.sin(math.pi * s) ** 0.9
            pitch = 0.42 * math.cos(math.pi * s) - 0.05
            contact = False
        feet[side] = {"z": float(z), "y": float(y), "pitch": float(pitch),
                      "contact": contact, "cycle_pos": float(p)}
    # pelvis: bob twice per cycle (lowest in double support / landing),
    # lateral weight transfer toward the stance foot, roll + yaw
    bob_amp = 0.021 if style == "walk" else 0.048
    bob = -bob_amp * (0.5 + 0.5 * math.cos(4 * math.pi * phase))
    if style == "run":                     # flight: pelvis rises highest
        bob += 0.030 * max(0.0, math.sin(4 * math.pi * phase)) ** 2
    sway_amp = 0.026 if style == "walk" else 0.014
    # L stance is centred at phase duty/2; sway peaks toward stance side
    sway = sway_amp * math.cos(2 * math.pi * (phase - duty / 2))
    roll = (0.055 if style == "walk" else 0.085) * math.sin(
        2 * math.pi * (phase - duty / 2))
    pelvis_yaw = (0.07 if style == "walk" else 0.11) * math.sin(
        2 * math.pi * phase)
    arm_amp = 0.42 if style == "walk" else 0.85
    # arm swings opposite to same-side leg
    arm = {"L": -arm_amp * math.sin(2 * math.pi * phase),
           "R": arm_amp * math.sin(2 * math.pi * phase)}
    elbow_base = 0.28 if style == "walk" else 0.95
    elbow = {s: elbow_base + 0.35 * max(0.0, arm[s]) for s in ("L", "R")}
    return {
        "style": style, "phase": phase, "duty": duty,
        "step_length": step_length, "feet": feet,
        "pelvis": {"y": float(bob), "x": float(sway),
                   "roll": float(roll), "yaw": float(pelvis_yaw)},
        "shoulder_yaw": float(-pelvis_yaw * 1.25),
        "arm_swing": arm, "elbow_bend": elbow,
        "spine_pitch": 0.06 if style == "walk" else 0.17,
        # head counter-pitch stabilises gaze against bob
        "head_pitch": float(-0.5 * bob / max(bob_amp, 1e-6) * 0.03
                            - (0.03 if style == "walk" else 0.08)),
        "any_contact": feet["L"]["contact"] or feet["R"]["contact"],
        "flight": not (feet["L"]["contact"] or feet["R"]["contact"]),
    }


def stance_foot_world_velocity(gait, root_speed_m_s, cycle_duration_s):
    """World-space velocity of a stance foot (0 = perfect planting)."""
    travel = 2 * gait["duty"] * gait["step_length"]
    stance_dur = gait["duty"] * cycle_duration_s
    return root_speed_m_s - travel / stance_dur


# --------------------------------------------------------------------- fingers
# Per-finger curl multipliers (index flattest under a load, pinky curls
# most) and per-segment distribution. Thumb opposes instead of curling
# in the finger plane.
FINGER_CURL = {1: 0.45, 2: 0.72, 3: 0.88, 4: 1.0, 5: 1.12}
SEGMENT_CURL = {1: 0.50, 2: 0.72, 3: 0.48}
FINGER_SPREAD = {1: 0.0, 2: -0.05, 3: 0.0, 4: 0.05, 5: 0.10}


def finger_curl_angles(amount, finger, segment):
    """Curl angle (rad) for one finger joint at grip `amount` 0..1."""
    return (amount * FINGER_CURL.get(finger, 0.9)
            * SEGMENT_CURL.get(segment, 0.5) * 1.35)


# --------------------------------------------------------------------- face
def _prim_bounds(asset, prim):
    p = prim["pos"]
    return p.min(axis=0), p.max(axis=0)


def _clusters_x(pos):
    """Split verts into left/right (x sign) cluster bounds."""
    out = {}
    for side, sel in (("L", pos[:, 0] > 0.002), ("R", pos[:, 0] < -0.002)):
        if sel.sum() > 4:
            p = pos[sel]
            out[side] = {"center": (p.min(0) + p.max(0)) / 2,
                         "size": p.max(0) - p.min(0),
                         "min": p.min(0), "max": p.max(0)}
    return out


def measure_face_landmarks(asset, roles, head_bounds):
    """Face landmarks from measured prim bounds, head-centre-local.

    Eyes/brows/lips/ears from their prims when present (library:
    Sclera/Iris + Hair brow strips; MPFB2: low-poly eyes, eyebrow,
    eyelashes, lips, ears). Nose tip from the most-forward body verts
    near the midline between eye and lip height. Missing landmarks are
    simply absent from the dict — overlays for them are skipped.
    """
    centre = np.asarray(head_bounds["center"], float)
    lm = {}

    def local(d):
        return {k: (v - centre if k in ("center", "min", "max") else v)
                for k, v in d.items()}

    for prim in asset.skinned_prims:
        name = (asset.material_names[prim["material"]]
                if prim["material"] is not None else "")
        p = prim["pos"]
        lo, hi = _prim_bounds(asset, prim)
        size = hi - lo
        if name == roles.get("sclera"):
            side = "L" if (lo[0] + hi[0]) / 2 > 0 else "R"
            lm[f"eye_{side}"] = local(
                {"center": (lo + hi) / 2, "size": size,
                 "min": lo, "max": hi})
        elif name == roles.get("eyes"):
            for side, d in _clusters_x(p).items():
                lm.setdefault(f"eye_{side}", local(d))
        elif name == roles.get("brows"):
            for side, d in _clusters_x(p).items():
                lm[f"brow_{side}"] = local(d)
        elif name == roles.get("lashes"):
            for side, d in _clusters_x(p).items():
                lm[f"lash_{side}"] = local(d)
        elif name == roles.get("lips"):
            lm["lips"] = local({"center": (lo + hi) / 2, "size": size,
                                "min": lo, "max": hi})
        elif name == roles.get("ears"):
            for side, d in _clusters_x(p).items():
                lm[f"ear_{side}"] = local(d)
        elif name == roles.get("hair"):
            # library rig: brow strips share the Hair material with the
            # scalp prim. Thin, wide, near eye height = brow strip.
            if size[1] < 0.02 and size[0] > 0.02:
                side = "L" if (lo[0] + hi[0]) / 2 > 0 else "R"
                lm.setdefault(f"brow_{side}", local(
                    {"center": (lo + hi) / 2, "size": size,
                     "min": lo, "max": hi}))
    # nose tip: most-forward body verts near midline, between eyes/chin
    body_name = roles.get("body")
    hh = float(head_bounds["half_extents"][1])
    best = None
    for prim in asset.skinned_prims:
        name = (asset.material_names[prim["material"]]
                if prim["material"] is not None else "")
        if name != body_name:
            continue
        p = prim["pos"]
        sel = ((np.abs(p[:, 0]) < 0.012)
               & (p[:, 1] > centre[1] - hh * 0.55)
               & (p[:, 1] < centre[1] + hh * 0.25))
        if sel.sum():
            cand = p[sel][np.argmax(p[sel][:, 2])]
            if best is None or cand[2] > best[2]:
                best = cand
    if best is not None:
        lm["nose_tip"] = {"center": best - centre}
    return lm


def _tube_along(points, radius, seg=8, flatten_y=0.55):
    """Small flattened tube along a point arc (eyelid/brow crescents)."""
    pts = [np.asarray(q, float) for q in points]
    pos, uv, idx = [], [], []
    for j, c in enumerate(pts):
        a = pts[max(j - 1, 0)]
        b = pts[min(j + 1, len(pts) - 1)]
        tan = b - a
        tan = tan / max(np.linalg.norm(tan), 1e-9)
        side = np.cross(tan, (0, 0, 1))
        if np.linalg.norm(side) < 1e-6:
            side = np.array([0.0, 1, 0])
        side = side / np.linalg.norm(side)
        up = np.cross(side, tan)
        taper = math.sin(math.pi * (j + 0.5) / len(pts)) ** 0.4
        r = radius * (0.35 + 0.65 * taper)
        for i in range(seg + 1):
            ang = i / seg * 2 * math.pi
            off = side * (math.cos(ang) * r * flatten_y) \
                + up * (math.sin(ang) * r)
            pos.append(tuple(c + off))
            uv.append((j / max(len(pts) - 1, 1), i / seg))
    for j in range(len(pts) - 1):
        for i in range(seg):
            a0 = j * (seg + 1) + i
            b0 = a0 + seg + 1
            idx += [a0, b0, a0 + 1, a0 + 1, b0, b0 + 1]
    return pos, uv, idx


def _ellipsoid_parts(radii, centre, seg=16, rings=10):
    rx, ry, rz = radii
    pos, uv, idx = [], [], []
    for j in range(rings + 1):
        phi = j / rings * math.pi
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            pos.append((centre[0] + math.cos(a) * math.sin(phi) * rx,
                        centre[1] + math.cos(phi) * ry,
                        centre[2] + math.sin(a) * math.sin(phi) * rz))
            uv.append((i / seg, j / rings))
    for j in range(rings):
        for i in range(seg):
            a0 = j * (seg + 1) + i
            b0 = a0 + seg + 1
            idx += [a0, b0, a0 + 1, a0 + 1, b0, b0 + 1]
    return pos, uv, idx


def face_overlay_parts(landmarks, head_bounds):
    """Eyelid/brow/lip overlay geometry, head-centre-local.

    Returns {"eyelid": [parts], "brow": [parts], "lips": [parts]}.
    Eyelid crescents sit on the measured eye bounds (upper lid line,
    skin-shadow material expected). Brow tubes are added ONLY when no
    brow prim/strip was measured; lip overlay ONLY when no lips prim
    exists (library rig) and is kept very flat. Nothing is placed from
    a guessed landmark.
    """
    hw, hh, hd = [float(v) for v in head_bounds["half_extents"]]
    out = {"eyelid": [], "brow": [], "lips": []}
    for side in ("L", "R"):
        eye = landmarks.get(f"eye_{side}")
        if eye is not None:
            c, size = eye["center"], eye["size"]
            ex = max(size[0] / 2, 0.011)
            ey = max(size[1] / 2, 0.008)
            front_z = eye["max"][2] if "max" in eye else c[2] + size[2] / 2
            pts = []
            for k in range(9):
                u = k / 8 * 2 - 1            # -1 inner .. 1 outer (local)
                pts.append((c[0] + u * ex * 1.02,
                            c[1] + ey * (0.78 - 0.38 * u * u),
                            front_z - 0.004 - 0.006 * u * u))
            out["eyelid"].append(_tube_along(pts, 0.0032))
            if f"brow_{side}" not in landmarks:
                pts = []
                for k in range(9):
                    u = k / 8 * 2 - 1
                    pts.append((c[0] + u * ex * 1.45,
                                c[1] + ey + hh * 0.16
                                - hh * 0.05 * (u - 0.2) ** 2,
                                front_z - 0.002 - 0.010 * u * u))
                out["brow"].append(_tube_along(pts, 0.0042, flatten_y=0.4))
    if "lips" not in landmarks and "nose_tip" in landmarks:
        nose = landmarks["nose_tip"]["center"]
        mouth_y = nose[1] - hh * 0.34
        mouth_z = nose[2] - hd * 0.16
        out["lips"].append(_ellipsoid_parts(
            (hw * 0.27, hh * 0.045, 0.007), (0, mouth_y + hh * 0.035,
                                             mouth_z)))
        out["lips"].append(_ellipsoid_parts(
            (hw * 0.24, hh * 0.055, 0.008), (0, mouth_y - hh * 0.045,
                                             mouth_z + 0.001)))
    return out
