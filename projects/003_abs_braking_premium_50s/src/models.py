"""Six reusable 3D asset groups, built procedurally in code.

Part = (mesh, material_key, local_matrix, tag).  Animation code composes
group matrices with these local matrices.  Car forward +X, up +Y, left +Z.
"""
import math
import numpy as np

from geometry import (Mesh, mesh_from, rounded_box, box, cylinder, sphere, torus, lathe,
                      tube, extrude, loft, plane, cone, merge, transform_mesh,
                      mat_translate, mat_scale, mat_rot_x, mat_rot_y, mat_rot_z)

T = mat_translate
S = mat_scale
RX, RY, RZ = mat_rot_x, mat_rot_y, mat_rot_z
I = np.eye(4)

WHEEL_R = 0.350
FRONT_AXLE_X = 1.38
REAR_AXLE_X = -1.37
TRACK_Z = 0.80          # wheel centre |z|
WHEEL_Y = WHEEL_R


def _section(w, yb, belt, top):
    """Half-profile mirrored: list of (y,z) around the section."""
    half = [
        (yb, 0.0),
        (yb, 0.55 * w),
        (yb + 0.05, 0.86 * w),
        (max(0.44, min(belt - 0.18, yb + 0.10)), 0.985 * w),
        (belt - 0.10, 1.0 * w),
        (belt, 0.965 * w),
        (top - 0.035, 0.80 * w),
        (top, 0.44 * w),
        (top + 0.012, 0.0),
    ]
    pts = list(half)
    for y, z in reversed(half[1:-1]):
        pts.append((y, -z))
    return pts


def car_body_mesh():
    # (x, half_width, bottom_y, belt_y, top_y)  front -> rear
    stations = [
        (2.34, 0.58, 0.34, 0.60, 0.74),
        (2.28, 0.80, 0.22, 0.66, 0.82),
        (2.12, 0.895, 0.175, 0.74, 0.90),
        (1.92, 0.915, 0.16, 0.82, 0.95),
        (1.82, 0.92, 0.30, 0.85, 0.965),   # arch leading edge
        (1.68, 0.92, 0.58, 0.87, 0.975),
        (1.38, 0.92, 0.70, 0.88, 0.985),   # front wheel centre (arch top)
        (1.08, 0.92, 0.58, 0.90, 0.99),
        (0.94, 0.915, 0.30, 0.92, 0.995),  # arch trailing edge
        (0.80, 0.91, 0.16, 0.94, 1.00),
        (0.30, 0.905, 0.16, 0.96, 1.005),
        (-0.40, 0.905, 0.16, 0.97, 1.01),
        (-0.85, 0.91, 0.16, 0.98, 1.015),
        (-0.98, 0.915, 0.30, 0.98, 1.02),  # rear arch leading
        (-1.12, 0.92, 0.58, 0.98, 1.02),
        (-1.37, 0.92, 0.70, 0.98, 1.025),  # rear wheel centre
        (-1.62, 0.92, 0.58, 0.98, 1.02),
        (-1.76, 0.915, 0.30, 0.97, 1.015),
        (-1.90, 0.91, 0.17, 0.96, 1.01),
        (-2.14, 0.895, 0.19, 0.92, 0.99),
        (-2.30, 0.84, 0.26, 0.86, 0.95),
        (-2.36, 0.66, 0.38, 0.78, 0.90),
    ]
    sections = [(x, _section(w, yb, belt, top)) for x, w, yb, belt, top in stations]
    return loft(sections, name="car_body")


def cabin_mesh():
    # (x, half_width, base_y, top_y)
    stations = [
        (1.12, 0.70, 0.94, 1.00),
        (0.92, 0.78, 0.93, 1.16),
        (0.62, 0.815, 0.93, 1.34),
        (0.28, 0.83, 0.93, 1.425),
        (-0.30, 0.835, 0.93, 1.45),
        (-0.85, 0.83, 0.93, 1.435),
        (-1.28, 0.81, 0.93, 1.34),
        (-1.58, 0.76, 0.94, 1.16),
        (-1.78, 0.68, 0.96, 1.03),
    ]
    sections = []
    for x, w, yb, top in stations:
        belt = yb + (top - yb) * 0.45
        sections.append((x, _section(w, yb, belt, top)))
    return loft(sections, name="cabin")


