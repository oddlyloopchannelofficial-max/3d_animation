#!/usr/bin/env python3
"""Can a Helicopter Fly on the Moon? - 60s silent cinematic 3D explainer.
Library assets (pin 15ea0f23, codex-v8-studio-01, SHA-256 verified):
PLT_001/003_Palm, TER_002_Alpine, HUM_IND_001, BRD_001_Gull.
No helicopter/astronaut in library -> helicopter + astronaut are detailed
procedural builds (disclosed). No text/captions/audio.
Science: Earth rotor pushes air down -> lift; tail rotor counters torque.
Moon: near-vacuum, rotor pushes almost no air -> no lift, stays grounded."""
import sys, os, math, json, time, statistics
import numpy as np
V12 = os.path.expanduser("~/workspace/3d_animation/studio_v12")
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ["renderer", "asset_import", "quality_control", "character",
          "clothing", "environment", "architecture", "materials", "animals"]:
    p = os.path.join(V12, d)
    if p not in sys.path: sys.path.insert(0, p)
import capability_tests as ct
import glb_loader_v3 as glb
from renderer_v3 import Item, Material, Environment, hex_color

T, RY, RX, RZ, S = ct.T, ct.RY, ct.RX, ct.RZ, ct.S
FPS = 60
ASSETS = os.path.join(HERE, "assets")
_CACHE = {}
def asset(name):
    if name not in _CACHE:
        _CACHE[name] = glb.load_glb_v3(os.path.join(ASSETS, name))
    return _CACHE[name]

def mat(color, rough=0.6, metal=0.0, name="m", **kw):
    return Material(color=color, roughness=rough, metallic=metal, name=name, **kw)
def item(mesh, material, matrix=None, name="it", **kw):
    return Item(mesh, material, np.eye(4) if matrix is None else matrix, name=name, **kw)
def smooth01(f): f = min(1, max(0, f)); return f*f*(3-2*f)
def seg(t, a, b): return smooth01((t-a)/(b-a))
def lerp(a, b, f): return a + (b-a)*f
def lerp_col(c1, c2, f):
    a, b = np.array(hex_color(c1)), np.array(hex_color(c2))
    return tuple(a + (b-a)*f)

# materials
WHITE = mat("#e8e6e1", .32, .15, "heli_white", clearcoat=.5)
ORANGE = mat("#e8641c", .38, .1, "heli_orange", clearcoat=.4)
DARK = mat("#26292e", .5, .6, "dark_metal")
GLASS = mat("#16222e", .08, .9, "canopy_glass", clearcoat=1.0)
STEEL = mat("#8b939c", .34, .9, "steel")
BLADE = mat("#33373d", .45, .5, "blade")
BLADE_TIP = mat("#f2c230", .5, .1, "blade_tip")
YELLOW = mat("#FFD400", .4, 0, "arrow_y", emissive="#FFD400", emissive_strength=.55)
BLUE_AR = mat("#3fa9f5", .4, 0, "arrow_b", emissive="#1c6fb8", emissive_strength=.5)
RED_AR = mat("#e03a2e", .4, 0, "arrow_r", emissive="#8f1d14", emissive_strength=.5)
AIR_M = mat("#9fd4ff", .3, 0, "air", alpha=.34, alpha_mode="BLEND",
            emissive="#4d9fd8", emissive_strength=.35)
DUST_M = mat("#c9b18c", .95, 0, "dust", alpha=.4, alpha_mode="BLEND")
MOONDUST_M = mat("#b8b8b8", .95, 0, "moondust", alpha=.35, alpha_mode="BLEND")
BLUR_M = mat("#cfd6dd", .6, 0, "rotor_blur", alpha=.16, alpha_mode="BLEND")
SUIT = mat("#eef0f2", .55, .05, "suit")
VISOR = mat("#c98a1e", .12, .95, "visor", clearcoat=1.0)
ROCK = mat("#7d7d80", .95, 0, "moon_rock", bump_strength=.3)
CRATER = mat("#5c5c60", .98, 0, "crater", bump_strength=.2)

def glb_items(name, matrix, clip=None, ct_=0.0):
    a = asset(name)
    if a.skinned_prims:
        items, _ = a.pose_items(clip, ct_, matrix)
    else:
        items = a.static_items(root_matrix=matrix)
    return items

