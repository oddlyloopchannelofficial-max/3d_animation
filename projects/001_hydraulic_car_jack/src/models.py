"""Reusable 3D models: car, hydraulic floor jack, cross-section mechanism.

The same builder functions feed every scene, so geometry, proportions and
materials stay identical throughout (object lock).  Each builder returns
Part lists (mesh + material + local matrix); animation.py composes the
world transform per frame.
"""
import os
import sys
from collections import namedtuple

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__),
                                                "..", "..", "..")))
from shared.engine3d import geometry as G          # noqa: E402
import materials as MAT                            # noqa: E402

Part = namedtuple("Part", ["mesh", "material", "mat4", "layer", "cast"],
                  defaults=[None, 2, True])


def part(mesh, material, mat4=None, layer=2, cast=True):
    return Part(mesh, material, np.eye(4) if mat4 is None else mat4, layer, cast)


# --------------------------------------------------------------------- car
def _body_ring(x, y_bot, y_top, hw, top_hw):
    """Closed cross-section ring (14 pts) for the car body loft."""
    y_mid = min(y_bot + 0.30, (y_bot + y_top) / 2)
    half = [(0.0, y_bot), (0.55 * hw, y_bot), (0.88 * hw, y_bot + 0.05),
            (hw, y_bot + 0.20), (hw, y_mid), (0.985 * hw, y_top - 0.09),
            (top_hw, y_top - 0.012), (0.0, y_top)]
    ring = [(x, y, z) for z, y in half]
    ring += [(x, y, -z) for z, y in reversed(half[1:-1])]
    return ring


def _glass_ring(x, y_bot, y_top, hw, top_hw):
    half = [(0.0, y_bot), (0.70 * hw, y_bot), (hw, y_bot + 0.10),
            (0.96 * hw, (y_bot + y_top) / 2), (top_hw, y_top - 0.03),
            (0.0, y_top)]
    ring = [(x, y, z) for z, y in half]
    ring += [(x, y, -z) for z, y in reversed(half[1:-1])]
    return ring


def wheel():
    """One wheel, axle along Z, outer face toward +Z, centre at origin."""
    parts = []
    tyre_prof = [(0.205, -0.115), (0.295, -0.115), (0.332, -0.088),
                 (0.340, -0.035), (0.340, 0.035), (0.332, 0.088),
                 (0.295, 0.115), (0.205, 0.115)]
    parts.append(part(G.lathe(tyre_prof, seg=36, axis="z"), MAT.TYRE))
    # tread grooves: two thin dark tori slightly proud of the tread
    for zo in (-0.045, 0.045):
        parts.append(part(G.torus(0.339, 0.006, seg=36, tube=6, axis="z"),
                          MAT.ARCH_DARK, G.T(0, 0, zo)))
    parts.append(part(G.cylinder(0.205, 0.15, seg=28, axis="z"), MAT.BRAKE,
                      G.T(0, 0, -0.02)))
    parts.append(part(G.torus(0.198, 0.020, seg=32, tube=10, axis="z"),
                      MAT.RIM, G.T(0, 0, 0.095)))
    for i in range(5):
        a = 2 * np.pi * i / 5
        spoke = G.box(0.095, 0.20, 0.05, chamfer=0.014)
        m = G.compose(G.T(0, 0, 0.092), G.Rz(a), G.T(0, 0.108, 0))
        parts.append(part(spoke, MAT.RIM, m))
    parts.append(part(G.cylinder(0.062, 0.06, seg=20, axis="z"), MAT.RIM,
                      G.T(0, 0, 0.092)))
    parts.append(part(G.cylinder(0.026, 0.065, seg=14, axis="z"), MAT.TRIM_DARK,
                      G.T(0, 0, 0.088)))
    return parts


WHEEL_POS = {"FL": (1.45, 0.34, 0.80), "FR": (1.45, 0.34, -0.80),
             "RL": (-1.45, 0.34, 0.80), "RR": (-1.45, 0.34, -0.80)}