def roof_mesh():
    stations = [
        (0.66, 0.60, 1.335), (0.30, 0.66, 1.435), (-0.30, 0.675, 1.46),
        (-0.85, 0.66, 1.445), (-1.24, 0.58, 1.355),
    ]
    sections = []
    for x, w, top in stations:
        pts = [(top - 0.055, 0.0), (top - 0.05, 0.7 * w), (top - 0.02, 0.97 * w),
               (top + 0.012, 0.8 * w), (top + 0.02, 0.4 * w), (top + 0.022, 0.0)]
        full = list(pts) + [(y, -z) for y, z in reversed(pts[1:-1])]
        sections.append((x, full))
    return loft(sections, name="roof")


def arch_liner():
    """Dark half-cylinder shell inside a wheel arch (local: hub origin).
    Open strip (no caps) so the hub/brake/sensor stay visible."""
    pos, uv, idx = [], [], []
    seg = 24
    for i in range(seg + 1):
        a = math.pi * i / seg
        for z in (-0.16, 0.16):
            pos.append((0.425 * math.cos(a), 0.425 * math.sin(a), z))
            uv.append((i / seg, z))
    for i in range(seg):
        a = i * 2
        idx += [a, a + 2, a + 1, a + 1, a + 2, a + 3]
    return mesh_from(np.array(pos), idx, np.array(uv), "arch_liner", smooth=True)


def fender_flare():
    pts = []
    for i in range(21):
        a = math.radians(-12 + 204 * i / 20)
        pts.append((0.43 * math.cos(a), 0.43 * math.sin(a), 0))
    return tube(pts, 0.028, seg=10, name="fender_flare")