def arrow(p0, p1, material, r=0.045, head=0.22):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0; L = np.linalg.norm(d); u = d / L
    tip = p1; base = p1 - u * head
    items = [item(ct.tube(tuple(p0), tuple(base), r, 10), material, name="arrow")]
    # cone axis +Y -> align to u via rotation from Y
    axis = np.cross([0, 1, 0], u); s = np.linalg.norm(axis)
    if s < 1e-6:
        R = RX(math.pi) if u[1] < 0 else np.eye(4)
    else:
        axis = axis / s; ang = math.acos(np.clip(u[1], -1, 1))
        K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]],
                      [-axis[1], axis[0], 0]])
        R3 = np.eye(3) + math.sin(ang)*K + (1-math.cos(ang))*(K@K)
        R = np.eye(4); R[:3, :3] = R3
    items.append(item(ct.cone(r*2.7, head, 14), material, T(*base) @ R, name="arrow_head"))
    return items

def arc_arrow(center, radius, a0, a1, y, material=YELLOW, r=0.05):
    items = []; n = 26; pts = []
    for i in range(n+1):
        a = a0 + (a1-a0)*i/n
        pts.append(np.array([center[0]+radius*math.cos(a), y,
                             center[2]+radius*math.sin(a)]))
    for p0, p1 in zip(pts, pts[1:]):
        items.append(item(ct.tube(tuple(p0), tuple(p1), r, 8), material, name="arc"))
    direction = 1 if a1 > a0 else -1
    tangent = np.array([-math.sin(a1)*direction, 0, math.cos(a1)*direction])
    items += arrow(pts[-1], pts[-1] + tangent*0.34, material, r, 0.3)
    return items