def car_body():
    """Car body + details (wheels separate so suspension can move)."""
    parts = []
    stations = [
        (-2.30, 0.36, 1.00, 0.82, 0.66), (-2.22, 0.30, 1.04, 0.885, 0.72),
        (-1.90, 0.27, 1.03, 0.905, 0.76), (-1.45, 0.26, 1.00, 0.91, 0.78),
        (-0.90, 0.25, 0.98, 0.90, 0.79), (0.00, 0.25, 0.97, 0.90, 0.79),
        (0.85, 0.25, 0.96, 0.90, 0.78), (1.45, 0.26, 0.94, 0.91, 0.76),
        (1.95, 0.27, 0.90, 0.90, 0.72), (2.22, 0.30, 0.84, 0.87, 0.66),
        (2.32, 0.38, 0.74, 0.79, 0.58),
    ]
    body = G.loft([_body_ring(x, yb, yt, hw, thw)
                   for x, yb, yt, hw, thw in stations])
    parts.append(part(body, MAT.CAR_PAINT))

    glass_st = [(-1.62, 0.94, 1.03, 0.76, 0.60), (-1.28, 0.94, 1.33, 0.77, 0.60),
                (-0.88, 0.94, 1.435, 0.755, 0.615), (0.22, 0.94, 1.445, 0.745, 0.615),
                (0.60, 0.94, 1.36, 0.765, 0.60), (0.98, 0.94, 1.01, 0.79, 0.62)]
    parts.append(part(G.loft([_glass_ring(*s) for s in glass_st]), MAT.GLASS))

    # roof panel (tapered loft)
    def roof_ring(x, w, y):
        pts = [(-w, y - 0.035), (-w - 0.015, y), (-0.55 * w, y + 0.028),
               (0, y + 0.038), (0.55 * w, y + 0.028), (w + 0.015, y),
               (w, y - 0.035), (0, y - 0.045)]
        return [(x, yy, zz) for zz, yy in pts]
    roof = G.loft([roof_ring(-0.98, 0.50, 1.420), roof_ring(-0.86, 0.615, 1.447),
                   roof_ring(0.20, 0.615, 1.452), roof_ring(0.52, 0.52, 1.418)])
    parts.append(part(roof, MAT.CAR_PAINT))

    for s in (1, -1):
        # A / C pillars over the glass edges, B-pillar, beltline chrome
        parts.append(part(G.tube_between((0.92, 0.98, s * 0.74),
                                         (0.50, 1.38, s * 0.615), 0.032, seg=10),
                          MAT.CAR_PAINT))
        parts.append(part(G.tube_between((-1.50, 1.00, s * 0.72),
                                         (-1.06, 1.38, s * 0.60), 0.052, seg=10),
                          MAT.CAR_PAINT))
        parts.append(part(G.box(0.055, 0.47, 0.025, chamfer=0.008), MAT.TRIM_DARK,
                          G.T(-0.18, 1.185, s * 0.762)))
        parts.append(part(G.box(2.20, 0.028, 0.02, chamfer=0.006), MAT.CHROME,
                          G.T(-0.25, 0.962, s * 0.815)))
        # mirrors
        parts.append(part(G.tube_between((0.80, 0.99, s * 0.82),
                                         (0.82, 1.03, s * 0.95), 0.018, seg=8),
                          MAT.CAR_PAINT_DARK))
        parts.append(part(G.box(0.17, 0.105, 0.075, chamfer=0.025), MAT.CAR_PAINT,
                          G.T(0.80, 1.05, s * 0.985)))
        parts.append(part(G.box(0.02, 0.085, 0.06, chamfer=0.008), MAT.GLASS,
                          G.T(0.705, 1.05, s * 0.985)))
        # wheel arches: dark disc + body-colour lip
        for wx in (1.45, -1.45):
            parts.append(part(G.cylinder(0.425, 0.04, seg=36, axis="z"),
                              MAT.ARCH_DARK, G.T(wx, 0.36, s * 0.878)))
            parts.append(part(G.torus(0.425, 0.026, seg=30, tube=10, axis="z",
                                      arc=(-0.25, np.pi + 0.25)),
                              MAT.CAR_PAINT_DARK, G.T(wx, 0.36, s * 0.905)))
        # side skirt, door shut lines, handles, character crease
        parts.append(part(G.box(1.95, 0.15, 0.045, chamfer=0.015), MAT.TRIM_DARK,
                          G.T(0.0, 0.305, s * 0.895)))
        for dx in (0.80, -0.16, -1.10):
            parts.append(part(G.box(0.016, 0.56, 0.014), MAT.CAR_PAINT_DARK,
                              G.T(dx, 0.66, s * 0.912)))
        for hx in (0.52, -0.44):
            parts.append(part(G.box(0.17, 0.032, 0.025, chamfer=0.01), MAT.CHROME,
                              G.T(hx, 0.885, s * 0.912)))
        parts.append(part(G.box(2.9, 0.022, 0.016, chamfer=0.005),
                          MAT.CAR_PAINT_DARK,
                          G.compose(G.T(-0.05, 0.72, s * 0.914), G.Rz(0.012))))
        # lights
        parts.append(part(G.box(0.10, 0.105, 0.40, chamfer=0.028), MAT.HEADLIGHT,
                          G.compose(G.T(2.25, 0.70, s * 0.56), G.Ry(-s * 0.14))))
        parts.append(part(G.box(0.04, 0.028, 0.36, chamfer=0.008), MAT.CHROME,
                          G.compose(G.T(2.285, 0.755, s * 0.56), G.Ry(-s * 0.14))))
        parts.append(part(G.box(0.07, 0.11, 0.46, chamfer=0.025), MAT.TAILLIGHT,
                          G.compose(G.T(-2.285, 0.885, s * 0.54), G.Ry(s * 0.15))))
    # grille, intakes, bumpers, plate recess, exhaust, antenna
    parts.append(part(G.box(0.07, 0.17, 0.88, chamfer=0.025), MAT.TRIM_DARK,
                      G.T(2.295, 0.545, 0)))
    for i in range(3):
        parts.append(part(G.box(0.02, 0.022, 0.80), MAT.CHROME,
                          G.T(2.335, 0.50 + i * 0.05, 0)))
    parts.append(part(G.box(0.09, 0.17, 1.34, chamfer=0.03), MAT.TRIM_DARK,
                      G.T(2.25, 0.375, 0)))
    parts.append(part(G.box(0.08, 0.20, 1.45, chamfer=0.03), MAT.TRIM_DARK,
                      G.T(-2.26, 0.42, 0)))
    parts.append(part(G.box(0.03, 0.16, 0.52, chamfer=0.01), MAT.RIM,
                      G.T(-2.315, 0.68, 0)))
    parts.append(part(G.cylinder(0.035, 0.14, seg=14, axis="x"), MAT.CHROME,
                      G.T(-2.30, 0.24, 0.55)))
    fin = G.extrude([(-0.09, 0), (0.07, 0), (0.02, 0.075), (-0.05, 0.06)],
                    0.025, bevel=0.006, inset=0.8)
    parts.append(part(fin, MAT.CAR_PAINT_DARK, G.T(-0.82, 1.475, 0)))
    return parts