def build_car():
    """Returns dict: body parts, glass parts, interior parts (car-local)."""
    body, glass, interior, trim = [], [], [], []
    body.append((car_body_mesh(), "paint", I, "body"))
    body.append((roof_mesh(), "paint", I, "body"))
    glass.append((cabin_mesh(), "glass", I, "glass"))

    # underbody + arch liners + flares
    trim.append((rounded_box(3.9, 0.10, 1.55, 0.04), "black_trim", T(0, 0.17, 0), "under"))
    liner = arch_liner(); flare = fender_flare()
    for ax in (FRONT_AXLE_X, REAR_AXLE_X):
        for sgn in (1, -1):
            trim.append((liner, "black_trim", T(ax, WHEEL_Y, sgn * 0.78), "arch"))
            body.append((flare, "paint_dark", T(ax, WHEEL_Y, sgn * 0.905), "flare"))

    # front face: grille, intake, headlights, plate
    grille = extrude([(-0.42, -0.10), (0.42, -0.10), (0.34, 0.10), (-0.34, 0.10)], 0.05)
    trim.append((grille, "grille", T(2.315, 0.665, 0) @ RY(math.pi / 2), "grille"))
    for i in range(3):
        trim.append((rounded_box(0.02, 0.018, 0.72 - i * 0.06, 0.008), "chrome",
                     T(2.345, 0.62 + i * 0.05, 0), "grille_bar"))
    trim.append((rounded_box(0.06, 0.16, 1.30, 0.03), "black_trim", T(2.27, 0.36, 0), "intake"))
    trim.append((rounded_box(0.02, 0.13, 0.52, 0.01), "plate", T(2.335, 0.475, 0), "plate_f"))
    for sgn in (1, -1):
        hl = rounded_box(0.34, 0.11, 0.46, 0.04)
        body.append((hl, "headlight",
                     T(2.16, 0.795, sgn * 0.60) @ RY(sgn * -0.38) @ RZ(-0.06), "headlight"))
        trim.append((rounded_box(0.26, 0.022, 0.36, 0.01), "chrome",
                     T(2.20, 0.755, sgn * 0.60) @ RY(sgn * -0.38), "drl"))
        trim.append((cylinder(0.045, 0.045, 0.03, 20, axis="x"), "headlight",
                     T(2.30, 0.40, sgn * 0.68), "fog"))

    # rear: light bar, plate, exhausts, diffuser
    body.append((rounded_box(0.05, 0.075, 1.42, 0.03), "taillight", T(-2.345, 0.83, 0), "taillight"))
    trim.append((rounded_box(0.02, 0.14, 0.54, 0.01), "plate", T(-2.36, 0.62, 0), "plate_r"))
    trim.append((rounded_box(0.10, 0.14, 1.35, 0.03), "black_trim", T(-2.28, 0.30, 0), "diffuser"))
    for sgn in (1, -1):
        trim.append((cylinder(0.038, 0.042, 0.12, 18, axis="x"), "chrome",
                     T(-2.36, 0.30, sgn * 0.55), "exhaust"))

    # side details
    for sgn in (1, -1):
        z = sgn * 0.912
        # character line + door shut lines + handles + skirt
        line = tube([(1.95, 0.80, z), (0.9, 0.86, z), (-0.2, 0.88, z), (-1.9, 0.90, z)],
                    0.008, seg=6)
        trim.append((line, "paint_dark", I, "char_line"))
        for dx in (0.78, -0.28, -1.02):
            trim.append((rounded_box(0.012, 0.62, 0.012, 0.005), "black_trim",
                         T(dx, 0.63, z), "door_line"))
        for dx in (0.55, -0.52):
            trim.append((rounded_box(0.17, 0.028, 0.03, 0.012), "paint_dark",
                         T(dx, 0.90, z), "handle"))
        trim.append((rounded_box(1.95, 0.11, 0.05, 0.02), "black_trim",
                     T(0.0, 0.205, sgn * 0.885), "skirt"))
        # mirrors
        trim.append((rounded_box(0.05, 0.03, 0.13, 0.012), "paint",
                     T(0.86, 1.02, sgn * 0.90), "mirror_stalk"))
        body.append((rounded_box(0.17, 0.11, 0.07, 0.03), "paint",
                     T(0.84, 1.06, sgn * 1.00), "mirror"))
        glass.append((rounded_box(0.02, 0.09, 0.055, 0.01), "chrome",
                      T(0.755, 1.06, sgn * 1.00), "mirror_glass"))
        # pillars + chrome window surround
        trim.append((rounded_box(0.055, 0.52, 0.03, 0.012), "paint",
                     T(0.72, 1.19, sgn * 0.795) @ RZ(0.62), "a_pillar"))
        trim.append((rounded_box(0.05, 0.50, 0.03, 0.012), "black_trim",
                     T(-0.18, 1.20, sgn * 0.825), "b_pillar"))
        trim.append((rounded_box(0.07, 0.50, 0.03, 0.012), "paint",
                     T(-1.18, 1.18, sgn * 0.80) @ RZ(-0.55), "c_pillar"))
        surround = tube([(1.02, 0.99, sgn * 0.76), (0.55, 1.36, sgn * 0.80),
                         (-0.30, 1.435, sgn * 0.815), (-1.05, 1.38, sgn * 0.80),
                         (-1.52, 1.05, sgn * 0.74)], 0.011, seg=6)
        trim.append((surround, "chrome", I, "window_trim"))

    # shark-fin antenna + wipers
    fin = extrude([(-0.09, 0), (0.07, 0), (-0.02, 0.085)], 0.025)
    body.append((fin, "paint", T(-1.02, 1.435, 0), "antenna"))
    for sgn in (1, -1):
        trim.append((rounded_box(0.52, 0.014, 0.03, 0.006), "black_trim",
                     T(0.98, 1.045, sgn * 0.30) @ RZ(0.42) @ RY(sgn * 0.25), "wiper"))

    # interior (seen through glass)
    interior.append((rounded_box(2.5, 0.55, 1.45, 0.08), "black_trim", T(-0.25, 0.72, 0), "tub"))
    interior.append((rounded_box(0.45, 0.22, 1.42, 0.05), "black_trim", T(0.82, 0.98, 0), "dash"))
    for sgn in (1, -1):
        interior.append((rounded_box(0.52, 0.14, 0.52, 0.05), "hcu_dark",
                         T(0.05, 0.72, sgn * 0.38), "seat_base"))
        interior.append((rounded_box(0.14, 0.62, 0.52, 0.05), "hcu_dark",
                         T(-0.22, 1.02, sgn * 0.38) @ RZ(0.16), "seat_back"))
    interior.append((rounded_box(0.5, 0.45, 1.35, 0.06), "hcu_dark", T(-1.05, 0.85, 0), "bench"))
    interior.append((torus(0.185, 0.022, 32, 10), "black_trim",
                     T(0.58, 1.02, 0.38) @ RY(math.pi / 2) @ RZ(0.35), "steering"))
    return {"body": body, "glass": glass, "interior": interior, "trim": trim}