# ---------- helicopter (procedural, detailed) ----------
def helicopter(t, pos, yaw, pitch, roll, rotor_ang, tail_ang, blur_alpha):
    """pos = skid-bottom centre. Nose +Z local."""
    items = []
    base = T(*pos) @ RY(yaw) @ RX(pitch) @ RZ(roll)
    def add(mesh, material, m, name="heli", **kw):
        items.append(item(mesh, material, base @ m, name=name, **kw))
    # fuselage: main body + nose taper + cabin top
    add(ct.sphere(1.0, 28, 20), WHITE, T(0, 1.25, 0.1) @ S(0.82, 0.78, 1.55), "fuselage")
    add(ct.sphere(1.0, 24, 16), ORANGE, T(0, 0.92, 0.15) @ S(0.84, 0.5, 1.5), "belly_stripe")
    # canopy glass front
    add(ct.sphere(1.0, 26, 18), GLASS, T(0, 1.52, 1.02) @ S(0.58, 0.46, 0.72), "canopy")
    add(ct.box(0.07, 0.6, 0.1), DARK, T(0, 1.54, 1.66) @ RX(-0.35), "canopy_pillar")
    add(ct.sphere(1.0, 20, 14), WHITE, T(0, 0.98, 1.18) @ S(0.62, 0.42, 0.62), "nose")
    # side windows
    for sx in (-1, 1):
        add(ct.box(0.04, 0.42, 0.62), GLASS, T(sx*0.79, 1.45, 0.35), "window")
        add(ct.box(0.04, 0.36, 0.5), GLASS, T(sx*0.80, 1.42, -0.45), "window2")
        add(ct.box(0.03, 0.1, 1.9), ORANGE, T(sx*0.83, 1.02, 0.0), "side_stripe")
        add(ct.box(0.03, 0.05, 0.3), DARK, T(sx*0.84, 1.18, 0.55), "door_handle")
    # engine deck + exhausts + intake
    add(ct.box(0.78, 0.34, 1.5), ORANGE, T(0, 2.02, -0.15), "engine_deck")
    add(ct.box(0.5, 0.16, 0.7), DARK, T(0, 2.24, 0.25), "intake")
    for sx in (-1, 1):
        add(ct.cyl(0.11, 0.13, 0.5, 14), DARK,
            T(sx*0.42, 2.05, -0.75) @ RX(math.pi/2) @ T(0, -0.25, 0), "exhaust")
    # mast + rotor head
    add(ct.cyl(0.09, 0.09, 0.42, 14), STEEL, T(0, 2.2, -0.1), "mast")
    add(ct.sphere(0.17, 16, 12), DARK, T(0, 2.46, -0.1) @ S(1, 0.7, 1), "hub")
    add(ct.box(0.5, 0.1, 0.5), STEEL, T(0, 2.38, -0.1) @ RY(rotor_ang), "swashplate")
    # main rotor: 4 pitched blades
    blade_pitch = 0.21
    for i in range(4):
        a = rotor_ang + i*math.pi/2
        m = T(0, 2.5, -0.1) @ RY(a) @ T(1.55, 0, 0) @ RX(blade_pitch)
        add(ct.box(2.9, 0.045, 0.34), BLADE, m, "main_blade")
        add(ct.box(0.34, 0.05, 0.35), BLADE_TIP,
            T(0, 2.5, -0.1) @ RY(a) @ T(2.85, 0, 0) @ RX(blade_pitch), "blade_tip")
        add(ct.box(0.42, 0.09, 0.16), DARK,
            T(0, 2.5, -0.1) @ RY(a) @ T(0.32, 0, 0), "blade_grip")
    if blur_alpha > 0.02:
        bm = mat("#cfd6dd", .6, 0, "rotor_blur", alpha=blur_alpha, alpha_mode="BLEND")
        add(ct.cyl(3.02, 3.02, 0.025, 48), bm, T(0, 2.5, -0.1) @ T(0, -0.012, 0),
            "rotor_blur", cast_shadow=False)
    # tail boom (tapered) + fin + stabilizer
    add(ct.cyl(0.30, 0.13, 2.9, 18), WHITE,
        T(0, 1.45, -1.25) @ RX(-math.pi/2 - 0.06) @ T(0, 0, 0), "tail_boom")
    add(ct.box(0.08, 0.95, 0.62), ORANGE, T(0, 1.95, -4.05) @ RX(0.18), "tail_fin")
    add(ct.box(0.08, 0.55, 0.45), WHITE, T(0, 1.25, -4.1) @ RX(-0.15), "tail_fin_low")
    add(ct.box(1.25, 0.06, 0.4), WHITE, T(0, 1.72, -3.35), "stabilizer")
    add(ct.sphere(0.07, 12, 8), mat("#ff2a1e", .4, 0, "beacon",
        emissive="#ff2a1e", emissive_strength=1.2), T(0, 2.48, -4.12), "beacon")
    # tail rotor on +X side of fin, spins about X
    add(ct.cyl(0.09, 0.09, 0.16, 12), DARK,
        T(0.1, 2.0, -4.05) @ RZ(math.pi/2), "tail_hub")
    for i in range(2):
        a = tail_ang + i*math.pi
        add(ct.box(0.04, 1.15, 0.17), BLADE,
            T(0.2, 2.0, -4.05) @ RX(a) @ T(0, 0.0, 0), "tail_blade")
        add(ct.box(0.045, 0.2, 0.18), BLADE_TIP,
            T(0.2, 2.0, -4.05) @ RX(a) @ T(0, 0.52, 0), "tail_tip")
        add(ct.box(0.045, 0.2, 0.18), BLADE_TIP,
            T(0.2, 2.0, -4.05) @ RX(a) @ T(0, -0.52, 0), "tail_tip2")
    # skids + struts
    for sx in (-1, 1):
        add(ct.tube((sx*0.78, 0.12, 1.55), (sx*0.78, 0.12, -1.35), 0.055, 12), STEEL, np.eye(4), "skid")
        add(ct.tube((sx*0.78, 0.12, 1.55), (sx*0.78, 0.42, 1.95), 0.055, 12), STEEL, np.eye(4), "skid_front")
        for zz in (0.85, -0.75):
            add(ct.tube((sx*0.78, 0.14, zz), (sx*0.45, 0.72, zz*0.8), 0.045, 10), STEEL, np.eye(4), "strut")
    # details: landing light, antenna, wire cutter
    add(ct.sphere(0.09, 12, 8), mat("#fff3c4", .3, 0, "light",
        emissive="#ffedb0", emissive_strength=1.4), T(0, 0.78, 1.55), "landing_light")
    add(ct.tube((0, 2.2, 0.75), (0, 2.62, 0.55), 0.02, 8), DARK, np.eye(4), "cutter")
    add(ct.tube((0, 0.55, -0.4), (0, 0.25, -0.55), 0.018, 8), DARK, np.eye(4), "antenna")
    return items