# -------------------------------------------------------------------- jack
ARM_PIVOT = np.array([-0.18, 0.13, 0.0])
ARM_LEN = 0.54
HANDLE_PIVOT = np.array([-0.345, 0.155, 0.0])


def saddle_point(arm_angle):
    """World-of-jack saddle pad top centre for a given arm angle (rad)."""
    end = ARM_PIVOT + np.array([ARM_LEN * np.cos(arm_angle),
                                ARM_LEN * np.sin(arm_angle), 0.0])
    return end + np.array([0.0, 0.085, 0.0])


def jack_parts(arm_angle, handle_angle, pump_lift=0.0, wheel_spin=0.0):
    """Hydraulic floor jack as named part groups (for exploded view).

    Local space: +X toward saddle/front, handle extends toward -X.
    arm_angle / handle_angle in radians above horizontal.
    """
    groups = {}

    # side plates (extruded profile) + cross members
    plate_prof = [(-0.37, 0.045), (-0.37, 0.145), (-0.22, 0.175),
                  (0.08, 0.155), (0.33, 0.105), (0.39, 0.045)]
    plate = G.extrude(plate_prof, 0.034, bevel=0.008, inset=0.96)
    groups["side_plate_l"] = [part(plate, MAT.JACK_RED, G.T(0, 0, 0.148))]
    groups["side_plate_r"] = [part(plate, MAT.JACK_RED, G.T(0, 0, -0.148))]
    groups["chassis"] = [
        part(G.box(0.10, 0.07, 0.27, chamfer=0.012), MAT.JACK_RED_DARK,
             G.T(-0.30, 0.085, 0)),
        part(G.box(0.08, 0.06, 0.27, chamfer=0.012), MAT.JACK_RED_DARK,
             G.T(0.30, 0.07, 0)),
    ]
    # wheels: front steel wheels + rear swivel casters
    wheels = []
    for s in (1, -1):
        wheels.append(part(G.cylinder(0.047, 0.042, seg=22, axis="z", bevel=0.008),
                           MAT.STEEL_DARK,
                           G.compose(G.T(0.305, 0.047, s * 0.185), G.Rz(wheel_spin))))
        wheels.append(part(G.cylinder(0.020, 0.05, seg=14, axis="z"), MAT.STEEL,
                           G.T(0.305, 0.047, s * 0.185)))
        wheels.append(part(G.cylinder(0.036, 0.034, seg=20, axis="z", bevel=0.006),
                           MAT.SADDLE_PAD,
                           G.compose(G.T(-0.33, 0.036, s * 0.175), G.Rz(wheel_spin))))
        wheels.append(part(G.box(0.07, 0.075, 0.016, chamfer=0.006), MAT.STEEL_DARK,
                           G.T(-0.33, 0.075, s * 0.198)))
        wheels.append(part(G.cylinder(0.032, 0.018, seg=16, axis="y"), MAT.STEEL,
                           G.T(-0.33, 0.118, s * 0.175)))
    groups["wheels"] = wheels

    # main cylinder (anchor part) + end cap + base block
    groups["main_cylinder"] = [
        part(G.cylinder(0.056, 0.36, seg=26, axis="x", bevel=0.01), MAT.JACK_RED,
             G.T(-0.03, 0.105, 0)),
        part(G.cylinder(0.062, 0.045, seg=26, axis="x"), MAT.STEEL_DARK,
             G.T(0.155, 0.105, 0)),
        part(G.box(0.12, 0.11, 0.13, chamfer=0.015), MAT.STEEL_DARK,
             G.T(-0.245, 0.095, 0)),
    ]
    # reservoir sleeve around the main cylinder
    sleeve_prof = [(0.070, -0.16), (0.070, 0.13), (0.060, 0.13), (0.060, -0.16)]
    groups["reservoir"] = [
        part(G.lathe(sleeve_prof, seg=30, axis="x", cap_start=False, cap_end=False),
             MAT.JACK_RED_DARK, G.T(-0.05, 0.105, 0)),
        part(G.cylinder(0.018, 0.03, seg=12, axis="y"), MAT.STEEL_DARK,
             G.T(-0.16, 0.185, 0)),
    ]
    # ram piston: chrome rod from cylinder toward the arm underside
    ram_base = np.array([0.16, 0.105, 0.0])
    arm_under = ARM_PIVOT + np.array([0.30 * np.cos(arm_angle),
                                      0.30 * np.sin(arm_angle) - 0.045, 0.0])
    groups["main_piston"] = [
        part(G.tube_between(ram_base, arm_under, 0.031, seg=20), MAT.CHROME),
        part(G.cylinder(0.045, 0.07, seg=20, axis="x"), MAT.STEEL,
             G.T(0.17, 0.105, 0)),
        part(G.sphere(0.038, seg=16, rings=10), MAT.STEEL_DARK,
             G.T(*arm_under)),
    ]
    # pump piston (small, vertical, driven by handle) + pump body
    groups["pump_piston"] = [
        part(G.cylinder(0.034, 0.09, seg=18, axis="y"), MAT.STEEL_DARK,
             G.T(-0.30, 0.115, 0.075)),
        part(G.cylinder(0.016, 0.11, seg=14, axis="y"), MAT.CHROME,
             G.T(-0.30, 0.185 + pump_lift, 0.075)),
        part(G.sphere(0.022, seg=14, rings=10), MAT.STEEL,
             G.T(-0.30, 0.245 + pump_lift, 0.075)),
    ]
    # check valves: small bodies + balls beside the pump block
    valves = []
    for i, zo in enumerate((-0.075, 0.0)):
        valves.append(part(G.cylinder(0.021, 0.055, seg=14, axis="y"), MAT.STEEL,
                           G.T(-0.245, 0.075, zo - 0.02)))
        valves.append(part(G.sphere(0.0155, seg=14, rings=10), MAT.CHROME,
                           G.T(-0.245, 0.115, zo - 0.02)))
    groups["check_valves"] = valves

    # lifting arm (pivots) + linkage cheeks
    arm_prof = [(-0.05, -0.048), (0.50, -0.030), (0.565, 0.0),
                (0.50, 0.034), (-0.05, 0.052)]
    arm = G.extrude(arm_prof, 0.095, bevel=0.010, inset=0.95)
    arm_mat = G.compose(G.T(*ARM_PIVOT), G.Rz(arm_angle))
    groups["lifting_arm"] = [
        part(arm, MAT.JACK_RED, arm_mat),
        part(G.cylinder(0.030, 0.34, seg=16, axis="z"), MAT.STEEL_DARK,
             G.T(*ARM_PIVOT)),
    ]
    # saddle stays level on the arm end
    sp = saddle_point(arm_angle)
    groups["saddle"] = [
        part(G.cylinder(0.026, 0.07, seg=16, axis="y"), MAT.STEEL_DARK,
             G.T(sp[0], sp[1] - 0.055, 0)),
        part(G.cylinder(0.078, 0.026, seg=28, axis="y", bevel=0.006), MAT.STEEL,
             G.T(sp[0], sp[1] - 0.013, 0)),
        part(G.cylinder(0.070, 0.014, seg=28, axis="y", bevel=0.004),
             MAT.SADDLE_PAD, G.T(sp[0], sp[1] + 0.004, 0)),
    ]
    # handle: socket + long tube + grip, pivoting at the rear
    handle = [
        part(G.cylinder(0.040, 0.13, seg=18, axis="x"), MAT.STEEL_DARK,
             G.T(-0.05, 0, 0)),
        part(G.tube_between((-0.08, 0, 0), (-0.92, 0, 0), 0.0205, seg=16),
             MAT.STEEL),
        part(G.tube_between((-0.92, 0, 0), (-1.12, 0, 0), 0.024, seg=16),
             MAT.GRIP),
        part(G.sphere(0.026, seg=14, rings=10), MAT.GRIP, G.T(-1.13, 0, 0)),
    ]
    hmat = G.compose(G.T(*HANDLE_PIVOT), G.Rz(-handle_angle))
    groups["handle"] = [part(p.mesh, p.material, hmat @ p.mat4) for p in handle]
    return groups