# ---------------------------------------------------------------- wheel/brake
def tire_mesh():
    profile = [(0.218, -0.100), (0.268, -0.118), (0.314, -0.113), (0.343, -0.082),
               (0.350, -0.038), (0.351, 0.0), (0.350, 0.038), (0.343, 0.082),
               (0.314, 0.113), (0.268, 0.118), (0.218, 0.100)]
    return lathe(profile, seg=64, name="tire", axis="z")


def tread_mesh():
    blocks = []
    n = 48
    for i in range(n):
        a = 2 * math.pi * i / n
        for side in (-1, 1):
            b = rounded_box(0.044, 0.010, 0.082, 0.004, seg=1)
            m = (T(0.347 * math.cos(a), 0.347 * math.sin(a), side * 0.052)
                 @ RZ(a - math.pi / 2) @ RY(side * 0.42))
            blocks.append(transform_mesh(b, m))
        b = rounded_box(0.042, 0.009, 0.048, 0.004, seg=1)
        m = T(0.348 * math.cos(a + 0.04), 0.348 * math.sin(a + 0.04), 0) @ RZ(a - math.pi / 2)
        blocks.append(transform_mesh(b, m))
    return merge(blocks, "tread")


def rim_mesh():
    parts = []
    # barrel + lip
    parts.append(transform_mesh(cylinder(0.220, 0.220, 0.17, 48, cap=False, axis="z"),
                                T(0, 0, -0.005)))
    parts.append(transform_mesh(torus(0.218, 0.016, 56, 10), T(0, 0, 0.082) @ RX(math.pi/2)))
    parts.append(transform_mesh(torus(0.218, 0.013, 56, 10), T(0, 0, -0.088) @ RX(math.pi/2)))
    # 5 split spokes
    for i in range(5):
        a = 2 * math.pi * i / 5
        for off in (-0.16, 0.16):
            spoke = rounded_box(0.170, 0.060, 0.052, 0.016, seg=2)
            m = RZ(a + off) @ T(0.138, 0, 0.062) @ RY(0.10)
            parts.append(transform_mesh(spoke, m))
    # hub + cap + lugs
    parts.append(transform_mesh(cylinder(0.062, 0.062, 0.07, 32, axis="z"), T(0, 0, 0.045)))
    parts.append(transform_mesh(cylinder(0.034, 0.034, 0.02, 24, axis="z"), T(0, 0, 0.085)))
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.31
        parts.append(transform_mesh(cylinder(0.011, 0.011, 0.025, 6, axis="z"),
                                    T(0.045 * math.cos(a), 0.045 * math.sin(a), 0.082)))
    return merge(parts, "rim")


def rotor_mesh():
    parts = []
    disc = cylinder(0.162, 0.162, 0.026, 64, axis="z")
    parts.append(disc)
    bell = cylinder(0.085, 0.095, 0.045, 40, axis="z")
    parts.append(transform_mesh(bell, T(0, 0, 0.012)))
    return merge(parts, "rotor")


