"""50-second premium ABS explainer timeline (V3.0): deterministic in frame.

Seven scenes: problem -> inside the brake -> wheel-speed sensor ->
controller -> hydraulic pressure control (hold/reduce/restore) -> solution
in action -> final comparison.  Vehicle motion integrates a tyre-slip
braking model; technical scenes use selective slow motion (0.3-0.6x
illustrative speed) with object-tracked arrow/label annotations.
"""
import math
import numpy as np

import models
from engine import Item, Environment, srgb_to_linear
from geometry import (plane, rounded_box, cylinder, tube, cone,
                      mat_translate as T, mat_rot_x as RX, mat_rot_y as RY,
                      mat_rot_z as RZ, mat_scale as S)
from materials import material_library

FPS = 60
DURATION = 50.0
TOTAL_FRAMES = 3000
MATS = material_library()
CAR = models.build_car()
WHEEL = models.build_wheel_assembly()
HCU = models.build_hcu()
MASTER = models.build_master_cylinder()
ENVM = models.build_environment()
_BAY_MESHES = {
    "engine": rounded_box(0.78, 0.42, 0.72, 0.06),
    "engine_cover": rounded_box(0.70, 0.10, 0.60, 0.04),
    "battery": rounded_box(0.26, 0.20, 0.18, 0.02),
    "terminal": cylinder(0.03, 0.03, 0.05, 12),
    "skid": plane(1.0, 0.22, "skid"),
    "signal": tube([(1.28, 0.52, 0.70), (1.42, 0.78, 0.74),
                    (1.60, 0.90, 0.58), (1.68, 0.92, 0.48)], 0.0075, seg=8),
}