def flatten_groups(groups, offsets=None):
    """Flatten named jack groups to a Part list, applying explode offsets."""
    out = []
    for name, plist in groups.items():
        off = (offsets or {}).get(name)
        for p in plist:
            m = G.T(*off) @ p.mat4 if off is not None else p.mat4
            out.append(part(p.mesh, p.material, m, p.layer, p.cast))
    return out


# ------------------------------------------------------- cross-section rig
def _shell_y(cx, cz, r_out, r_in, y0, y1, seg=30):
    """Vertical tube shell with the front (+Z) half cut away.

    Returns a mesh in local coords centred at (cx, *, cz); the cut faces
    form flat rims at z=cz so wall thickness reads clearly.
    """
    verts, faces = [], []
    # arc from angle 0..pi in XZ plane gives z <= 0 half (back half kept)
    angs = [np.pi * i / seg for i in range(seg + 1)]

    def ring(r, y):
        idx = []
        for a in angs:
            idx.append(len(verts))
            verts.append((cx + r * np.cos(a), y, cz - r * np.sin(a)))
        return idx

    ob, ot = ring(r_out, y0), ring(r_out, y1)
    ib, it = ring(r_in, y0), ring(r_in, y1)
    for i in range(seg):
        faces.append((ob[i], ob[i + 1], ot[i + 1], ot[i]))      # outer
        faces.append((ib[i], it[i], it[i + 1], ib[i + 1]))      # inner
        faces.append((ot[i], ot[i + 1], it[i + 1], it[i]))      # top rim
        faces.append((ob[i], ib[i], ib[i + 1], ob[i + 1]))      # bottom rim
    for k in (0, seg):                                          # cut faces
        faces.append((ob[k], ot[k], it[k], ib[k]))
    return G.Mesh(verts, faces)


