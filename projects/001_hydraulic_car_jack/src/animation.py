"""Scene choreography: exact-frame animation for the 750-frame video.

One clear idea per beat (voiceover-matched-visuals discipline applied to
a silent video): problem -> solution -> exploded -> cross-section ->
practical lift -> hero.  Scene ranges are exact frame counts; 8-frame
cross-dissolves sit on the boundaries.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__),
                                                "..", "..", "..")))
from shared.engine3d import geometry as G                    # noqa: E402
from shared.engine3d.animation import seg, smooth, clamp01, lerp  # noqa: E402
from shared.engine3d.renderer import Item, Lighting          # noqa: E402
from shared.engine3d.materials import Material               # noqa: E402
import materials as MAT                                      # noqa: E402
import models                                                # noqa: E402
import environment                                           # noqa: E402
from camera import camera_for                                # noqa: E402

SCENES = {1: (0, 119), 2: (120, 239), 3: (240, 389),
           4: (390, 539), 5: (540, 689), 6: (690, 749)}
BOUNDARIES = [120, 240, 390, 540, 690]

_CAR_BODY = models.car_body()
_WHEEL = models.wheel()
_GARAGE = environment.garage()
_BACKDROP = environment.technical_backdrop()
_ARROW = G.arrow(0.5, 0.045, 0.115)
_RING = G.torus(0.30, 0.012, seg=36, tube=8, axis="y")

GARAGE_LIGHT = Lighting(
    key_dir=(0.55, 0.85, -0.45), key_color=(1.0, 0.96, 0.90), key_intensity=0.95,
    fill_dir=(-0.6, 0.35, 0.8), fill_color=(0.85, 0.90, 1.0), fill_intensity=0.34,
    rim_dir=(-0.7, 0.6, -0.6), rim_color=(0.75, 0.85, 1.0), rim_intensity=0.45,
    sky=(0.58, 0.64, 0.72), ground=(0.34, 0.32, 0.29), ambient=0.58,
    shadow_strength=0.40, shadow_blur=9.0)
TECH_LIGHT = Lighting(
    key_dir=(0.5, 0.9, 0.55), key_color=(1.0, 0.98, 0.95), key_intensity=0.92,
    fill_dir=(-0.7, 0.3, 0.6), fill_color=(0.85, 0.90, 1.0), fill_intensity=0.38,
    rim_dir=(-0.4, 0.7, -0.7), rim_color=(0.75, 0.85, 1.0), rim_intensity=0.55,
    sky=(0.62, 0.68, 0.76), ground=(0.38, 0.38, 0.40), ambient=0.55,
    shadow_strength=0.27, shadow_blur=12.0)

GARAGE_BG = dict(top=(0.80, 0.83, 0.86), bottom=(0.58, 0.60, 0.62),
                 glow=(1.0, 0.95, 0.85), glow_xy=(0.80, 0.32),
                 glow_radius=0.55, glow_strength=0.18)
TECH_BG = dict(top=(0.88, 0.91, 0.94), bottom=(0.71, 0.75, 0.80),
               glow=(1.0, 1.0, 1.0), glow_xy=(0.5, 0.40),
               glow_radius=0.70, glow_strength=0.22)


def place(parts, world):
    return [Item(p.mesh, world @ p.mat4, p.material, p.layer, p.cast)
            for p in parts]


def body_matrix(u, shake=0.0):
    """Car body transform for lift amount u (0 = parked, 1 = raised)."""
    return (G.T(0, 0.060 * u + shake, 0)
            @ G.Rx(-np.radians(3.4 * u)) @ G.Rz(np.radians(1.5 * u)))


SILL_LOCAL = np.array([0.92, 0.235, 0.82])


def sill_world(u):
    m = body_matrix(u)
    return m[:3, :3] @ SILL_LOCAL + m[:3, 3]


def jack_in_garage(u, handle_deg, pump_lift=0.0, wheel_spin=0.0,
                   jack_x=None, jack_z=None, yaw=0.0, arm_deg=None):
    """Jack items positioned with the saddle exactly under the sill point."""
    sill = sill_world(u)
    if arm_deg is None:
        sin_a = (sill[1] - 0.011 - 0.215) / models.ARM_LEN
        arm_angle = np.arcsin(np.clip(sin_a, -0.2, 0.9))
    else:
        arm_angle = np.radians(arm_deg)
    sp = models.saddle_point(arm_angle)
    if jack_x is None:
        jack_x = sill[0]
    if jack_z is None:
        jack_z = sill[2] + sp[0]      # local +X maps to world -Z (Ry 90 deg)
    groups = models.jack_parts(arm_angle, np.radians(handle_deg),
                               pump_lift=pump_lift, wheel_spin=wheel_spin)
    world = G.T(jack_x, 0, jack_z) @ G.Ry(np.pi / 2 + yaw)
    return place(models.flatten_groups(groups), world)


def car_items(u, shake=0.0, fl_wheel_lift=0.0):
    items = place(_CAR_BODY, body_matrix(u, shake))
    for name, pos in models.WHEEL_POS.items():
        lift = fl_wheel_lift if name == "FL" else 0.0
        mirror = G.Ry(np.pi) if pos[2] < 0 else np.eye(4)
        world = G.T(pos[0], pos[1] + lift, pos[2]) @ mirror
        items += place(_WHEEL, world)
    return items


def _alpha_variant(mat, alpha):
    return Material(mat.color, spec=mat.spec, shininess=mat.shininess,
                    emissive=mat.emissive, alpha=alpha)


# ------------------------------------------------------------------ scenes
def scene1(frame):
    items = place(_GARAGE, np.eye(4))
    shake, arrow_items = 0.0, []
    for (f0, f1, strength) in ((28, 78, 1.0), (84, 117, 0.72)):
        if f0 <= frame <= f1:
            t = (frame - f0) / (f1 - f0)
            grow = smooth(t / 0.32)
            strain = smooth((t - 0.32) / 0.18) * (1 - smooth((t - 0.78) / 0.22))
            fade = 1 - smooth((t - 0.80) / 0.20)
            height = (0.10 + 0.24 * grow * strength) * (0.55 + 0.45 * fade)
            tremble = 0.006 * strain * np.sin(frame * 2.3)
            shake = -0.004 * strain * strength + 0.0012 * strain * np.sin(frame * 2.3)
            mat = _alpha_variant(MAT.FORCE_IN, 0.94 * fade * smooth(t / 0.12))
            m = (G.T(0.92 + tremble, -0.085, 0.92)
                 @ G.S(0.92, height / 0.5, 0.92))
            arrow_items.append(Item(_ARROW, m, mat, layer=2, cast_shadow=False))
            ring_mat = _alpha_variant(MAT.FORCE_IN, 0.32 * fade * strain)
            rs = 0.45 + 0.55 * strain
            arrow_items.append(Item(_RING, G.T(0.92, 0.012, 0.92) @ G.S(rs, 1, rs),
                                    ring_mat, layer=2, cast_shadow=False))
    items += car_items(0.0, shake=shake)
    items += arrow_items
    return items, GARAGE_LIGHT, GARAGE_BG, None


def scene2(frame):
    items = place(_GARAGE, np.eye(4))
    items += car_items(0.0)
    t = seg(frame, 126, 214)
    arm_deg = lerp(-1.5, 0.4, seg(frame, 212, 234))
    sp = models.saddle_point(np.radians(arm_deg))
    jack_x = lerp(1.82, 0.92, t)
    jack_z = lerp(2.85, 0.82 + sp[0], t)
    yaw = lerp(-0.38, 0.0, t)
    spin = t * 40.0
    items += jack_in_garage(0.0, handle_deg=40, wheel_spin=spin,
                            jack_x=jack_x, jack_z=jack_z, yaw=yaw,
                            arm_deg=arm_deg)
    return items, GARAGE_LIGHT, GARAGE_BG, None


EXPLODE = [
    ("handle", (-0.36, 0.25, 0.0), (-0.72, 0.42, 0.0)),
    ("saddle", (0.12, 0.56, 0.0), (0.34, 0.36, 0.0)),
    ("lifting_arm", (0.02, 0.42, 0.0), (0.08, 0.24, 0.0)),
    ("main_piston", (0.50, 0.11, 0.0), (0.30, 0.12, 0.0)),
    ("reservoir", (-0.09, 0.37, -0.38), (-0.05, 0.11, 0.0)),
    ("pump_piston", (-0.15, 0.43, 0.16), (-0.30, 0.19, 0.075)),
    ("check_valves", (-0.03, 0.26, 0.34), (-0.245, 0.09, -0.02)),
    ("side_plate_l", (0.0, -0.03, 0.37), (0.0, 0.10, 0.148)),
    ("side_plate_r", (0.0, -0.03, -0.37), (0.0, 0.10, -0.148)),
    ("wheels", (0.0, -0.27, 0.0), (0.0, 0.05, 0.0)),
]


def scene3(frame):
    items = place(_BACKDROP, np.eye(4))
    groups = models.jack_parts(np.radians(16), np.radians(34))
    offsets, guides = {}, []
    n = len(EXPLODE)
    for i, (name, off, anchor) in enumerate(EXPLODE):
        p = seg(frame, 256 + i * 4, 294 + i * 4)
        p -= seg(frame, 344 + (n - 1 - i) * 2, 374 + (n - 1 - i) * 2)
        p = clamp01(p)
        offsets[name] = tuple(np.array(off) * p)
        if p > 0.02:
            a = np.array(anchor)
            guides.append(models.part(
                G.tube_between(a, a + np.array(off) * p, 0.0045, seg=6),
                MAT.GUIDE_LINE, cast=False))
    parts = models.flatten_groups(groups, offsets) + guides
    world = G.T(-0.05, 0.44, 0) @ G.Ry(0.42) @ G.S(1.55)
    items += place(parts, world)
    return items, TECH_LIGHT, TECH_BG, None


def scene4(frame):
    items = place(_BACKDROP, np.eye(4))
    # 4 pump cycles of 32 frames starting at 402: suction 14, delivery 14, pause 4
    local = frame - 402
    if local < 0:
        pump_t, lift, level, flow, delivery = 1.0, 0.0, 1.0, None, False
    elif local >= 128:
        pump_t, lift, level, flow, delivery = 1.0, 1.0, 0.40, None, False
    else:
        cycle, ph = divmod(local, 32)
        if ph < 14:                       # suction: piston rises, fluid drawn in
            s = smooth(ph / 14)
            pump_t, delivery, flow = 1 - s, False, s
            lift = cycle / 4
            level = 1 - 0.6 * (cycle + 0.5 * s) / 4
        elif ph < 28:                     # delivery: fluid pushed to main cylinder
            s = smooth((ph - 14) / 14)
            pump_t, delivery, flow = s, True, s
            lift = (cycle + s) / 4
            level = 1 - 0.6 * (cycle + 0.5 + 0.5 * s) / 4
        else:
            pump_t, delivery, flow = 1.0, False, None
            lift = (cycle + 1) / 4
            level = 1 - 0.6 * (cycle + 1) / 4
    pulse = 1.0 if delivery and flow is not None and 0.15 < flow < 0.9 else 0.0
    parts, info = models.cross_section(pump_t, lift, level, flow,
                                       delivery=delivery, fluid_pulse=pulse)
    items += place(parts, np.eye(4))
    # small amber input arrow above the grip (active on delivery strokes)
    grip = info["grip"]
    in_alpha = 0.25 + 0.70 * pulse
    in_len = 0.30 + 0.14 * pulse
    m = (G.T(grip[0] - 0.02, grip[1] + 0.16 + in_len, 0)
         @ G.Rx(np.pi) @ G.S(0.8, in_len / 0.5, 0.8))
    items.append(Item(_ARROW, m, _alpha_variant(MAT.FORCE_IN, in_alpha),
                      layer=2, cast_shadow=False))
    # large green output arrow above the saddle, growing with lift
    out_len = 0.42 + 0.38 * lift
    out_alpha = 0.55 + 0.40 * pulse
    m = (G.T(info["main_x"], info["rod_top"] + 0.02, 0)
         @ G.S(1.15, out_len / 0.5, 1.15))
    items.append(Item(_ARROW, m, _alpha_variant(MAT.FORCE_OUT, out_alpha),
                      layer=2, cast_shadow=False))
    return items, TECH_LIGHT, TECH_BG, None


DOWN_STROKES = [548, 578, 608, 638, 668]


def _pump_state(frame):
    """Handle angle (deg) and accumulated lift u for scene 5."""
    u = sum(seg(frame, s, s + 13) for s in DOWN_STROKES) / len(DOWN_STROKES)
    if frame < DOWN_STROKES[0]:
        handle = lerp(37, 42, seg(frame, 540, 548))
    else:
        handle = 42.0
        for s in DOWN_STROKES:
            if s <= frame < s + 13:
                handle = lerp(42, 15, seg(frame, s, s + 13))
            elif s + 13 <= frame < s + 30:
                handle = lerp(15, 42, seg(frame, s + 13, s + 30))
    if frame > 681:                       # gentle settle after the last pump
        k = frame - 681
        u *= 1 - 0.006 * np.sin(k * 0.9) * np.exp(-k / 6)
    return handle, clamp01(u)


def scene5(frame):
    items = place(_GARAGE, np.eye(4))
    handle, u = _pump_state(frame)
    pump_lift = 0.030 * (42 - handle) / 27
    items += car_items(u, fl_wheel_lift=0.030 * smooth((u - 0.8) / 0.2))
    items += jack_in_garage(u, handle_deg=handle, pump_lift=pump_lift)
    return items, GARAGE_LIGHT, GARAGE_BG, None


def scene6(frame):
    items = place(_GARAGE, np.eye(4))
    items += car_items(1.0, fl_wheel_lift=0.030)
    items += jack_in_garage(1.0, handle_deg=30)
    return items, GARAGE_LIGHT, GARAGE_BG, (1.03, 1.0, 0.96)


_BUILDERS = {1: scene1, 2: scene2, 3: scene3, 4: scene4, 5: scene5, 6: scene6}


def scene_of(frame):
    for scene, (f0, f1) in SCENES.items():
        if f0 <= frame <= f1:
            return scene
    return 6 if frame > 749 else 1


def frame_layers(frame):
    """[(items, camera, lighting, bg, grade, weight)] for one output frame,
    with 8-frame cross-dissolves centred on scene boundaries."""
    for b in BOUNDARIES:
        if b - 4 < frame < b + 4:
            alpha = (frame - (b - 4)) / 8
            layers = []
            for scene, weight in ((scene_of(b - 1), 1 - alpha),
                                  (scene_of(b), alpha)):
                f0, f1 = SCENES[scene]
                clamped = min(max(frame, f0), f1)
                items, light, bg, grade = _BUILDERS[scene](clamped)
                layers.append((items, camera_for(scene, clamped),
                               light, bg, grade, weight))
            return layers
    scene = scene_of(frame)
    items, light, bg, grade = _BUILDERS[scene](frame)
    return [(items, camera_for(scene, frame), light, bg, grade, 1.0)]