def tone_ring_mesh():
    parts = [transform_mesh(cylinder(0.088, 0.088, 0.016, 48, cap=False, axis="z"),
                            T(0, 0, 0))]
    teeth = []
    for i in range(44):
        a = 2 * math.pi * i / 44
        t = box(0.016, 0.014, 0.016)
        teeth.append(transform_mesh(t, T(0.094 * math.cos(a), 0.094 * math.sin(a), 0) @ RZ(a)))
    parts.append(merge(teeth, "teeth"))
    return merge(parts, "tone_ring")


def build_wheel_assembly():
    """Wheel-local parts (hub origin, axle +Z outboard).
    Tags: spin_tire, spin_rotor, caliper, pad_in, pad_out, sensor, static."""
    parts = []
    parts.append((tire_mesh(), "tire", I, "spin_tire"))
    parts.append((tread_mesh(), "tire_tread", I, "spin_tire"))
    # sidewall rings
    parts.append((torus(0.285, 0.006, 64, 8), "tire_tread", T(0, 0, 0.114) @ RX(math.pi/2), "spin_tire"))
    parts.append((torus(0.250, 0.005, 64, 8), "tire_tread", T(0, 0, 0.112) @ RX(math.pi/2), "spin_tire"))
    parts.append((rim_mesh(), "alloy", I, "spin_tire"))
    # brake rotor + hub + tone ring (spin with wheel, stay when tyre explodes)
    parts.append((rotor_mesh(), "rotor", T(0, 0, -0.015), "spin_rotor"))
    parts.append((cylinder(0.055, 0.055, 0.09, 28, axis="z"), "hub", T(0, 0, -0.03), "spin_rotor"))
    parts.append((tone_ring_mesh(), "tone_ring", T(0, 0, -0.020), "spin_rotor"))
    # dust shield + knuckle + suspension hints (static)
    shield = lathe([(0.115, -0.004), (0.185, -0.004), (0.185, 0.004),
                    (0.115, 0.004), (0.115, -0.004)], seg=48, name="shield", axis="z")
    parts.append((shield, "dark_steel", T(0, 0, -0.055), "static"))
    parts.append((rounded_box(0.13, 0.30, 0.09, 0.03), "dark_steel", T(0, 0.05, -0.11), "static"))
    parts.append((cylinder(0.028, 0.028, 0.42, 16), "dark_steel",
                  T(0.02, 0.30, -0.13) @ RZ(0.10), "static"))          # strut
    parts.append((tube([(0, -0.05, -0.11), (0.05, -0.22, -0.30), (0.02, -0.26, -0.55)],
                       0.026, seg=8), "dark_steel", I, "static"))       # lower arm
    # caliper (rear side of rotor) + pads
    cal = rounded_box(0.115, 0.21, 0.085, 0.03, seg=3)
    parts.append((cal, "caliper", T(-0.138, 0.035, -0.015) @ RZ(0.24), "caliper"))
    parts.append((rounded_box(0.07, 0.13, 0.03, 0.012), "caliper",
                  T(-0.155, 0.035, 0.028) @ RZ(0.24), "caliper"))
    for i, dy in enumerate((-0.055, 0.0, 0.055)):
        parts.append((cylinder(0.016, 0.016, 0.02, 14, axis="z"), "dark_steel",
                      T(-0.150 + dy * 0.24, 0.035 + dy, 0.045), "caliper"))
    pad = rounded_box(0.085, 0.155, 0.016, 0.008)
    parts.append((pad, "pad", T(-0.138, 0.035, 0.012) @ RZ(0.24), "pad_out"))
    parts.append((pad, "pad", T(-0.138, 0.035, -0.042) @ RZ(0.24), "pad_in"))
    # ABS wheel-speed sensor: body aimed at tone ring from upper-rear
    sensor_parts = build_sensor()
    for mesh, mat, m, tag in sensor_parts:
        parts.append((mesh, mat, T(-0.075, 0.095, -0.020) @ RZ(0.72) @ S(1.35) @ m, tag))
    # brake hose from caliper upward
    parts.append((tube([(-0.15, 0.12, -0.03), (-0.20, 0.30, -0.10),
                        (-0.10, 0.48, -0.22), (0.15, 0.55, -0.35)], 0.011, seg=8),
                  "hose", I, "static"))
    return parts