def cross_section(pump_t, main_lift, reservoir_level, flow_phase,
                  delivery=True, fluid_pulse=0.0):
    """Cutaway hydraulic mechanism.  Returns a Part list in local space.

    pump_t: 0 = pump piston up (suction done), 1 = pressed down (delivery).
    main_lift: 0..1 accumulated rise of the large piston.
    reservoir_level: 0..1 fluid height in the reservoir.
    flow_phase: 0..1 particle travel during the active stroke.
    """
    parts = []
    fluid_mat = MAT.FLUID_BRIGHT if fluid_pulse > 0.5 else MAT.FLUID

    # base housing + feet
    parts.append(part(G.box(3.05, 0.30, 0.78, chamfer=0.04), MAT.HOUSING,
                      G.T(0, 0.15, -0.05)))
    parts.append(part(G.box(3.15, 0.07, 0.88, chamfer=0.02), MAT.STEEL_DARK,
                      G.T(0, 0.035, -0.05)))
    parts.append(part(G.box(3.05, 0.05, 0.10, chamfer=0.015), MAT.JACK_RED,
                      G.T(0, 0.325, 0.30)))

    # ---- reservoir chamber (open front, amber fluid inside)
    rx0, rx1, ry0, ry1 = -0.98, -0.28, 0.35, 1.08
    parts.append(part(G.box(rx1 - rx0, ry1 - ry0, 0.05, chamfer=0.01),
                      MAT.HOUSING, G.T((rx0 + rx1) / 2, (ry0 + ry1) / 2, -0.30)))
    for wx in (rx0, rx1):
        parts.append(part(G.box(0.05, ry1 - ry0, 0.62, chamfer=0.01), MAT.HOUSING,
                          G.T(wx, (ry0 + ry1) / 2, 0)))
    parts.append(part(G.box(rx1 - rx0 + 0.06, 0.05, 0.66, chamfer=0.01),
                      MAT.STEEL_DARK, G.T((rx0 + rx1) / 2, ry1 + 0.02, 0)))
    fh = 0.12 + 0.52 * reservoir_level
    parts.append(part(G.box(rx1 - rx0 - 0.07, fh, 0.52, chamfer=0.015), MAT.FLUID,
                      G.T((rx0 + rx1) / 2, ry0 + fh / 2, -0.02)))
    # cut-edge frame around the open front
    for wx in (rx0, rx1):
        parts.append(part(G.box(0.035, ry1 - ry0, 0.035), MAT.CUT_EDGE,
                          G.T(wx, (ry0 + ry1) / 2, 0.31)))

    # ---- pump cylinder (small, left) with cutaway shell
    px = -1.22
    parts.append(part(_shell_y(px, 0, 0.175, 0.150, 0.35, 1.18), MAT.JACK_RED))
    parts.append(part(G.cylinder(0.19, 0.06, seg=26, axis="y"), MAT.STEEL_DARK,
                      G.T(px, 1.20, 0)))
    pump_y = 1.02 - 0.38 * pump_t          # piston centre height
    parts.append(part(G.cylinder(0.148, 0.13, seg=26, axis="y"), MAT.STEEL,
                      G.T(px, pump_y, 0)))
    parts.append(part(G.cylinder(0.152, 0.035, seg=26, axis="y"), MAT.SEAL,
                      G.T(px, pump_y - 0.05, 0)))
    # fluid under pump piston
    pf_h = max(pump_y - 0.065 - 0.38, 0.02)
    parts.append(part(G.cylinder(0.146, pf_h, seg=26, axis="y"), fluid_mat,
                      G.T(px, 0.38 + pf_h / 2, 0)))
    # handle lever: pivot post at far left, lever to the right; the pump
    # rod slides through its gland and a roller rides the lever underside
    pivot = np.array([-1.52, 1.52, 0.0])
    lever_ang = np.radians(16 - 13 * pump_t)
    grip = pivot + np.array([1.52 * np.cos(lever_ang),
                             1.52 * np.sin(lever_ang) - 0.48, 0])
    lever_y_at_pump = pivot[1] + (grip[1] - pivot[1]) * \
        ((px - pivot[0]) / (grip[0] - pivot[0]))
    rod_top = lever_y_at_pump - 0.045
    rod_len = rod_top - (pump_y + 0.05)
    parts.append(part(G.cylinder(0.045, rod_len, seg=16, axis="y"), MAT.CHROME,
                      G.T(px, pump_y + 0.05 + rod_len / 2, 0)))
    parts.append(part(G.sphere(0.048, seg=14, rings=10), MAT.STEEL_DARK,
                      G.T(px, rod_top, 0)))
    parts.append(part(G.box(0.09, 1.20, 0.09, chamfer=0.02), MAT.STEEL_DARK,
                      G.T(pivot[0], 0.92, 0)))
    parts.append(part(G.cylinder(0.055, 0.16, seg=16, axis="z"), MAT.STEEL,
                      G.T(*pivot)))
    parts.append(part(G.tube_between(pivot, grip, 0.034, seg=16), MAT.STEEL))
    grip_end = grip + (grip - pivot) / np.linalg.norm(grip - pivot) * 0.22
    parts.append(part(G.tube_between(grip, grip_end, 0.042, seg=16), MAT.GRIP))

    # ---- main cylinder (large, right) with cutaway shell
    mx = 0.82
    parts.append(part(_shell_y(mx, 0, 0.44, 0.385, 0.35, 1.52, seg=36),
                      MAT.JACK_RED))
    parts.append(part(G.cylinder(0.465, 0.07, seg=36, axis="y"), MAT.STEEL_DARK,
                      G.T(mx, 0.385, 0)))
    # top gland ring (back half) the rod slides through
    parts.append(part(_shell_y(mx, 0, 0.30, 0.155, 1.52, 1.62, seg=30),
                      MAT.STEEL_DARK))
    piston_y = 0.86 + 0.34 * main_lift     # large piston centre
    parts.append(part(G.cylinder(0.380, 0.17, seg=36, axis="y"), MAT.STEEL,
                      G.T(mx, piston_y, 0)))
    parts.append(part(G.cylinder(0.384, 0.04, seg=36, axis="y"), MAT.SEAL,
                      G.T(mx, piston_y - 0.065, 0)))
    mf_h = piston_y - 0.085 - 0.40
    parts.append(part(G.cylinder(0.378, mf_h, seg=36, axis="y"), fluid_mat,
                      G.T(mx, 0.40 + mf_h / 2, 0)))
    rod_top = piston_y + 0.62
    parts.append(part(G.cylinder(0.140, 0.62, seg=26, axis="y"), MAT.CHROME,
                      G.T(mx, piston_y + 0.31, 0)))
    parts.append(part(G.cylinder(0.30, 0.07, seg=30, axis="y", bevel=0.015),
                      MAT.STEEL_DARK, G.T(mx, rod_top + 0.035, 0)))
    parts.append(part(G.cylinder(0.27, 0.035, seg=30, axis="y"), MAT.SADDLE_PAD,
                      G.T(mx, rod_top + 0.085, 0)))

    # ---- fluid channel along the base + check valves + flow particles
    parts.append(part(G.box(2.05, 0.13, 0.20, chamfer=0.02), fluid_mat,
                      G.T(-0.20, 0.44, 0)))
    parts.append(part(G.box(2.10, 0.035, 0.26, chamfer=0.01), MAT.STEEL_DARK,
                      G.T(-0.20, 0.522, 0)))
    parts.append(part(G.box(2.10, 0.035, 0.26, chamfer=0.01), MAT.STEEL_DARK,
                      G.T(-0.20, 0.358, 0)))
    # suction valve (reservoir->pump) and delivery valve (pump->main)
    for vx, open_now in ((-1.08, not delivery), (-0.10, delivery)):
        parts.append(part(G.cylinder(0.105, 0.10, seg=20, axis="z"), MAT.HOUSING,
                          G.T(vx, 0.44, 0.10)))
        parts.append(part(G.torus(0.082, 0.016, seg=20, tube=8, axis="z"),
                          MAT.STEEL, G.T(vx, 0.44, 0.155)))
        ball_y = 0.505 if open_now else 0.44
        parts.append(part(G.sphere(0.050, seg=16, rings=12), MAT.CHROME,
                          G.T(vx, ball_y, 0.16)))
        parts.append(part(G.cylinder(0.060, 0.028, seg=16, axis="y"), MAT.SEAL,
                          G.T(vx, 0.40, 0.16)))
    if flow_phase is not None:
        if delivery:
            x0, x1 = -0.10, 0.70
        else:
            x0, x1 = -0.80, -1.18
        for k in range(6):
            t = (flow_phase + k / 6.0) % 1.0
            px_ = x0 + (x1 - x0) * t
            parts.append(part(G.sphere(0.034, seg=12, rings=9), MAT.FLUID_BRIGHT,
                              G.T(px_, 0.44, 0.135), cast=False))
    return parts, {"grip": grip_end, "rod_top": rod_top + 0.10, "main_x": mx}