def astronaut(t, pos, yaw, shrug=0.0, walk_phase=None):
    items = []
    base = T(*pos) @ RY(yaw)
    def add(mesh, material, m, name="astro"):
        items.append(item(mesh, material, base @ m, name=name))
    bob = 0.05*abs(math.sin(walk_phase)) if walk_phase is not None else 0.0
    add(ct.sphere(1.0, 20, 14), SUIT, T(0, 1.05+bob, 0) @ S(0.34, 0.46, 0.27), "torso")
    add(ct.box(0.46, 0.62, 0.26), mat("#d7dbe0", .6, .1, "pack"), T(0, 1.12+bob, -0.34), "backpack")
    add(ct.box(0.3, 0.22, 0.06), mat("#3a6ea8", .5, .2, "chest"), T(0, 1.18+bob, 0.27), "chest_unit")
    for i, c in enumerate(["#e03a2e", "#3fa9f5", "#37b24d"]):
        add(ct.sphere(0.035, 10, 8), mat(c, .4, 0, "btn", emissive=c, emissive_strength=.6),
            T(-0.09+i*0.09, 1.22+bob, 0.31), "button")
    # helmet + gold visor
    add(ct.sphere(0.27, 22, 16), SUIT, T(0, 1.72+bob, 0), "helmet")
    add(ct.sphere(0.235, 22, 16), VISOR, T(0, 1.72+bob, 0.07) @ S(0.92, 0.92, 0.92), "visor")
    # arms: shrug raises both; walk swings
    for sx in (-1, 1):
        swing = 0.45*math.sin(walk_phase + (0 if sx > 0 else math.pi)) if walk_phase is not None else 0.0
        sh = shrug * 1.15
        elbow = np.array([sx*(0.42+0.28*sh), 1.28+bob+0.3*sh, 0.12*math.sin(swing)])
        hand = elbow + np.array([sx*(0.16+0.3*sh), -0.34+0.55*sh, 0.1])
        add(ct.tube((sx*0.34, 1.38+bob, 0), tuple(elbow), 0.105, 12), SUIT, np.eye(4), "arm")
        add(ct.tube(tuple(elbow), tuple(hand), 0.095, 12), SUIT, np.eye(4), "forearm")
        add(ct.sphere(0.11, 14, 10), mat("#c9ced6", .7, 0, "glove"), T(*hand), "glove")
        add(ct.box(0.2, 0.09, 0.2), ORANGE, T(sx*0.36, 1.42+bob, 0), "shoulder_patch")
    # legs
    for sx in (-1, 1):
        ph = walk_phase + (math.pi if sx > 0 else 0) if walk_phase is not None else 0.0
        lift = max(0.0, math.sin(ph))*0.16 if walk_phase is not None else 0.0
        fwd = 0.3*math.cos(ph) if walk_phase is not None else 0.0
        knee = np.array([sx*0.17, 0.52+bob, fwd*0.5])
        foot = np.array([sx*0.18, 0.09+lift, fwd])
        add(ct.tube((sx*0.16, 0.78+bob, 0), tuple(knee), 0.13, 12), SUIT, np.eye(4), "leg")
        add(ct.tube(tuple(knee), tuple(foot), 0.115, 12), SUIT, np.eye(4), "shin")
        add(ct.box(0.2, 0.13, 0.36), mat("#9aa0a8", .8, .1, "boot"),
            T(foot[0], foot[1]-0.02, foot[2]+0.06), "boot")
    return items

# ---------- timeline helpers ----------
def rotor_speed(t):
    """rad/s visual speed profile."""
    if t < 4: return lerp(0.5, 9.0, seg(t, 0, 4))
    if t < 9: return 9.0
    if t < 11: return lerp(9.0, 2.6, seg(t, 9, 11))      # slow-mo explain
    if t < 15: return 2.6
    if t < 17: return lerp(2.6, 9.0, seg(t, 15, 17))
    if t < 32: return 9.0
    if t < 34: return lerp(9.0, 13.0, seg(t, 32, 34))    # Moon: faster, still no lift
    if t < 50: return 13.0
    return lerp(13.0, 0.4, seg(t, 50, 58))

def integrate(fn, t, dt=0.05):
    n = max(1, int(t/dt)); return sum(fn(i*dt) for i in range(n))*dt

_ROTOR_CACHE = {}
def rotor_angle(t):
    key = round(t, 3)
    if key not in _ROTOR_CACHE:
        _ROTOR_CACHE[key] = integrate(rotor_speed, t)
    return _ROTOR_CACHE[key]

def heli_height(t):
    if t < 4: return 0.0
    if t < 8: return 2.1*seg(t, 4, 8)
    if t < 24: return 2.1 + 0.12*math.sin((t-8)*1.4)
    if t < 31: return lerp(2.1, 0.0, seg(t, 24, 31))
    return 0.0