def build_sensor():
    """Sensor-local: tip at origin pointing -Y toward tone ring."""
    parts = []
    parts.append((cylinder(0.013, 0.016, 0.055, 20), "sensor", T(0, 0.038, 0), "sensor"))
    parts.append((cylinder(0.010, 0.013, 0.018, 20), "sensor_tip", T(0, 0.004, 0), "sensor"))
    parts.append((rounded_box(0.045, 0.02, 0.04, 0.008), "sensor", T(0, 0.075, 0), "sensor"))
    parts.append((cylinder(0.007, 0.007, 0.03, 12), "steel", T(0.016, 0.075, 0), "sensor"))
    parts.append((tube([(0, 0.085, 0), (0.03, 0.16, -0.02), (0.10, 0.24, -0.06),
                        (0.22, 0.30, -0.10)], 0.006, seg=8), "hose", I, "sensor_cable"))
    return parts


# ---------------------------------------------------------------- HCU
def build_hcu():
    """ABS hydraulic control unit. Local origin at block centre.
    Tags: shell (clipped in cross-section), internal, valve_N, ecu, pipe."""
    parts = []
    parts.append((rounded_box(0.36, 0.17, 0.24, 0.025, seg=3), "hcu_block", I, "shell"))
    # machined top plate + bolts
    parts.append((rounded_box(0.33, 0.025, 0.21, 0.01), "steel", T(0, 0.095, 0), "shell"))
    for dx in (-0.15, 0.15):
        for dz in (-0.085, 0.085):
            parts.append((cylinder(0.011, 0.011, 0.02, 6), "dark_steel",
                          T(dx, 0.112, dz), "shell"))
    # solenoid valves on top (4 channels)
    for i in range(4):
        x = -0.123 + i * 0.082
        parts.append((cylinder(0.026, 0.029, 0.075, 24), "solenoid", T(x, 0.145, 0.045), "shell"))
        parts.append((cylinder(0.018, 0.018, 0.03, 18), "dark_steel", T(x, 0.195, 0.045), "shell"))
        parts.append((rounded_box(0.03, 0.022, 0.024, 0.006), "hcu_dark",
                      T(x, 0.185, 0.085), "shell"))
        parts.append((cylinder(0.023, 0.025, 0.06, 24), "solenoid", T(x, 0.138, -0.055), "shell"))
    # pump motor (side cylinder) + ECU housing with cooling fins
    parts.append((cylinder(0.055, 0.055, 0.16, 28, axis="x"), "dark_steel",
                  T(-0.25, -0.01, 0), "shell"))
    parts.append((cylinder(0.038, 0.045, 0.05, 24, axis="x"), "hcu_dark",
                  T(-0.35, -0.01, 0), "shell"))
    parts.append((rounded_box(0.30, 0.15, 0.055, 0.015), "hcu_dark", T(0, 0.01, 0.155), "ecu"))
    for i in range(7):
        parts.append((rounded_box(0.012, 0.13, 0.02, 0.004), "hcu_dark",
                      T(-0.12 + i * 0.04, 0.01, 0.19), "ecu"))
    parts.append((rounded_box(0.16, 0.045, 0.03, 0.008), "sensor", T(0.02, 0.105, 0.155), "ecu"))
    # internal fluid galleries (revealed by clip plane)
    parts.append((tube([(-0.17, 0.045, 0.045), (0.17, 0.045, 0.045)], 0.016, seg=12),
                  "fluid_high", I, "internal"))
    parts.append((tube([(-0.17, -0.05, -0.055), (0.17, -0.05, -0.055)], 0.014, seg=12),
                  "fluid_low", I, "internal"))
    for i in range(4):
        x = -0.123 + i * 0.082
        parts.append((tube([(x, 0.045, 0.045), (x, -0.01, 0.0), (x, -0.05, -0.055)],
                           0.010, seg=10), "fluid_high", I, f"channel_{i}"))
        # valve piston that slides in its bore
        parts.append((cylinder(0.014, 0.014, 0.045, 16), "copper",
                      T(x, 0.055, 0.045), f"valve_{i}"))
        parts.append((torus(0.017, 0.004, 20, 8), "dark_steel",
                      T(x, 0.028, 0.045) @ RX(math.pi / 2), "internal"))
    # accumulator sphere + pump internals hint
    parts.append((sphere(0.042, 24, 16), "steel", T(0.13, -0.035, 0.06), "internal"))
    parts.append((cylinder(0.03, 0.03, 0.10, 20, axis="x"), "copper",
                  T(-0.20, -0.01, 0), "internal"))
    # external brake pipes: 4 wheel lines + 2 master-cylinder lines
    for i in range(4):
        x = -0.123 + i * 0.082
        parts.append((cylinder(0.011, 0.013, 0.03, 14), "pipe", T(x, -0.095, 0.045), "pipe"))
        parts.append((tube([(x, -0.11, 0.045), (x, -0.17, 0.06),
                            (x + (i - 1.5) * 0.07, -0.25, 0.10)], 0.006, seg=8),
                      "pipe", I, "pipe"))
    for i, dx in enumerate((-0.06, 0.06)):
        parts.append((tube([(dx, 0.10, -0.09), (dx, 0.18, -0.15),
                            (dx + 0.08, 0.26, -0.19)], 0.007, seg=8), "pipe", I, "pipe"))
    return parts