LANE_NEAR = 1.9
LANE_FAR = -1.9


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sstep(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def envelope(t, t0, t1, fade=0.45):
    return sstep(t0, t0 + fade, t) * (1 - sstep(t1 - fade, t1, t))


# ---------------------------------------------------------------- motion model
class CarMotion:
    """Integrates speed / position / wheel angle with a slip-ratio model."""

    def __init__(self, x0, segments):
        dt = 1.0 / 600.0
        n = int(DURATION / dt) + 1
        self.t = np.linspace(0, DURATION, n)
        self.x = np.zeros(n); self.v = np.zeros(n); self.wheel = np.zeros(n)
        x, v, wheel = x0, (segments[0][4] or 0.0), 0.0
        seg_i = 0
        for i, t in enumerate(self.t):
            while seg_i < len(segments) - 1 and t >= segments[seg_i][1]:
                seg_i += 1
                if segments[seg_i][4] is not None:
                    v = segments[seg_i][4]
            _, _, accel_fn, slip_fn, _ = segments[seg_i]
            a = accel_fn(t)
            if v <= 0 and a < 0:
                a = 0.0
            v = max(0.0, v + a * dt)
            x += v * dt
            slip = slip_fn(t)
            wheel -= (v / models.WHEEL_R) * (1.0 - slip) * dt
            self.x[i], self.v[i], self.wheel[i] = x, v, wheel
        self.dt = dt

    def at(self, t):
        i = clamp(t / self.dt, 0, len(self.t) - 1)
        i0 = int(i); f = i - i0
        i1 = min(i0 + 1, len(self.t) - 1)
        return (lerp(self.x[i0], self.x[i1], f),
                lerp(self.v[i0], self.v[i1], f),
                lerp(self.wheel[i0], self.wheel[i1], f))


def _abs_cycle(t, t0):
    if t < t0:
        return 0.0
    return math.sin((t - t0) * 2 * math.pi * 6.5)


HERO = CarMotion(-18.0, [
    # scene 1: cruise, sudden brake, lock (slow-motion illustrative decel)
    (0.0, 5.0,
     lambda t: -6.2 * sstep(2.0, 2.4, t),
     lambda t: sstep(3.0, 3.6, t),
     13.5),
    # scenes 2-5: stopped, technical inspection
    (5.0, 34.0, lambda t: 0.0, lambda t: 0.0, 0.0),
    # scene 6: ABS braking + steering around obstacle
    (34.0, 42.0,
     lambda t: -3.2 * sstep(35.8, 36.1, t) + 1.1 * _abs_cycle(t, 36.1) * sstep(36.1, 36.5, t),
     lambda t: 0.15 + 0.08 * _abs_cycle(t, 36.1) if t > 36.1 else 0.0,
     12.5),
    # scene 7: ABS car in comparison
    (42.0, 50.0,
     lambda t: -3.4 * sstep(43.6, 43.9, t) + 1.1 * _abs_cycle(t, 43.9) * sstep(43.9, 44.3, t),
     lambda t: 0.15 + 0.08 * _abs_cycle(t, 43.9) if t > 43.9 else 0.0,
     12.5),
])

HERO_X_S6 = HERO.at(34.0)[0]
HERO_X_S7 = HERO.at(42.0)[0]
CONE_S6_X = HERO.at(38.6)[0] + 13.0
CONE_S7_X = HERO.at(45.4)[0] + 13.5

NON_ABS = CarMotion(HERO_X_S7, [
    (0.0, 42.0, lambda t: 0.0, lambda t: 0.0, 0.0),
    (42.0, 50.0,
     lambda t: -6.0 * sstep(43.6, 43.9, t),
     lambda t: sstep(44.2, 44.7, t),
     12.5),
])


def hero_lane_z(t):
    if t < 34.0:
        return LANE_NEAR
    if t < 42.0:
        return lerp(LANE_NEAR, 0.05, sstep(38.6, 40.4, t))
    return lerp(LANE_NEAR, 0.10, sstep(45.4, 47.2, t))


def hero_yaw(t):
    if 34.0 <= t < 42.0:
        return -0.16 * math.sin(math.pi * sstep(38.6, 40.4, t))
    if t >= 42.0:
        return -0.17 * math.sin(math.pi * sstep(45.4, 47.2, t))
    if 3.6 < t < 5.0:
        return 0.02 * math.sin((t - 3.6) * 4.0) * (1 - sstep(4.4, 5.0, t))
    return 0.0


def hero_pitch(t):
    if t < 5.0:
        return -0.028 * sstep(2.0, 2.6, t) * (1 - sstep(4.5, 5.0, t))
    if 34.0 <= t < 42.0:
        return -0.020 * sstep(35.8, 36.3, t) * (1 - sstep(41.2, 42.0, t))
    if t >= 42.0:
        return -0.020 * sstep(43.6, 44.1, t)
    return 0.0


def steer_angle(t):
    if 34.0 <= t < 42.0:
        return 0.38 * math.sin(math.pi * sstep(38.6, 40.4, t))
    if t >= 42.0:
        return 0.40 * math.sin(math.pi * sstep(45.4, 47.2, t))
    return 0.0


# ---------------------------------------------------------------- camera
CAM_KEYS = [
    (0.0, (5.6, 1.50, 6.8), (0.2, 0.55, 0.0), 42),
    (2.2, (4.8, 1.25, 5.8), (0.7, 0.50, 0.0), 42),
    (3.6, (3.4, 0.95, 4.4), (1.2, 0.40, 0.5), 41),
    (5.0, (2.8, 0.90, 3.6), (1.38, 0.37, 0.75), 40),
    (6.8, (0.7, 1.05, 3.95), (1.38, 0.40, 0.95), 38),
    (11.0, (-0.2, 0.98, 3.7), (1.38, 0.38, 1.0), 38),
    (12.6, (0.35, 0.56, 2.45), (1.30, 0.46, 0.80), 35),
    (18.0, (0.20, 0.52, 2.30), (1.30, 0.46, 0.80), 35),
    (19.6, (1.7, 1.90, 3.6), (1.55, 0.75, 0.50), 38),
    (21.2, (3.0, 1.50, 2.6), (1.68, 0.78, 0.36), 38),
    (24.0, (2.8, 1.40, 2.45), (1.68, 0.72, 0.36), 38),
    (27.0, (2.75, 1.35, 2.40), (1.68, 0.70, 0.36), 38),
    (34.0, (2.6, 1.28, 2.30), (1.68, 0.70, 0.36), 38),
    (34.9, (3.2, 0.85, 4.2), (1.3, 0.40, 0.6), 40),
    (37.0, (4.2, 1.10, 5.2), (0.7, 0.50, 0.2), 42),
    (40.0, (4.6, 1.30, 5.6), (0.5, 0.50, 0.0), 42),
    (42.0, (5.0, 1.60, 6.2), (0.2, 0.50, -0.4), 43),
    (43.5, (5.4, 3.4, 7.6), (0.0, 0.40, -1.2), 44),
    (46.0, (4.8, 5.4, 8.8), (-0.8, 0.35, -1.4), 45),
    (50.0, (2.2, 6.4, 12.6), (-4.2, 0.40, -1.2), 46),
]


def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def camera_at(t, hero_pos):
    keys = CAM_KEYS
    if t <= keys[0][0]:
        _, off, tgt, fov = keys[0]
    elif t >= keys[-1][0]:
        _, off, tgt, fov = keys[-1]
    else:
        i = next(i for i in range(len(keys) - 1) if keys[i][0] <= t < keys[i + 1][0])
        t0, t1 = keys[i][0], keys[i + 1][0]
        u = (t - t0) / (t1 - t0)
        ue = u * u * (3 - 2 * u) * 0.45 + u * 0.55
        def interp(idx):
            pts = [np.array(keys[max(0, i - 1)][idx], float),
                   np.array(keys[i][idx], float),
                   np.array(keys[i + 1][idx], float),
                   np.array(keys[min(len(keys) - 1, i + 2)][idx], float)]
            return _catmull(*pts, ue)
        off = interp(1); tgt = interp(2)
        fov = float(_catmull(keys[max(0, i - 1)][3], keys[i][3],
                             keys[i + 1][3], keys[min(len(keys) - 1, i + 2)][3], ue))
    cam = hero_pos + np.array(off, float)
    target = hero_pos + np.array(tgt, float)
    return cam, target, float(fov)

def car_items(t, pos, yaw, pitch, wheel_angle, steer, *,
              explode=0.0, explode_x=0.0, caliper_shift=0.0, pad_clamp=0.0,
              rotor_extra_angle=0.0, highlights=None, ghost=0.0,
              abs_pulse=0.0, paint_key="paint"):
    """All items for one car. highlights: dict tag->amount for hero wheel."""
    highlights = highlights or {}
    items = []
    car_m = T(*pos) @ RY(yaw) @ RZ(pitch)
    alpha = 1.0 - ghost * 0.82
    for group in ("body", "trim", "interior", "glass"):
        for mesh, mat_key, local, tag in CAR[group]:
            mat = MATS[mat_key]
            if mat_key == "paint" and paint_key != "paint":
                mat = MATS[paint_key]
            if ghost > 0.01:
                mat = mat.copy(alpha=mat.alpha * alpha)
            items.append(Item(mesh, mat, car_m @ local,
                              cast_shadow=ghost < 0.5,
                              depth_write=ghost < 0.05))
    # wheels
    for ax, sgn, is_front in ((models.FRONT_AXLE_X, 1, True),
                              (models.FRONT_AXLE_X, -1, True),
                              (models.REAR_AXLE_X, 1, False),
                              (models.REAR_AXLE_X, -1, False)):
        hero_wheel = is_front and sgn > 0
        steer_m = RY(steer if is_front else 0.0)
        base = car_m @ T(ax, models.WHEEL_Y, sgn * models.TRACK_Z) @ steer_m
        if sgn < 0:
            base = base @ RY(math.pi)
        for mesh, mat_key, local, tag in WHEEL:
            m = base
            hl = 0.0
            if tag == "spin_tire":
                m = m @ T(explode_x if hero_wheel else 0.0, 0, explode if hero_wheel else 0.0) @ RZ(wheel_angle)
                hl = highlights.get("tire", 0.0) if hero_wheel else highlights.get("tire_all", 0.0)
            elif tag == "spin_rotor":
                m = m @ RZ(wheel_angle + (rotor_extra_angle if hero_wheel else 0.0))
                hl = highlights.get("rotor", 0.0) if hero_wheel else 0.0
            elif tag == "caliper":
                m = m @ T(0, 0, caliper_shift if hero_wheel else 0.0)
                hl = highlights.get("caliper", 0.0) if hero_wheel else abs_pulse * 0.55
            elif tag in ("pad_in", "pad_out"):
                if hero_wheel:
                    gap = (1.0 - pad_clamp) * 0.024
                    m = m @ T(0, 0, caliper_shift + (gap if tag == "pad_out" else -gap))
                    hl = highlights.get("caliper", 0.0)
            elif tag == "sensor":
                hl = highlights.get("sensor", 0.0) if hero_wheel else 0.0
            items.append(Item(mesh, MATS[mat_key], m @ local, highlight=hl))
    return items, car_m


def _ghost_alpha(t):
    return sstep(18.6, 19.6, t) * (1 - sstep(33.4, 34.4, t))


def hcu_phase(t):
    """Scene 5 pressure phases: 'hold' | 'reduce' | 'restore' | None."""
    if 24.0 <= t < 26.73:
        return "hold"
    if 26.73 <= t < 30.36:
        return "reduce"
    if 30.36 <= t < 34.2:
        return "restore"
    return None


def engine_bay_items(car_m, t):
    """HCU + ECU + master cylinder + engine, revealed by ghost body."""
    items = []
    items.append(Item(_BAY_MESHES["engine"], MATS["dark_steel"],
                      car_m @ T(1.62, 0.52, -0.18)))
    items.append(Item(_BAY_MESHES["engine_cover"], MATS["paint_dark"],
                      car_m @ T(1.62, 0.76, -0.18)))
    items.append(Item(_BAY_MESHES["battery"], MATS["hcu_dark"],
                      car_m @ T(1.95, 0.62, 0.52)))
    items.append(Item(_BAY_MESHES["terminal"], MATS["copper"],
                      car_m @ T(1.88, 0.745, 0.48)))
    items.append(Item(_BAY_MESHES["terminal"], MATS["dark_steel"],
                      car_m @ T(2.02, 0.745, 0.56)))

    hcu_pos = np.array([1.68, 0.66, 0.36])
    hcu_rot = RY(-0.18)
    hcu_m = car_m @ T(*hcu_pos) @ hcu_rot @ S(1.55)
    clip_local_z = lerp(0.30, -0.015, sstep(24.8, 26.0, t)) if t < 33.0 else \
        lerp(-0.015, 0.30, sstep(33.0, 34.0, t))
    rot_world = (car_m @ hcu_rot)[:3, :3]
    z_axis = rot_world @ np.array([0.0, 0.0, 1.0])
    origin_world = (car_m @ T(*hcu_pos))[:3, 3]
    plane_point = origin_world + z_axis * (clip_local_z * 1.55)
    clip = tuple(-z_axis) + (float(z_axis @ plane_point),)

    phase = hcu_phase(t)
    # slow valve cycling during reduce/restore; still during hold
    active, vphase = -1, 0.0
    if phase in ("reduce", "restore"):
        tt = t - (26.73 if phase == "reduce" else 30.36)
        active = int(tt / 0.62) % 4
        vphase = (tt / 0.62) % 1.0
    in_section = 18.6 < t < 34.4
    ecu_hl = 0.42 * envelope(t, 20.4, 23.8, 0.6)
    shell_hl = 0.30 * envelope(t, 24.4, 27.2, 0.6)
    for mesh, mat_key, local, tag in HCU:
        m = hcu_m @ local
        hl = 0.0
        item_clip = None
        if tag == "shell":
            item_clip = clip if in_section else None
            hl = shell_hl
        elif tag == "ecu":
            item_clip = clip if in_section else None
            hl = ecu_hl
        if tag.startswith("valve_"):
            idx = int(tag.split("_")[1])
            if phase == "hold":
                hl = 0.35 * envelope(t, 24.0, 26.73, 0.5)
            elif idx == active:
                lift = math.sin(vphase * math.pi) * 0.020
                m = m @ T(0, lift, 0)
                hl = 0.85
            if 26.4 < t < 29.2:
                hl = max(hl, 0.7 * envelope(t, 26.4, 29.2, 0.5) if idx == 1 else hl)
        if tag.startswith("channel_"):
            idx = int(tag.split("_")[1])
            if phase == "hold":
                hl = 0.45
            elif phase in ("reduce", "restore"):
                hl = 0.8 if idx == active else 0.15
            elif 28.4 < t < 31.2:
                hl = 0.55 * envelope(t, 28.4, 31.2, 0.5)
        items.append(Item(mesh, MATS[mat_key], m, highlight=hl, clip=item_clip))
    for mesh, mat_key, local, tag in MASTER:
        items.append(Item(mesh, MATS[mat_key],
                          car_m @ T(1.38, 0.88, -0.42) @ RY(0.1) @ S(1.25) @ local))
    return items


def _wrap_positions(centre, spacing, count, offset=0.0):
    base = math.floor((centre - offset) / spacing) * spacing + offset
    return [base + (k - count // 2) * spacing for k in range(count)]


def environment_items(t, hero_x):
    items = []
    road_mat = MATS["road"].copy(tex_repeat=(140 / 12.0, 1.0))
    items.append(Item(ENVM["road"], road_mat, T(hero_x, 0, 0), cast_shadow=False,
                      uv_offset=(hero_x / 12.0, 0.0)))
    for sgn in (1, -1):
        items.append(Item(ENVM["shoulder"], MATS["concrete"],
                          T(hero_x, 0.005, sgn * 4.35), cast_shadow=False))
        grass_mat = MATS["grass"].copy(tex_repeat=(28, 10))
        items.append(Item(ENVM["grass"], grass_mat,
                          T(hero_x, -0.02, sgn * (4.9 + 23)), cast_shadow=False,
                          uv_offset=(hero_x / 5.0, 0.0)))
    items.append(Item(ENVM["guard_rail"], MATS["steel"], T(hero_x, 0.62, -4.75),
                      cast_shadow=False))
    for x in _wrap_positions(hero_x, 4.0, 16):
        items.append(Item(ENVM["guard_post"], MATS["dark_steel"], T(x, 0.37, -4.78), cast_shadow=False))
    # branched trees, varied scale/rotation, set back from the road
    for i, x in enumerate(_wrap_positions(hero_x, 8.0, 13, offset=2.0)):
        trunk, canopy = ENVM["trees"][i % 6]
        for sgn, zz, sc in ((1, 12.5, 1.55), (-1, -10.0, 1.75)):
            g = T(x + (i % 3) * 1.4, 0, zz + (i % 2) * 3.2) @ RY(i * 1.93 + sgn * 2.1) \
                @ S(sc * (0.9 + (i % 4) * 0.09))
            near = abs(x - hero_x) < 16
            items.append(Item(trunk, MATS["trunk"], g, cast_shadow=near))
            items.append(Item(canopy, MATS[["foliage", "foliage2", "foliage3"][i % 3]], g, cast_shadow=near))
    # irregular bushes + rocks near the roadside
    for i, x in enumerate(_wrap_positions(hero_x, 5.5, 14, offset=1.0)):
        for sgn, zz in ((1, 6.8), (-1, -6.1)):
            items.append(Item(ENVM["bushes"][i % 3],
                              MATS["foliage2" if i % 2 else "foliage3"],
                              T(x, 0.18, zz + (i % 3) * 0.45) @ RY(i * 2.4 + sgn)
                              @ S(1.5, 1.15, 1.5),
                              cast_shadow=abs(x - hero_x) < 14))
    for i, x in enumerate(_wrap_positions(hero_x, 11.0, 8, offset=4.0)):
        for sgn, zz in ((1, 5.6), (-1, -5.4)):
            items.append(Item(ENVM["rocks"][i % 3], MATS["concrete"],
                              T(x + (i % 2) * 2.0, 0.10, zz) @ RY(i * 1.3 + sgn)
                              @ S(0.8 + (i % 3) * 0.35),
                              cast_shadow=abs(x - hero_x) < 14))
    for i, x in enumerate(_wrap_positions(hero_x, 18.0, 7, offset=6.0)):
        for mesh, mat_key, local, tag in ENVM["lamp"]:
            items.append(Item(mesh, MATS[mat_key], T(x + 9, 0, -5.1) @ local,
                              cast_shadow=False))
    for i, x in enumerate(_wrap_positions(hero_x, 85.0, 4, offset=20.0)):
        items.append(Item(ENVM["hill"], MATS["hill"],
                          T(x, -3.5, -62 - (i % 2) * 14) @ S(46, 13, 22),
                          cast_shadow=False))
        items.append(Item(ENVM["hill"], MATS["hill"],
                          T(x + 40, -4.5, 68) @ S(52, 15, 24), cast_shadow=False))
    for x in _wrap_positions(hero_x, 55.0, 3, offset=30.0):
        items.append(Item(ENVM["sign_post"], MATS["lamp_pole"], T(x, 1.3, -5.6), cast_shadow=False))
        items.append(Item(ENVM["sign_board"], MATS["sign"], T(x, 2.9, -5.6) @ RY(0.12), cast_shadow=False))
    # obstacles
    if 33.0 < t < 42.2:
        for mesh, mat_key, local, tag in ENVM["cone"]:
            items.append(Item(mesh, MATS[mat_key], T(CONE_S6_X, 0, LANE_NEAR) @ S(1.25) @ local))
            items.append(Item(mesh, MATS[mat_key], T(CONE_S6_X + 1.6, 0, LANE_NEAR + 0.9) @ S(1.1) @ local))
    if t >= 41.6:
        for zz in (LANE_NEAR, LANE_FAR):
            for mesh, mat_key, local, tag in ENVM["cone"]:
                items.append(Item(mesh, MATS[mat_key], T(CONE_S7_X, 0, zz) @ S(1.25) @ local))
    return items


def skid_items(t):
    items = []
    skid_mesh = _BAY_MESHES["skid"]
    if t > 3.6:
        x_lock = HERO.at(3.6)[0]
        x_now = HERO.at(min(t, 5.0))[0]
        for ax in (models.FRONT_AXLE_X, models.REAR_AXLE_X):
            for sgn in (1, -1):
                x0 = x_lock + ax - 0.1
                x1 = x_now + ax
                length = max(0.01, x1 - x0)
                items.append(Item(skid_mesh, MATS["skid"],
                                  T((x0 + x1) / 2, 0.006, LANE_NEAR + sgn * models.TRACK_Z)
                                  @ S(length, 1, 1), cast_shadow=False, depth_write=False))
    if t > 44.7:
        x_lock = NON_ABS.at(44.7)[0]
        x_now = NON_ABS.at(t)[0]
        for ax in (models.FRONT_AXLE_X, models.REAR_AXLE_X):
            for sgn in (1, -1):
                x0 = x_lock + ax - 0.1
                x1 = x_now + ax
                length = max(0.01, x1 - x0)
                items.append(Item(skid_mesh, MATS["skid"],
                                  T((x0 + x1) / 2, 0.006, LANE_FAR + sgn * models.TRACK_Z)
                                  @ S(length, 1, 1), cast_shadow=False, depth_write=False))
    return items


def steering_path_items(t):
    """Golden path arrows on the road in the final comparison."""
    if t < 45.2:
        return []
    fade = sstep(45.2, 46.0, t)
    mat = MATS["yellow_paint"].copy(alpha=0.85 * fade, emissive_strength=1.1)
    items = []
    # ABS car curved steering path
    pts = []
    for k in range(9):
        tt = 44.6 + k * 0.42
        pts.append((HERO.at(tt)[0] + 2.6, 0.03, hero_lane_z(tt)))
    items.append(Item(tube(pts, 0.055, seg=8), mat, T(0, 0, 0),
                      cast_shadow=False, depth_write=False))
    head = cone(0.20, 0.55, 16)
    items.append(Item(head, mat,
                      T(pts[-1][0] + 0.25, 0.03, pts[-1][2]) @ RZ(-math.pi / 2) @ RY(0.35),
                      cast_shadow=False, depth_write=False))
    # non-ABS straight locked path
    pts2 = [(NON_ABS.at(44.6)[0] + 2.6, 0.03, LANE_FAR),
            (NON_ABS.at(47.5)[0] + 2.6, 0.03, LANE_FAR)]
    mat2 = MATS["yellow_paint"].copy(alpha=0.45 * fade, emissive_strength=0.7)
    items.append(Item(tube(pts2, 0.055, seg=8), mat2, T(0, 0, 0),
                      cast_shadow=False, depth_write=False))
    items.append(Item(head, mat2,
                      T(pts2[-1][0] + 0.25, 0.03, LANE_FAR) @ RZ(-math.pi / 2),
                      cast_shadow=False, depth_write=False))
    return items


def particles_at(t, hero_pos):
    parts = []
    yellow = srgb_to_linear((1.0, 0.831, 0.0))
    if 3.55 < t < 6.4:
        for i in range(110):
            ts = 3.6 + (i % 55) * 0.03
            age = t - ts
            if age < 0 or age > 1.3:
                continue
            ax = models.FRONT_AXLE_X if i < 70 else models.REAR_AXLE_X
            sgn = 1 if i % 3 else -1
            x_spawn = HERO.at(ts)[0] + ax
            drift = np.array([-age * 1.1, 0.10 + age * 0.55, sgn * age * 0.35])
            jitter = np.array([math.sin(i * 12.9898) * 0.16, math.sin(i * 78.233) * 0.05,
                               math.cos(i * 37.7) * 0.10])
            pos = np.array([x_spawn, 0.10, LANE_NEAR + sgn * models.TRACK_Z]) + drift + jitter
            alpha = 0.22 * (1 - age / 1.3) * sstep(0, 0.12, age)
            parts.append((pos, 0.14 + age * 0.42, (0.82, 0.83, 0.85, alpha)))
    if 44.6 < t < 47.6:
        for i in range(90):
            ts = 44.7 + (i % 45) * 0.032
            age = t - ts
            if age < 0 or age > 1.25:
                continue
            ax = models.FRONT_AXLE_X if i < 58 else models.REAR_AXLE_X
            sgn = 1 if i % 3 else -1
            x_spawn = NON_ABS.at(ts)[0] + ax
            pos = np.array([x_spawn - age * 1.0, 0.10 + age * 0.5,
                            LANE_FAR + sgn * models.TRACK_Z + sgn * age * 0.3])
            alpha = 0.21 * (1 - age / 1.25) * sstep(0, 0.12, age)
            parts.append((pos, 0.15 + age * 0.5, (0.82, 0.83, 0.85, alpha)))
    for t0 in (36.1, 43.9):
        if t0 < t < t0 + 2.8:
            for i in range(26):
                ts = t0 + i * 0.105
                age = t - ts
                if age < 0 or age > 0.7:
                    continue
                x_spawn = HERO.at(ts)[0] + models.FRONT_AXLE_X
                z = hero_lane_z(ts) + models.TRACK_Z
                pos = np.array([x_spawn - age * 0.8, 0.08 + age * 0.35, z + age * 0.2])
                parts.append((pos, 0.10 + age * 0.3, (0.85, 0.86, 0.87, 0.13 * (1 - age / 0.7))))
    # sensor signal dots -> controller (scene 4, slow illustrative travel)
    if 18.8 < t < 23.8:
        path = [np.array(p, float) for p in
                [(1.28, 0.52, 0.70), (1.42, 0.78, 0.74), (1.60, 0.90, 0.58),
                 (1.68, 0.92, 0.48)]]
        fade = sstep(18.8, 19.4, t) * (1 - sstep(23.3, 23.8, t))
        for i in range(8):
            u = (t * 0.42 + i / 8.0) % 1.0
            seg = min(2, int(u * 3)); f = u * 3 - seg
            p = path[seg] * (1 - f) + path[seg + 1] * f
            glow = 2.6 * fade
            parts.append((hero_pos + p, 0.030, (yellow[0] * glow, yellow[1] * glow,
                                                yellow[2] * glow, 0.95 * fade)))
    # hydraulic flow dots: still in HOLD, moving in REDUCE / RESTORE
    phase = hcu_phase(t)
    if phase in ("reduce", "restore") or (24.6 < t < 27.0):
        fade = sstep(24.6, 25.2, t) * (1 - sstep(33.8, 34.2, t))
        tt = t - (26.73 if phase == "reduce" else 30.36 if phase == "restore" else 24.6)
        active = int(tt / 0.62) % 4
        vx = -0.123 + active * 0.082
        speed = 0.85 if phase else 0.5
        for i in range(10):
            u = (t * speed + i / 10.0) % 1.0
            if phase == "restore":
                u = 1.0 - u
            if u < 0.55:
                local = np.array([lerp(-0.17, vx, u / 0.55), 0.045, 0.045])
                col = srgb_to_linear((0.95, 0.50, 0.15))
            else:
                f = (u - 0.55) / 0.45
                local = np.array([vx, lerp(0.045, -0.05, f), lerp(0.045, -0.055, f)])
                col = srgb_to_linear((1.0, 0.831, 0.0))
            hcu_m = T(*hero_pos) @ T(1.68, 0.66, 0.36) @ RY(-0.18) @ S(1.55)
            world = (hcu_m @ np.append(local, 1.0))[:3]
            glow = 2.2 * fade
            parts.append((world, 0.020, (col[0] * glow, col[1] * glow,
                                         col[2] * glow, 0.95 * fade)))
    return parts


def signal_path_item(t, hero_pos):
    if not (18.8 < t < 23.8):
        return []
    fade = sstep(18.8, 19.4, t) * (1 - sstep(23.3, 23.8, t))
    mat = MATS["yellow_paint"].copy(alpha=0.4 * fade, emissive_strength=1.6)
    return [Item(_BAY_MESHES["signal"], mat, T(*hero_pos),
                 cast_shadow=False, additive=True, depth_write=False)]


def annotations_at(t, hero_pos):
    """Object-tracked labels: (text, hero-local anchor, t0, t1, side, dy)."""
    specs = [
        ("LOCKED WHEEL", (1.38, 0.30, 0.95), 3.55, 5.05, 1, -230),
        ("BRAKE ROTOR", (1.38, 0.52, 0.82), 6.9, 8.6, 1, -240),
        ("BRAKE CALIPER", (1.22, 0.42, 0.85), 8.4, 10.0, -1, -210),
        ("BRAKE PADS", (1.24, 0.36, 0.88), 9.8, 11.3, 1, -190),
        ("WHEEL SPEED SENSOR", (1.30, 0.47, 0.80), 12.3, 15.4, 1, -260),
        ("ENCODER RING", (1.30, 0.26, 0.80), 14.8, 17.8, -1, -30),
        ("ABS CONTROLLER - ECU", (1.66, 0.76, 0.60), 20.6, 23.9, 1, -250),
        ("HYDRAULIC CONTROL UNIT", (1.62, 0.70, 0.58), 24.7, 27.4, -1, -270),
        ("SOLENOID VALVE", (1.74, 0.84, 0.50), 26.6, 29.4, 1, -230),
        ("BRAKE FLUID", (1.55, 0.60, 0.64), 28.6, 31.4, 1, 90),
        ("HYDRAULIC PRESSURE", (1.82, 0.62, 0.60), 31.6, 34.1, -1, 80),
    ]
    out = []
    for text, local, t0, t1, side, dy in specs:
        a = envelope(t, t0, t1, 0.5)
        if a <= 0.01:
            continue
        out.append({"text": text,
                    "point": hero_pos + np.array(local, float),
                    "alpha": a,
                    "draw": sstep(t0, t0 + 0.65, t),
                    "side": side, "dy": dy})
    return out


_REAL_KEYS = [0, 5, 12, 19, 24, 35, 43, 50]
_ANIM_KEYS = [0, 5, 11, 18, 24, 34, 42, 50]


def remap(t_real):
    """V4 storyboard time -> internal animation time (scene boundaries:
    0-5 problem, 5-12 brake, 12-19 sensor, 19-24 controller,
    24-35 hydraulics, 35-43 solution, 43-50 comparison)."""
    for i in range(len(_REAL_KEYS) - 1):
        if t_real <= _REAL_KEYS[i + 1]:
            u = (t_real - _REAL_KEYS[i]) / (_REAL_KEYS[i + 1] - _REAL_KEYS[i])
            return lerp(_ANIM_KEYS[i], _ANIM_KEYS[i + 1], u)
    return 50.0


def frame_state(frame):
    """Returns (items, particles, cam, target, fov, env, shadow_center, annotations)."""
    t = remap(frame / FPS)
    hx, hv, hwheel = HERO.at(t)
    hero_pos = np.array([hx, 0.0, hero_lane_z(t)])
    ghost = _ghost_alpha(t)

    explode = 0.58 * sstep(5.8, 7.2, t) * (1 - sstep(17.4, 18.6, t))
    explode_x = (0.58 * sstep(6.0, 7.4, t) + 0.45 * sstep(11.6, 12.6, t)) \
        * (1 - sstep(17.4, 18.6, t))
    caliper_shift = 0.22 * sstep(7.6, 8.6, t) * (1 - sstep(10.6, 11.4, t))
    pad_clamp = sstep(9.8, 10.8, t) * (1 - sstep(11.2, 11.8, t))
    # slow-motion technical replay: rotor spins slowly, easing to near-lock
    rotor_extra = 0.0
    if 5.0 < t < 18.6:
        spin_t = min(t, 15.5) - 5.0
        rotor_extra = -1.55 * spin_t
        if t > 15.5:
            rotor_extra += -1.55 * 0.9 * (1 - math.exp(-(t - 15.5) / 0.9))
    highlights = {}
    if 3.5 < t < 5.1:
        highlights["tire"] = 0.34 * envelope(t, 3.5, 5.1, 0.4)
    highlights["rotor"] = 0.55 * envelope(t, 6.9, 8.6, 0.5)
    highlights["caliper"] = max(0.7 * envelope(t, 8.4, 10.0, 0.5),
                                0.7 * envelope(t, 9.8, 11.3, 0.5))
    highlights["sensor"] = 0.75 * envelope(t, 12.3, 15.4, 0.5)
    if 14.8 < t < 17.8:
        highlights["rotor"] = max(highlights["rotor"],
                                  0.45 * envelope(t, 14.8, 17.8, 0.5))
    abs_pulse = 0.0
    if 36.1 < t < 42.0:
        abs_pulse = 0.5 + 0.5 * _abs_cycle(t, 36.1)
        highlights["tire"] = 0.20
    if t >= 43.9:
        abs_pulse = 0.5 + 0.5 * _abs_cycle(t, 43.9)
        highlights["tire"] = 0.20

    items = []
    items += environment_items(t, hx)
    items += skid_items(t)
    items += steering_path_items(t)
    hero_items, car_m = car_items(
        t, hero_pos, hero_yaw(t), hero_pitch(t), hwheel, steer_angle(t),
        explode=explode, explode_x=explode_x, caliper_shift=caliper_shift,
        pad_clamp=pad_clamp, rotor_extra_angle=rotor_extra,
        highlights=highlights, ghost=ghost, abs_pulse=abs_pulse)
    items += hero_items
    if 18.2 < t < 34.6:
        items += engine_bay_items(car_m, t)
    items += signal_path_item(t, hero_pos)

    if t >= 41.6:
        nx, nv, nwheel = NON_ABS.at(t)
        n_pos = np.array([nx, 0.0, LANE_FAR])
        n_yaw = 0.025 * math.sin((t - 44.7) * 4.0) * (1 - sstep(46.6, 47.6, t)) \
            if t > 44.7 else 0.0
        n_pitch = -0.028 * sstep(43.6, 44.1, t) * (1 - sstep(46.8, 47.6, t))
        n_high = {"tire": 0.42 * envelope(t, 44.6, 48.2, 0.5)}
        n_items, _ = car_items(t, n_pos, n_yaw, n_pitch, nwheel, 0.0,
                               highlights=n_high, paint_key="paint_dark")
        items += n_items

    cam, target, fov = camera_at(t, hero_pos)
    env = Environment()
    if 5.0 < t < 34.0:
        env.shadow_radius = 5.5
        env.fog_density = 0.006
        env.fill_color = tuple(c * 1.9 for c in env.fill_color)
        env.sky_ambient = tuple(c * 1.25 for c in env.sky_ambient)
        env.exposure = 1.18
    elif t >= 42.0:
        env.shadow_radius = 17.0
    shadow_center = hero_pos + np.array([0.6, 0, -0.9 if t >= 42 else 0.0])
    particles = particles_at(t, hero_pos)
    annotations = annotations_at(t, hero_pos)
    return items, particles, cam, target, fov, env, shadow_center, annotations