def env_at(t):
    m = seg(t, 24, 32)  # Earth -> Moon morph
    e = Environment()
    e.sun_dir = np.array([0.5, 0.72, 0.6]); e.sun_dir /= np.linalg.norm(e.sun_dir)
    e.sun_color = tuple(np.array(lerp_col("#fff0d0", "#ffffff", m))*lerp(2.7, 3.1, m))
    e.fill_dir = np.array([-0.6, 0.35, 0.5]); e.fill_dir /= np.linalg.norm(e.fill_dir)
    e.fill_color = tuple(np.array(lerp_col("#a8c8e8", "#2a3040", m))*lerp(0.45, 0.5, m))
    e.sky_top = lerp_col("#2e6db4", "#020308", m)
    e.sky_horizon = lerp_col("#8fc0e4", "#0a0d14", m)
    e.sky_ambient = tuple(np.array(lerp_col("#8fb4d8", "#232833", m))*lerp(0.55, 0.6, m))
    e.ground_ambient = tuple(np.array(lerp_col("#7a8a5e", "#4c4c50", m))*0.5)
    e.fog_color = lerp_col("#c4dcee", "#05070c", m)
    e.fog_density = lerp(0.010, 0.0015, m)
    e.exposure = lerp(0.95, 1.0, m)
    e.bloom_strength = 0.28; e.vignette = 0.3
    e.shadow_radius = 9.0; e.shadow_strength = 0.95
    return e, m

RNG = np.random.default_rng(7)
AIR_SEEDS = RNG.uniform(0, 1, (110, 4))
STAR_POS = []
for i in range(150):
    a = RNG.uniform(0, 2*math.pi); el = RNG.uniform(0.12, 1.35); r = 46
    STAR_POS.append((r*math.cos(el)*math.cos(a), r*math.sin(el), r*math.cos(el)*math.sin(a)))
ROCKS = [(RNG.uniform(-9, 9), RNG.uniform(-9, 3), RNG.uniform(0.12, 0.5)) for _ in range(26)]
CRATERS = [(-4.6, -3.4, 1.5), (4.8, -2.6, 1.1), (-3.2, 2.8, 0.8), (5.6, 1.8, 0.65)]