def build_master_cylinder():
    parts = []
    parts.append((cylinder(0.032, 0.032, 0.20, 24, axis="x"), "hcu_block", I, "shell"))
    parts.append((cylinder(0.085, 0.085, 0.05, 28, axis="x"), "dark_steel", T(-0.13, 0, 0), "shell"))
    # translucent reservoir with amber fluid
    parts.append((rounded_box(0.16, 0.09, 0.075, 0.02), "glass", T(0.0, 0.085, 0), "reservoir"))
    parts.append((rounded_box(0.145, 0.045, 0.062, 0.015), "fluid_high", T(0.0, 0.068, 0), "fluid"))
    parts.append((cylinder(0.028, 0.028, 0.025, 20), "hcu_dark", T(0.04, 0.14, 0), "shell"))
    return parts


# ---------------------------------------------------------------- environment
def _jittered_blob(r, rng, squash=0.78, amp=0.24):
    """Organic canopy blob: sphere with low-frequency vertex displacement."""
    m = sphere(r, 20, 14)
    pos = m.pos.astype(np.float64)
    d = pos / np.maximum(np.linalg.norm(pos, axis=1, keepdims=True), 1e-6)
    ph = rng.random(3) * 6.28
    n = (np.sin(d[:, 0] * 3.1 + ph[0]) + np.sin(d[:, 1] * 2.7 + ph[1])
         + np.sin(d[:, 2] * 3.4 + ph[2])) / 3.0
    pos = pos * (1.0 + amp * n[:, None])
    pos[:, 1] *= squash
    from geometry import mesh_from
    return mesh_from(pos, m.idx, m.uv, "canopy_blob", smooth=True)


def tree_mesh(seed=0):
    """Branched tree with irregular multi-lobe canopy (no lollipop spheres)."""
    rng = np.random.default_rng(seed * 7 + 3)
    trunk_h = 1.25 + rng.random() * 0.55
    lean = (rng.random() - 0.5) * 0.22
    parts = [transform_mesh(
        tube([(0, -0.1, 0), (lean * 0.4, trunk_h * 0.55, 0.03),
              (lean, trunk_h, 0)], 0.105, seg=10, radius_end=0.045),
        I)]
    blobs = []
    n_branch = 4 + seed % 3
    for i in range(n_branch):
        ang = i / n_branch * 6.283 + rng.random() * 0.9
        reach = 0.45 + rng.random() * 0.55
        bx, bz = lean + math.cos(ang) * reach, math.sin(ang) * reach
        by = trunk_h + 0.35 + rng.random() * 0.75
        parts.append(transform_mesh(
            tube([(lean * 0.8, trunk_h * 0.82, 0),
                  (lean + math.cos(ang) * reach * 0.55, trunk_h + 0.18, math.sin(ang) * reach * 0.55),
                  (bx, by - 0.12, bz)], 0.038, seg=8, radius_end=0.016), I))
        blobs.append(transform_mesh(
            _jittered_blob(0.52 + rng.random() * 0.30, rng),
            T(bx, by + 0.18, bz) @ RY(rng.random() * 6.28)))
    blobs.append(transform_mesh(
        _jittered_blob(0.72 + rng.random() * 0.22, rng),
        T(lean, trunk_h + 1.05, 0) @ RY(rng.random() * 6.28)))
    blobs.append(transform_mesh(
        _jittered_blob(0.46 + rng.random() * 0.2, rng),
        T(lean + (rng.random() - 0.5) * 0.7, trunk_h + 1.55, (rng.random() - 0.5) * 0.7)))
    return merge(parts, "trunk"), merge(blobs, "canopy")


