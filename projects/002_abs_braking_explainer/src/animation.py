"""30-second ABS explainer timeline: deterministic function of frame index.

Scenes (5 s each): problem -> why it locks -> sensor -> hydraulic control ->
solution in action -> final comparison.  Vehicle motion integrates a simple
tyre-slip braking model (deceleration + slip ratio), not arbitrary keyframes.
"""
import math
import numpy as np

import models
from engine import Item, Environment, srgb_to_linear
from geometry import (plane, rounded_box, cylinder, tube,
                      mat_translate as T, mat_rot_x as RX, mat_rot_y as RY,
                      mat_rot_z as RZ, mat_scale as S)
from materials import material_library

FPS = 60
DURATION = 30.0
TOTAL_FRAMES = 1800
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
CONE_S5_X = 63.0
CONE_S6_X = 98.0


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sstep(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- motion model
class CarMotion:
    """Integrates speed / position / wheel angle with a slip-ratio model."""

    def __init__(self, x0, segments):
        """segments: list of (t_start, t_end, accel_fn(t)->a, slip_fn(t)->slip,
        v_start or None to continue)."""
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
    """ABS pressure cycling: deceleration oscillates as pressure is
    held / reduced / restored several times per second."""
    if t < t0:
        return 0.0
    return math.sin((t - t0) * 2 * math.pi * 6.5)


HERO = CarMotion(-16.0, [
    # scene 1: cruise, sudden brake, wheels lock, skid to stop
    (0.0, 5.0,
     lambda t: -7.6 * sstep(2.0, 2.35, t),
     lambda t: sstep(2.85, 3.15, t),
     13.5),
    # scenes 2-4: stopped, technical inspection
    (5.0, 20.0, lambda t: 0.0, lambda t: 0.0, 0.0),
    # scene 5: ABS braking + steering around obstacle
    (20.0, 25.0,
     lambda t: -3.35 * sstep(21.3, 21.6, t) + 1.15 * _abs_cycle(t, 21.6) * sstep(21.6, 22.0, t),
     lambda t: 0.15 + 0.08 * _abs_cycle(t, 21.6) if t > 21.6 else 0.0,
     12.5),
    # scene 6: ABS car in comparison
    (25.0, 30.0,
     lambda t: -3.55 * sstep(26.0, 26.3, t) + 1.15 * _abs_cycle(t, 26.3) * sstep(26.3, 26.7, t),
     lambda t: 0.15 + 0.08 * _abs_cycle(t, 26.3) if t > 26.3 else 0.0,
     12.5),
])

# hero x at scene boundaries (for placement of props)
HERO_X_STOP = HERO.at(5.0)[0]
HERO_X_S5 = HERO.at(20.0)[0]
HERO_X_S6 = HERO.at(25.0)[0]

NON_ABS = CarMotion(HERO_X_S6, [
    (0.0, 25.0, lambda t: 0.0, lambda t: 0.0, 0.0),
    (25.0, 30.0,
     lambda t: -6.3 * sstep(26.0, 26.3, t),
     lambda t: sstep(26.55, 26.85, t),
     12.5),
])


def hero_lane_z(t):
    if t < 20.0:
        return LANE_NEAR
    if t < 25.0:
        return lerp(LANE_NEAR, 0.05, sstep(22.60, 24.10, t))
    return lerp(LANE_NEAR, 0.10, sstep(26.85, 28.15, t))


def hero_yaw(t):
    if 20.0 <= t < 25.0:
        return -0.16 * math.sin(math.pi * sstep(22.60, 24.10, t))
    if t >= 25.0:
        return -0.17 * math.sin(math.pi * sstep(26.85, 28.15, t))
    if 3.15 < t < 5.0:
        return 0.022 * math.sin((t - 3.15) * 5.0) * (1 - sstep(4.2, 5.0, t))
    return 0.0


def hero_pitch(t):
    """Nose dive under braking."""
    if t < 5.0:
        return -0.028 * sstep(2.0, 2.5, t) * (1 - sstep(4.3, 5.0, t))
    if 20.0 <= t < 25.0:
        return -0.020 * sstep(21.3, 21.8, t)
    if t >= 25.0:
        return -0.020 * sstep(26.0, 26.5, t)
    return 0.0


def steer_angle(t):
    if 20.0 <= t < 25.0:
        return 0.38 * math.sin(math.pi * sstep(22.60, 24.10, t))
    if t >= 25.0:
        return 0.40 * math.sin(math.pi * sstep(26.85, 28.15, t))
    return 0.0


# ---------------------------------------------------------------- camera
# (t, offset from hero origin, target offset from hero origin, fov)
CAM_KEYS = [
    (0.0, (5.4, 1.55, 6.6), (0.3, 0.55, 0.0), 42),
    (2.0, (4.7, 1.28, 5.7), (0.6, 0.50, 0.0), 42),
    (3.2, (3.5, 0.98, 4.5), (1.05, 0.40, 0.35), 42),
    (5.0, (2.75, 0.88, 3.55), (1.38, 0.37, 0.75), 40),
    (6.8, (0.05, 1.02, 3.80), (1.38, 0.38, 1.02), 38),
    (10.0, (-0.15, 0.96, 3.62), (1.38, 0.38, 1.0), 38),
    (11.2, (0.30, 0.54, 2.40), (1.30, 0.46, 0.80), 35),
    (15.0, (0.22, 0.52, 2.30), (1.30, 0.46, 0.80), 35),
    (15.7, (1.55, 1.95, 3.55), (1.68, 0.70, 0.36), 38),
    (16.4, (2.85, 1.42, 2.42), (1.68, 0.70, 0.36), 38),
    (20.0, (2.62, 1.30, 2.26), (1.68, 0.70, 0.36), 38),
    (21.2, (5.5, 1.75, 6.3), (0.3, 0.55, 0.0), 42),
    (22.6, (4.5, 1.18, 5.1), (0.8, 0.48, 0.0), 42),
    (24.2, (3.7, 1.0, 4.7), (0.9, 0.45, 0.0), 42),
    (25.0, (5.0, 2.4, 6.6), (0.0, 0.45, -0.9), 43),
    (26.2, (5.2, 5.6, 7.8), (-0.4, 0.35, -1.6), 44),
    (28.0, (4.4, 5.2, 8.6), (-1.2, 0.35, -1.4), 45),
    (30.0, (3.2, 6.6, 12.8), (-4.8, 0.40, -1.2), 46),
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
        # ease segment ends slightly for motivated moves
        ue = u * u * (3 - 2 * u) * 0.35 + u * 0.65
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


# ---------------------------------------------------------------- assembly
def _ghost_alpha(t):
    ghost = sstep(15.2, 16.2, t) * (1 - sstep(19.55, 20.35, t))
    return ghost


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


def engine_bay_items(car_m, t):
    """HCU + master cylinder + engine, revealed by ghost body in scene 4."""
    items = []
    # engine block + cover + battery (context, mostly hidden when body opaque)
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
    # cross-section clip sweep (local +Z face removed progressively)
    clip_local_z = lerp(0.30, -0.015, sstep(16.3, 17.3, t)) if t < 19.3 else \
        lerp(-0.015, 0.30, sstep(19.3, 20.0, t))
    # world clip plane: keep points with local z <= clip_local_z
    rot_world = (car_m @ hcu_rot)[:3, :3]
    z_axis = rot_world @ np.array([0.0, 0.0, 1.0])
    origin_world = (car_m @ T(*hcu_pos))[:3, 3]
    plane_point = origin_world + z_axis * (clip_local_z * 1.55)
    clip = tuple(-z_axis) + (float(z_axis @ plane_point),)

    active = int((t - 17.3) / 0.55) % 4 if t > 17.3 else -1
    phase = ((t - 17.3) / 0.55) % 1.0 if t > 17.3 else 0.0
    in_section = 15.2 < t < 20.4
    for mesh, mat_key, local, tag in HCU:
        m = hcu_m @ local
        hl = 0.0
        item_clip = None
        if tag in ("shell", "ecu"):
            item_clip = clip if in_section else None
            hl = 0.07 * sstep(15.4, 16.2, t) * (1 - sstep(19.5, 20.2, t))
        if tag.startswith("valve_"):
            idx = int(tag.split("_")[1])
            if idx == active:
                lift = math.sin(phase * math.pi) * 0.020
                m = m @ T(0, lift, 0)
                hl = 0.95
        if tag.startswith("channel_"):
            idx = int(tag.split("_")[1])
            hl = 0.85 if idx == active else 0.12
        items.append(Item(mesh, MATS[mat_key], m, highlight=hl, clip=item_clip))
    for mesh, mat_key, local, tag in MASTER:
        items.append(Item(mesh, MATS[mat_key],
                          car_m @ T(1.38, 0.88, -0.42) @ RY(0.1) @ S(1.25) @ local))
    return items, (car_m, hcu_pos, active, phase)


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
    # guardrail far side + posts
    items.append(Item(ENVM["guard_rail"], MATS["steel"], T(hero_x, 0.62, -4.75),
                      cast_shadow=False))
    for x in _wrap_positions(hero_x, 4.0, 16):
        items.append(Item(ENVM["guard_post"], MATS["dark_steel"], T(x, 0.37, -4.78), cast_shadow=False))
    # trees + bushes both sides
    for i, x in enumerate(_wrap_positions(hero_x, 9.0, 12, offset=2.0)):
        trunk, canopy = ENVM["trees"][i % 4]
        for sgn, zz, sc in ((1, 13.0, 1.7), (-1, -10.5, 1.9)):
            g = T(x + (i % 3) * 1.3, 0, zz + (i % 2) * 3.0) @ RY(i * 1.7 + sgn) @ S(sc)
            near = abs(x - hero_x) < 16
            items.append(Item(trunk, MATS["trunk"], g, cast_shadow=near))
            items.append(Item(canopy, MATS[["foliage", "foliage2", "foliage3"][i % 3]], g, cast_shadow=near))
    for i, x in enumerate(_wrap_positions(hero_x, 5.5, 14, offset=1.0)):
        for sgn, zz in ((1, 6.6), (-1, -5.9)):
            items.append(Item(ENVM["bush"], MATS["foliage2" if i % 2 else "foliage3"],
                              T(x, 0.32, zz + (i % 3) * 0.4) @ S(1.3, 0.85, 1.3),
                              cast_shadow=abs(x - hero_x) < 14))
    # lamp posts
    for i, x in enumerate(_wrap_positions(hero_x, 18.0, 7, offset=6.0)):
        for mesh, mat_key, local, tag in ENVM["lamp"]:
            items.append(Item(mesh, MATS[mat_key], T(x + 9, 0, -5.1) @ local,
                              cast_shadow=False))
    # distant hills
    for i, x in enumerate(_wrap_positions(hero_x, 85.0, 4, offset=20.0)):
        items.append(Item(ENVM["hill"], MATS["hill"],
                          T(x, -3.5, -62 - (i % 2) * 14) @ S(46, 13, 22),
                          cast_shadow=False))
        items.append(Item(ENVM["hill"], MATS["hill"],
                          T(x + 40, -4.5, 68) @ S(52, 15, 24), cast_shadow=False))
    # road sign (blank board, no text)
    for x in _wrap_positions(hero_x, 55.0, 3, offset=30.0):
        items.append(Item(ENVM["sign_post"], MATS["lamp_pole"], T(x, 1.3, -5.6), cast_shadow=False))
        items.append(Item(ENVM["sign_board"], MATS["sign"], T(x, 2.9, -5.6) @ RY(0.12), cast_shadow=False))
    # obstacles
    if 19.0 < t < 25.2:
        for mesh, mat_key, local, tag in ENVM["cone"]:
            items.append(Item(mesh, MATS[mat_key], T(CONE_S5_X, 0, LANE_NEAR) @ S(1.25) @ local))
            items.append(Item(mesh, MATS[mat_key], T(CONE_S5_X + 1.6, 0, LANE_NEAR + 0.9) @ S(1.1) @ local))
    if t >= 24.6:
        for zz in (LANE_NEAR, LANE_FAR):
            for mesh, mat_key, local, tag in ENVM["cone"]:
                items.append(Item(mesh, MATS[mat_key], T(CONE_S6_X, 0, zz) @ S(1.25) @ local))
    return items


def skid_items(t):
    items = []
    skid_mesh = _BAY_MESHES["skid"]
    # scene 1 hero skid marks (remain visible through technical scenes)
    if t > 3.15:
        x_lock = HERO.at(3.15)[0]
        x_now = HERO.at(min(t, 5.0))[0]
        for ax in (models.FRONT_AXLE_X, models.REAR_AXLE_X):
            for sgn in (1, -1):
                x0 = x_lock + ax - 0.1
                x1 = x_now + ax
                length = max(0.01, x1 - x0)
                items.append(Item(skid_mesh, MATS["skid"],
                                  T((x0 + x1) / 2, 0.006, LANE_NEAR + sgn * models.TRACK_Z)
                                  @ S(length, 1, 1), cast_shadow=False, depth_write=False))
    # scene 6 non-ABS skid marks
    if t > 26.85:
        x_lock = NON_ABS.at(26.85)[0]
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


def particles_at(t, hero_pos):
    parts = []
    yellow = srgb_to_linear((1.0, 0.831, 0.0))
    # --- tyre smoke, scene 1 lock-up
    if 3.1 < t < 6.2:
        for i in range(110):
            ts = 3.15 + (i % 55) * 0.028
            age = t - ts
            if age < 0 or age > 1.25:
                continue
            ax = models.FRONT_AXLE_X if i < 70 else models.REAR_AXLE_X
            sgn = 1 if i % 3 else -1
            x_spawn = HERO.at(ts)[0] + ax
            drift = np.array([-age * 1.1, 0.10 + age * 0.55, sgn * age * 0.35])
            jitter = np.array([math.sin(i * 12.9898) * 0.16, math.sin(i * 78.233) * 0.05,
                               math.cos(i * 37.7) * 0.10])
            pos = np.array([x_spawn, 0.10, LANE_NEAR + sgn * models.TRACK_Z]) + drift + jitter
            alpha = 0.22 * (1 - age / 1.25) * sstep(0, 0.12, age)
            parts.append((pos, 0.14 + age * 0.42, (0.82, 0.83, 0.85, alpha)))
    # --- tyre smoke, scene 6 non-ABS
    if 26.8 < t < 29.6:
        for i in range(90):
            ts = 26.85 + (i % 45) * 0.03
            age = t - ts
            if age < 0 or age > 1.2:
                continue
            ax = models.FRONT_AXLE_X if i < 58 else models.REAR_AXLE_X
            sgn = 1 if i % 3 else -1
            x_spawn = NON_ABS.at(ts)[0] + ax
            pos = np.array([x_spawn - age * 1.0, 0.10 + age * 0.5,
                            LANE_FAR + sgn * models.TRACK_Z + sgn * age * 0.3])
            alpha = 0.21 * (1 - age / 1.2) * sstep(0, 0.12, age)
            parts.append((pos, 0.15 + age * 0.5, (0.82, 0.83, 0.85, alpha)))
    # --- light ABS puffs scene 5/6 (wheels keep rotating: only faint dust)
    for t0, lane, motion in ((21.6, None, HERO), (26.3, None, HERO)):
        if t0 < t < t0 + 2.6:
            for i in range(26):
                ts = t0 + i * 0.1
                age = t - ts
                if age < 0 or age > 0.7:
                    continue
                x_spawn = motion.at(ts)[0] + models.FRONT_AXLE_X
                z = hero_lane_z(ts) + models.TRACK_Z
                pos = np.array([x_spawn - age * 0.8, 0.08 + age * 0.35, z + age * 0.2])
                parts.append((pos, 0.10 + age * 0.3, (0.85, 0.86, 0.87, 0.13 * (1 - age / 0.7))))
    # --- sensor signal dots travelling to the controller (scene 3)
    if 11.0 < t < 15.2:
        path = [np.array(p, float) for p in
                [(1.28, 0.52, 0.70), (1.42, 0.78, 0.74), (1.60, 0.90, 0.58),
                 (1.68, 0.92, 0.48)]]
        fade = sstep(11.0, 11.5, t) * (1 - sstep(14.8, 15.2, t))
        for i in range(8):
            u = (t * 0.62 + i / 8.0) % 1.0
            # piecewise linear along path
            seg = min(2, int(u * 3)); f = u * 3 - seg
            p = path[seg] * (1 - f) + path[seg + 1] * f
            world = hero_pos + p
            glow = 2.6 * fade
            parts.append((world, 0.030, (yellow[0] * glow, yellow[1] * glow,
                                         yellow[2] * glow, 0.95 * fade)))
    # --- hydraulic flow dots inside HCU galleries (scene 4)
    if 17.3 < t < 19.6:
        fade = sstep(17.3, 17.7, t) * (1 - sstep(19.2, 19.6, t))
        active = int((t - 17.3) / 0.55) % 4
        vx = -0.123 + active * 0.082
        for i in range(10):
            u = (t * 1.4 + i / 10.0) % 1.0
            if u < 0.55:   # along high-pressure gallery
                local = np.array([lerp(-0.17, vx, u / 0.55), 0.045, 0.045])
                col = srgb_to_linear((0.95, 0.50, 0.15))
            else:          # down the active channel to return gallery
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
    if not (11.0 < t < 15.2):
        return []
    fade = sstep(11.0, 11.5, t) * (1 - sstep(14.8, 15.2, t))
    mat = MATS["yellow_paint"].copy(alpha=0.4 * fade, emissive_strength=1.6)
    return [Item(_BAY_MESHES["signal"], mat, T(*hero_pos),
                 cast_shadow=False, additive=True, depth_write=False)]


def frame_state(frame):
    """Returns (items, particles, cam, target, fov, env, shadow_center)."""
    t = frame / FPS
    hx, hv, hwheel = HERO.at(t)
    hero_pos = np.array([hx, 0.0, hero_lane_z(t)])
    ghost = _ghost_alpha(t)

    explode = 0.58 * sstep(5.6, 7.0, t) * (1 - sstep(14.6, 15.4, t))
    explode_x = (0.58 * sstep(5.8, 7.2, t) + 0.45 * sstep(10.2, 11.2, t)) * (1 - sstep(14.6, 15.4, t))
    caliper_shift = 0.22 * sstep(7.4, 8.4, t) * (1 - sstep(10.0, 10.9, t))
    pad_clamp = sstep(8.2, 9.2, t)
    # technical replay rotation of rotor/tone-ring in scenes 2-3
    rotor_extra = 0.0
    if 5.0 < t < 15.0:
        # spins, then slows as impending lockup is detected (scene 3)
        rotor_extra = -2.4 * (t - 5.0) + 1.9 * sstep(11.5, 14.5, t) * (t - 11.5)
    highlights = {}
    if 3.05 < t < 5.0:
        highlights["tire"] = 0.42 * sstep(3.05, 3.35, t)
    if 6.6 < t < 10.2:
        highlights["caliper"] = 0.85 * sstep(6.6, 7.2, t) * (1 - sstep(9.8, 10.2, t))
    if 10.3 < t < 15.2:
        highlights["sensor"] = 0.82 * sstep(10.3, 10.9, t) * (1 - sstep(14.8, 15.2, t))
    abs_pulse = 0.0
    if 21.6 < t < 25.0:
        abs_pulse = 0.5 + 0.5 * _abs_cycle(t, 21.6)
        highlights["tire"] = 0.24
    if t >= 26.3:
        abs_pulse = 0.5 + 0.5 * _abs_cycle(t, 26.3)
        highlights["tire"] = 0.22

    items = []
    items += environment_items(t, hx)
    items += skid_items(t)
    hero_items, car_m = car_items(
        t, hero_pos, hero_yaw(t), hero_pitch(t), hwheel, steer_angle(t),
        explode=explode, explode_x=explode_x, caliper_shift=caliper_shift, pad_clamp=pad_clamp,
        rotor_extra_angle=rotor_extra, highlights=highlights, ghost=ghost,
        abs_pulse=abs_pulse)
    items += hero_items
    if 14.7 < t < 20.7:
        bay_items, _ = engine_bay_items(car_m, t)
        items += bay_items
    items += signal_path_item(t, hero_pos)

    if t >= 24.6:
        nx, nv, nwheel = NON_ABS.at(t)
        n_pos = np.array([nx, 0.0, LANE_FAR])
        n_yaw = 0.025 * math.sin((t - 26.85) * 4.5) * (1 - sstep(28.2, 29.2, t)) \
            if t > 26.85 else 0.0
        n_pitch = -0.028 * sstep(26.0, 26.5, t) * (1 - sstep(28.4, 29.2, t))
        n_high = {"tire": 0.50 * sstep(26.8, 27.1, t) * (1 - sstep(29.0, 29.8, t))}
        n_items, _ = car_items(t, n_pos, n_yaw, n_pitch, nwheel, 0.0,
                               highlights=n_high, paint_key="paint_dark")
        items += n_items

    cam, target, fov = camera_at(t, hero_pos)
    env = Environment()
    if 5.0 < t < 20.0:
        env.shadow_radius = 5.5
        env.fog_density = 0.006
        env.fill_color = tuple(c * 1.9 for c in env.fill_color)
        env.sky_ambient = tuple(c * 1.25 for c in env.sky_ambient)
        env.exposure = 1.18
    elif t >= 25.0:
        env.shadow_radius = 17.0
    shadow_center = hero_pos + np.array([0.6, 0, -0.9 if t >= 25 else 0.0])
    particles = particles_at(t, hero_pos)
    return items, particles, cam, target, fov, env, shadow_center