def scene(t):
    items = []
    m = seg(t, 24, 32)
    h = heli_height(t)
    yaw = 0.5 + 0.25*seg(t, 16, 24) - 0.15*seg(t, 42, 50)
    if 16 <= t <= 24:  # torque yaw wobble then stabilise
        yaw += 0.16*math.sin((t-16)*2.2)*math.exp(-(t-16)/3.5)
    pitch = 0.05*seg(t, 18, 24)*(1-seg(t, 24, 30))
    roll = 0.03*math.sin(t*1.1) if 8 < t < 24 else 0.0
    vib = 0.012*math.sin(t*47) if 34 < t < 50 else 0.0  # Moon strain vibration
    heli_pos = (0.0, h + vib, 0.0)
    ra = rotor_angle(t)
    speed = rotor_speed(t)
    blur = 0.16*seg(speed, 5, 9) if t < 50 else 0.16*(1-seg(t, 50, 56))
    # ---- ground (colour morphs Earth grass -> Moon regolith)
    ground_m = mat(lerp_col("#5d8a44", "#8a8a8e", m), .95, 0, "ground", bump_strength=.22)
    items.append(item(ct.displaced_disc(size=90, seg=48, amp=0.45, flat_r=15.0, seed=5),
                      ground_m, T(0, -0.02, -6), "ground"))
    if m < 0.98:  # helipad (Earth)
        pad_m = mat(lerp_col("#6b6f74", "#8a8a8e", m), .9, 0, "pad", bump_strength=.1)
        items.append(item(ct.cyl(3.4, 3.4, 0.07, 40), pad_m, T(0, 0.0, 0), "pad"))
        ring_m = mat("#f2c230", .7, 0, "pad_ring", alpha=1-m, alpha_mode="BLEND" if m > 0 else "OPAQUE")
        items.append(item(ct.cyl(3.05, 3.05, 0.085, 40), ring_m, T(0, 0.0, 0), "pad_ring"))
        items.append(item(ct.cyl(2.8, 2.8, 0.09, 40), pad_m, T(0, 0.0, 0), "pad_inner"))
    # ---- Earth scenery: palms + alpine + observer + gulls (sink/fade on morph)
    sink = -7.0*m
    if m < 0.99:
        for name, px, pz, sc, ry in [("PLT_001_Palm.glb", -4.6, -2.6, 0.85, 0.4),
                                     ("PLT_003_Palm.glb", 4.9, -3.2, 0.95, 2.2),
                                     ("PLT_001_Palm.glb", -6.4, 1.2, 0.7, 1.1),
                                     ("PLT_003_Palm.glb", 6.6, 0.6, 0.75, 3.4)]:
            items += glb_items(name, T(px, sink, pz) @ RY(ry) @ S(sc))
        items += glb_items("TER_002_Alpine.glb", T(-26, sink-1.5, -52) @ RY(0.5) @ S(0.34))
        items += glb_items("TER_002_Alpine.glb", T(30, sink-1.5, -58) @ RY(2.4) @ S(0.4))
        # observer human waving (Greet) at pad edge, Earth only
        if t < 26:
            items += glb_items("HUM_IND_001.glb",
                               T(3.1, sink, 2.6) @ RY(-2.2) @ S(0.95), clip="Greet", ct_=t)
        # gulls crossing during Earth flight
        if 2 < t < 24:
            for i, off in enumerate([0, 2.5]):
                gx = -11 + (t-2)*0.85 - off; gy = 6.2 + i*0.8 + 0.3*math.sin(t*1.3+i)
                if gx < 13:
                    items += glb_items("BRD_001_Gull.glb",
                                       T(gx, gy+sink, -7-i*2) @ RY(math.pi/2) @ S(0.8),
                                       clip="Flight", ct_=t*1.4+i)
    # ---- Moon scenery rises: hills, craters, rocks, stars, Earth in sky
    if m > 0.01:
        rise = (1-m)*-6.0
        for hx, hz, hr, hh in [(-13, -18, 9, 3.4), (14, -20, 11, 4.2), (0, -27, 13, 5.0)]:
            items.append(item(ct.sphere(1.0, 24, 14), mat("#76767a", .97, 0, "hill", bump_strength=.25),
                              T(hx, rise-0.4, hz) @ S(hr, hh, hr*0.7), "moon_hill"))
        for cx, cz, cr in CRATERS:
            if abs(cx) < 3.6 and abs(cz) < 3.6: continue
            items.append(item(ct.cyl(cr, cr*1.12, 0.16, 28), CRATER, T(cx, rise+0.02, cz), "crater"))
            for k in range(10):
                a = k/10*2*math.pi
                items.append(item(ct.sphere(cr*0.16, 10, 8), ROCK,
                                  T(cx+cr*math.cos(a), rise+0.1, cz+cr*math.sin(a)) @ S(1, 0.55, 1), "crater_rim"))
        for rx, rz, rs in ROCKS:
            if abs(rx) < 3.4 and abs(rz) < 3.4: continue
            items.append(item(ct.sphere(rs, 12, 9), ROCK,
                              T(rx, rise+rs*0.35, rz) @ RY(rx*3) @ S(1.25, 0.75, 1), "rock"))
        star_m = mat("#ffffff", .5, 0, "star", emissive="#ffffff",
                     emissive_strength=1.6*m)
        for sp in STAR_POS:
            items.append(item(ct.sphere(0.09, 8, 6), star_m, T(*sp), "star", cast_shadow=False))
        # Earth in black sky
        es = 1.55*m
        if es > 0.05:
            ec = np.array([-10.5, 12.5, -30.0])
            items.append(item(ct.sphere(1.0, 30, 22),
                              mat("#2a6fd4", .45, 0, "earth", emissive="#123a70",
                                  emissive_strength=.35),
                              T(*ec) @ S(es, es, es), "earth", cast_shadow=False))
            for la, lo, s in [(0.5, 0.4, .42), (-0.3, 1.1, .34), (0.9, 2.2, .3),
                              (-0.7, 2.9, .38), (0.15, 3.8, .3), (1.05, 4.6, .26)]:
                p = ec + es*np.array([math.cos(la)*math.sin(lo), math.sin(la),
                                      math.cos(la)*math.cos(lo)])
                items.append(item(ct.sphere(1.0, 14, 10),
                                  mat("#3f9e4d", .8, 0, "continent"),
                                  T(*p) @ S(es*s, es*s*0.55, es*s), "continent", cast_shadow=False))
            for la, lo, s in [(0.7, 1.6, .3), (-0.5, 0.2, .26), (0.3, 5.2, .3)]:
                p = ec + es*1.02*np.array([math.cos(la)*math.sin(lo), math.sin(la),
                                           math.cos(la)*math.cos(lo)])
                items.append(item(ct.sphere(1.0, 14, 10),
                                  mat("#ffffff", .9, 0, "cloud", alpha=.85, alpha_mode="BLEND"),
                                  T(*p) @ S(es*s, es*s*0.4, es*s*0.7), "cloud", cast_shadow=False))
    # ---- helicopter
    items += helicopter(t, heli_pos, yaw, pitch, roll, ra, ra*4.6, blur)
    rotor_y = h + 2.5
    # ---- Earth: air pushed DOWN through rotor + ground wash
    air_f = (1-m) * seg(t, 1.5, 4) * (1-seg(t, 23, 26))
    if air_f > 0.02:
        for i in range(110):
            s0, s1, s2, s3 = AIR_SEEDS[i]
            cyc = (t*0.55 + s0) % 1.0
            ang = s1*2*math.pi + t*0.7
            rad = 0.4 + 2.3*s2 + cyc*1.6
            y = rotor_y + 0.55 - cyc*(rotor_y+0.55)
            x = rad*math.cos(ang); z = rad*math.sin(ang) - 0.1
            sc = (0.028 + 0.05*cyc) * air_f
            items.append(item(ct.sphere(1.0, 10, 8), AIR_M,
                              T(x, max(y, 0.12), z) @ S(sc, sc*2.6, sc),
                              "air", cast_shadow=False))
        # blue down arrows through rotor disc (explain segments)
        if 8 <= t <= 24:
            af = seg(t, 8, 10)*(1-seg(t, 22, 24))
            if af > 0.02:
                for k in range(4):
                    a = k*math.pi/2 + 0.6
                    x, z = 1.9*math.cos(a), 1.9*math.sin(a)-0.1
                    items += arrow((x, rotor_y+0.85, z), (x*1.12, rotor_y-1.15, z*1.12),
                                   BLUE_AR, 0.055, 0.3)
        # dust wash outward on ground while low
        if h < 2.4:
            for i in range(40):
                s0, s1, s2, s3 = AIR_SEEDS[i]
                cyc = (t*0.8 + s1) % 1.0
                ang = s2*2*math.pi
                rad = 2.2 + cyc*3.4
                ws = 0.1+0.16*cyc
                items.append(item(ct.sphere(1.0, 9, 7), DUST_M,
                                  T(rad*math.cos(ang), 0.14+cyc*0.3, rad*math.sin(ang)) @ S(ws, ws*0.6, ws),
                                  "wash", cast_shadow=False))
    # ---- torque arc arrow (tail rotor segment)
    if 16 <= t <= 24:
        items += arc_arrow((0, 0, -0.1), 2.05, 2.6, 0.7, h+1.35, YELLOW, 0.055)
    # ---- Moon attempt: faint red X over down-arrow (no air to push)
    if 36 <= t <= 50:
        af = seg(t, 36, 38)*(1-seg(t, 48, 50))
        if af > 0.02:
            items += arrow((2.15, 3.6, 0.9), (2.15, 2.15, 0.9), BLUE_AR, 0.05, 0.28)
            for d in [(0.42, 0.42), (-0.42, 0.42)]:
                items.append(item(ct.tube((2.15-d[0], 2.85-d[1], 1.15),
                                          (2.15+d[0], 2.85+d[1], 1.15), 0.07, 10),
                                  RED_AR, name="red_x"))
            items.append(item(ct.tube((2.15-0.42, 2.85+0.42, 1.15),
                                      (2.15+0.42, 2.85-0.42, 1.15), 0.07, 10),
                              RED_AR, name="red_x2"))
        # barely-disturbed dust near skids (tiny, slow)
        for i in range(16):
            s0, s1, s2, s3 = AIR_SEEDS[i]
            ang = s1*2*math.pi; rad = 1.6 + s2*1.4
            items.append(item(ct.sphere(0.05, 8, 6), MOONDUST_M,
                              T(rad*math.cos(ang), 0.1+0.05*math.sin(t*0.8+i),
                                rad*math.sin(ang)), "moondust", cast_shadow=False))
    # ---- astronaut (Moon): watch, shrug, walk to heli
    if m > 0.75:
        shrug = seg(t, 42, 44)*(1-seg(t, 47, 49))
        if t < 50:
            apos = (3.0, 0.0, 2.4); ayaw = -0.7; walk = None
        else:
            f = seg(t, 50, 57)
            apos = (lerp(3.0, 1.75, f), 0.0, lerp(2.4, 1.55, f))
            ayaw = -0.7 - 0.5*f
            walk = (t-50)*3.4 if t < 57 else None
        items += astronaut(t, apos, ayaw, shrug=shrug, walk_phase=walk)
    # ---- camera keys
    keys = [
        (0,  (6.4, 2.6, 9.2), (0, 1.7, -0.4), 47, 11.5),
        (4,  (5.6, 2.4, 8.2), (0, 1.8, -0.4), 47, 10.2),
        (8,  (5.2, 3.4, 7.6), (0, 2.9, -0.4), 46, 9.4),
        (11, (4.4, 6.4, 3.4), (0, 4.3, -0.2), 44, 6.8),   # rotor macro
        (15, (3.8, 5.2, 5.4), (0, 4.1, -0.3), 45, 7.0),
        (18, (-6.2, 4.4, -8.2), (0, 3.5, -1.2), 46, 10.6),  # tail rotor rear
        (22, (-6.8, 3.9, -6.6), (0, 3.3, -0.8), 46, 10.0),
        (26, (6.8, 4.6, 8.6), (0, 2.6, -0.4), 47, 11.4),   # transition wide
        (32, (6.2, 3.0, 8.8), (0, 1.7, -0.4), 47, 10.8),   # Moon grounded
        (38, (5.0, 2.5, 7.4), (0.3, 1.8, -0.2), 46, 9.2),
        (44, (4.4, 2.3, 6.6), (0.6, 1.7, 0.2), 46, 8.2),   # astronaut shrug
        (50, (5.6, 2.8, 8.0), (0.3, 1.7, -0.2), 47, 9.8),
        (56, (6.6, 4.2, 9.6), (0, 1.9, -0.6), 47, 12.0),
        (60, (7.4, 5.6, 11.2), (-0.4, 2.2, -1.0), 46, 13.8),  # final wide, Earth sky
    ]
    cam = keys[-1][1:]
    for (t0, p0, g0, f0, d0), (t1, p1, g1, f1, d1) in zip(keys, keys[1:]):
        if t <= t1:
            f = smooth01((t-t0)/(t1-t0))
            cam = (tuple(np.array(p0)+(np.array(p1)-np.array(p0))*f),
                   tuple(np.array(g0)+(np.array(g1)-np.array(g0))*f),
                   f0+(f1-f0)*f, d0+(d1-d0)*f)
            break
    pos, tgt, fov, focus = cam
    env, _ = env_at(t)
    parts = ct.dust(t, n=36, center=(0, 2.0, 0), spread=(12, 4, 12)) if m < 0.5 else []
    return ct.Scene(test_id=1, title="Helicopter on the Moon", t=t, duration=60.0,
                    items=items, cam_pos=pos, cam_target=tgt, fov=fov,
                    env=env, post=ct.post(dof=True, focus=focus, aperture=9),
                    particles=parts, labels=[], arrows=[],
                    shadow_center=(0, 1.2, 0), shadow_size=2048, far=160.0)

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="preview")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=3600)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    from PIL import Image
    session = ct.RenderSession(1080, 1920, 1.0)
    if a.mode == "preview":
        os.makedirs(os.path.join(HERE, "previews"), exist_ok=True)
        for t in [2, 6, 12, 20, 28, 36, 45, 58]:
            img, stats = session.render_scene(scene(float(t)), overlay=False)
            p = os.path.join(HERE, "previews", f"heli_t{t:02d}.png")
            Image.fromarray(np.asarray(img, np.uint8)).save(p)
            print(p, f"{stats['wall_s']:.2f}s tris={stats['triangles']} items={stats['items']}", flush=True)
    elif a.mode == "render":
        d = os.path.join(HERE, "frames"); os.makedirs(d, exist_ok=True)
        walls = []; t0 = time.time()
        for fi in range(a.start, a.end):
            p = os.path.join(d, f"frame_{fi:06d}.jpg")
            if os.path.exists(p) and not a.force: continue
            img, stats = session.render_scene(scene(fi/FPS), overlay=False)
            walls.append(stats["wall_s"])
            Image.fromarray(np.asarray(img, np.uint8)).save(p, quality=92)
            if fi % 120 == 0:
                print(f"frame {fi}/{a.end} {stats['wall_s']:.2f}s mean={statistics.mean(walls):.2f} elapsed={(time.time()-t0)/60:.1f}min", flush=True)
                json.dump({"done_up_to": fi, "mean_s": statistics.mean(walls),
                           "elapsed_s": time.time()-t0, "rendered": len(walls)},
                          open(os.path.join(HERE, "render_manifest.json"), "w"), indent=1)
        print(f"segment done rendered={len(walls)} mean={statistics.mean(walls) if walls else 0:.3f} wall={time.time()-t0:.0f}s", flush=True)
    session.close()

if __name__ == "__main__":
    main()