def bush_mesh(seed=0):
    rng = np.random.default_rng(seed * 13 + 5)
    blobs = []
    for i in range(3):
        blobs.append(transform_mesh(
            _jittered_blob(0.34 + rng.random() * 0.16, rng, squash=0.66, amp=0.2),
            T((i - 1) * 0.34 + (rng.random() - 0.5) * 0.12,
              0.10 + rng.random() * 0.12, (rng.random() - 0.5) * 0.3)
            @ RY(rng.random() * 6.28)))
    return merge(blobs, "bush")


def rock_mesh(seed=0):
    rng = np.random.default_rng(seed * 29 + 1)
    m = _jittered_blob(0.5, rng, squash=0.62, amp=0.30)
    from geometry import mesh_from
    return mesh_from(m.pos, m.idx, m.uv, "rock", smooth=False)


def cone_mesh():
    parts = []
    profile = [(0.16, 0.0), (0.155, 0.03), (0.10, 0.10), (0.055, 0.42),
               (0.038, 0.62), (0.030, 0.70), (0.0, 0.72)]
    parts.append((lathe(profile, seg=28, name="cone", axis="y"), "cone", I, "cone"))
    band = [(0.082, 0.26), (0.068, 0.40), (0.064, 0.44), (0.078, 0.30)]
    parts.append((lathe(band, seg=28, name="cone_band", axis="y"), "cone_white", I, "cone"))
    parts.append((rounded_box(0.38, 0.035, 0.38, 0.015), "cone", T(0, 0.018, 0), "cone"))
    return parts


def lamp_mesh():
    parts = []
    parts.append((cylinder(0.05, 0.04, 5.2, 12), "lamp_pole", T(0, 2.6, 0), "lamp"))
    parts.append((tube([(0, 5.15, 0), (0, 5.45, 0.55), (0, 5.5, 1.25)], 0.035, seg=8),
                  "lamp_pole", I, "lamp"))
    parts.append((rounded_box(0.22, 0.09, 0.62, 0.03), "lamp_pole", T(0, 5.48, 1.45), "lamp"))
    parts.append((rounded_box(0.16, 0.03, 0.5, 0.01), "headlight", T(0, 5.43, 1.45), "lamp"))
    return parts


def build_environment():
    """Static environment meshes; animation wraps/positions them."""
    env = {}
    env["road"] = plane(140, 7.6, "road")
    env["shoulder"] = plane(140, 1.1, "shoulder")
    env["grass"] = plane(140, 46, "grass")
    env["hill"] = sphere(1.0, 28, 18, "hill")
    env["bushes"] = [bush_mesh(s) for s in range(3)]
    env["rocks"] = [rock_mesh(s) for s in range(3)]
    env["trees"] = [tree_mesh(s) for s in range(6)]
    env["lamp"] = lamp_mesh()
    env["cone"] = cone_mesh()
    env["guard_post"] = rounded_box(0.09, 0.75, 0.06, 0.02)
    env["guard_rail"] = rounded_box(140, 0.30, 0.05, 0.02)
    env["sign_post"] = cylinder(0.035, 0.035, 2.6, 10)
    env["sign_board"] = rounded_box(1.7, 0.95, 0.05, 0.03)
    return env
