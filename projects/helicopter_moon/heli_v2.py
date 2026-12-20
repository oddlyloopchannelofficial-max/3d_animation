#!/usr/bin/env python3
"""Helicopter on the Moon v2 - 60s silent, user structure:
0-5 Earth liftoff | 5-10 Moon explosion HOOK (imagined, script clarifies)
10-25 Earth mechanism 360 orbit | 25-40 Moon reality: no air, grounded
40-50 split Earth vs Moon contrast | 50-60 Earth tick / Moon cross finale.
Science: real Moon outcome = no lift (near-vacuum), NOT explosion."""
import sys, os, math, json, time, statistics
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heli as H
import capability_tests as ct
from renderer_v3 import Item, Material, Environment, hex_color

T, RY, RX, RZ, S = ct.T, ct.RY, ct.RX, ct.RZ, ct.S
FPS = 60
mat, item = H.mat, H.item
smooth01, seg, lerp, lerp_col = H.smooth01, H.seg, H.lerp, H.lerp_col
RNG = np.random.default_rng(21)
AIR_SEEDS = RNG.uniform(0, 1, (120, 4))
SPARKS = RNG.uniform(0, 1, (90, 5))
DEBRIS = RNG.uniform(0, 1, (26, 5))
STAR_POS = []
for i in range(220):
    a = RNG.uniform(0, 2*math.pi); el = RNG.uniform(-0.5, 1.4); r = 55
    STAR_POS.append((r*math.cos(el)*math.cos(a), r*math.sin(el)+4, r*math.cos(el)*math.sin(a)-18))
ROCKS = [(RNG.uniform(-10, 10), RNG.uniform(-10, 4), RNG.uniform(0.12, 0.55)) for _ in range(30)]
CRATERS = [(-4.8, -3.6, 1.5), (5.0, -2.8, 1.1), (-3.4, 3.0, 0.8), (5.8, 2.0, 0.65)]

FIRE = mat("#ff7a1a", .5, 0, "fire", emissive="#ff5a00", emissive_strength=2.2, alpha=.92, alpha_mode="BLEND")
FIRE_CORE = mat("#ffd23e", .5, 0, "fire_core", emissive="#ffb400", emissive_strength=2.8, alpha=.95, alpha_mode="BLEND")
SMOKE = mat("#3a3a3e", .95, 0, "smoke", alpha=.42, alpha_mode="BLEND")
SPARK = mat("#ffc93e", .4, 0, "spark", emissive="#ff9a00", emissive_strength=2.4)
TICK = mat("#2ee66b", .35, 0, "tick", emissive="#12b84a", emissive_strength=1.5)
CROSS = mat("#ff3b30", .35, 0, "cross", emissive="#c81e12", emissive_strength=1.5)

def env_earth(exposure=0.95):
    e = Environment()
    e.sun_dir = np.array([0.5, 0.72, 0.6]); e.sun_dir /= np.linalg.norm(e.sun_dir)
    e.sun_color = tuple(np.array(hex_color("#fff0d0"))*2.7)
    e.fill_dir = np.array([-0.6, 0.35, 0.5]); e.fill_dir /= np.linalg.norm(e.fill_dir)
    e.fill_color = tuple(np.array(hex_color("#a8c8e8"))*0.45)
    e.sky_top = hex_color("#2e6db4"); e.sky_horizon = hex_color("#8fc0e4")
    e.sky_ambient = tuple(np.array(hex_color("#8fb4d8"))*0.55)
    e.ground_ambient = tuple(np.array(hex_color("#7a8a5e"))*0.5)
    e.fog_color = hex_color("#c4dcee"); e.fog_density = 0.010
    e.exposure = exposure; e.bloom_strength = 0.3; e.vignette = 0.3
    e.shadow_radius = 9.0; e.shadow_strength = 0.95
    return e

def env_moon(exposure=1.0):
    e = Environment()
    e.sun_dir = np.array([0.55, 0.62, 0.55]); e.sun_dir /= np.linalg.norm(e.sun_dir)
    e.sun_color = tuple(np.array(hex_color("#ffffff"))*3.15)
    e.fill_dir = np.array([-0.6, 0.35, 0.5]); e.fill_dir /= np.linalg.norm(e.fill_dir)
    e.fill_color = tuple(np.array(hex_color("#2a3040"))*0.5)
    e.sky_top = hex_color("#020308"); e.sky_horizon = hex_color("#0a0d14")
    e.sky_ambient = tuple(np.array(hex_color("#232833"))*0.6)
    e.ground_ambient = tuple(np.array(hex_color("#4c4c50"))*0.5)
    e.fog_color = hex_color("#05070c"); e.fog_density = 0.0015
    e.exposure = exposure; e.bloom_strength = 0.34; e.vignette = 0.34
    e.shadow_radius = 9.0; e.shadow_strength = 0.97
    return e

def earth_scenery(items, t, observer=True):
    items.append(item(ct.displaced_disc(size=90, seg=48, amp=0.45, flat_r=15.0, seed=5),
                      mat("#5d8a44", .95, 0, "ground", bump_strength=.22), T(0, -0.02, -6), "ground"))
    pad = mat("#6b6f74", .9, 0, "pad", bump_strength=.1)
    items.append(item(ct.cyl(3.4, 3.4, 0.07, 40), pad, T(0, 0, 0), "pad"))
    items.append(item(ct.cyl(3.05, 3.05, 0.085, 40), mat("#f2c230", .7, 0, "ring"), T(0, 0, 0), "ring"))
    items.append(item(ct.cyl(2.8, 2.8, 0.09, 40), pad, T(0, 0, 0), "pad_inner"))
    for name, px, pz, sc, ry in [("PLT_001_Palm.glb", -4.6, -2.6, 0.85, 0.4),
                                 ("PLT_003_Palm.glb", 4.9, -3.2, 0.95, 2.2),
                                 ("PLT_001_Palm.glb", -6.4, 1.2, 0.7, 1.1),
                                 ("PLT_003_Palm.glb", 6.6, 0.6, 0.75, 3.4)]:
        items += H.glb_items(name, T(px, 0, pz) @ RY(ry) @ S(sc))
    items += H.glb_items("TER_002_Alpine.glb", T(-26, -1.5, -52) @ RY(0.5) @ S(0.34))
    items += H.glb_items("TER_002_Alpine.glb", T(30, -1.5, -58) @ RY(2.4) @ S(0.4))
    if observer:
        items += H.glb_items("HUM_IND_001.glb", T(3.1, 0, 2.6) @ RY(-2.2) @ S(0.95),
                             clip="Greet", ct_=t)
    if 1 < t < 25:
        for i, off in enumerate([0, 2.5]):
            gx = -11 + (t % 12)*1.15 - off; gy = 6.4 + i*0.8 + 0.3*math.sin(t*1.3+i)
            if gx < 13:
                items += H.glb_items("BRD_001_Gull.glb",
                                     T(gx, gy, -7-i*2) @ RY(math.pi/2) @ S(0.8),
                                     clip="Flight", ct_=t*1.4+i)

def moon_scenery(items, earth_sky=True):
    items.append(item(ct.displaced_disc(size=90, seg=48, amp=0.5, flat_r=15.0, seed=9),
                      mat("#8a8a8e", .97, 0, "regolith", bump_strength=.25), T(0, -0.02, -6), "ground"))
    for hx, hz, hr, hh in [(-13, -18, 9, 3.4), (14, -20, 11, 4.2), (0, -27, 13, 5.0)]:
        items.append(item(ct.sphere(1.0, 24, 14), mat("#76767a", .97, 0, "hill", bump_strength=.25),
                          T(hx, -0.4, hz) @ S(hr, hh, hr*0.7), "moon_hill"))
    for cx, cz, cr in CRATERS:
        items.append(item(ct.cyl(cr, cr*1.12, 0.16, 28), H.CRATER, T(cx, 0.02, cz), "crater"))
        for k in range(10):
            a = k/10*2*math.pi
            items.append(item(ct.sphere(cr*0.16, 10, 8), H.ROCK,
                              T(cx+cr*math.cos(a), 0.1, cz+cr*math.sin(a)) @ S(1, 0.55, 1), "rim"))
    for rx, rz, rs in ROCKS:
        if abs(rx) < 3.6 and abs(rz) < 3.6: continue
        items.append(item(ct.sphere(rs, 12, 9), H.ROCK,
                          T(rx, rs*0.35, rz) @ RY(rx*3) @ S(1.25, 0.75, 1), "rock"))
    star_m = mat("#ffffff", .5, 0, "star", emissive="#ffffff", emissive_strength=1.6)
    for sp in STAR_POS:
        if sp[2] < -22:
            items.append(item(ct.sphere(0.09, 8, 6), star_m, T(*sp), "star", cast_shadow=False))
    if earth_sky:
        items += earth_planet(np.array([-10.5, 12.5, -30.0]), 1.55)

def earth_planet(ec, es):
    items = [item(ct.sphere(1.0, 36, 26),
                  mat("#2a6fd4", .42, 0, "earth", emissive="#123a70", emissive_strength=.4),
                  T(*ec) @ S(es, es, es), "earth", cast_shadow=False)]
    for la, lo, s in [(0.5, 0.4, .42), (-0.3, 1.1, .34), (0.9, 2.2, .3),
                      (-0.7, 2.9, .38), (0.15, 3.8, .3), (1.05, 4.6, .26), (-0.15, 5.4, .3)]:
        p = ec + es*0.99*np.array([math.cos(la)*math.sin(lo), math.sin(la),
                                   math.cos(la)*math.cos(lo)])
        items.append(item(ct.sphere(1.0, 16, 12), mat("#3f9e4d", .8, 0, "continent"),
                          T(*p) @ S(es*s, es*s*0.55, es*s), "continent", cast_shadow=False))
    for la, lo, s in [(0.7, 1.6, .3), (-0.5, 0.2, .26), (0.3, 5.2, .3), (0.1, 2.8, .24)]:
        p = ec + es*1.02*np.array([math.cos(la)*math.sin(lo), math.sin(la),
                                   math.cos(la)*math.cos(lo)])
        items.append(item(ct.sphere(1.0, 16, 12),
                          mat("#ffffff", .9, 0, "cloud", alpha=.85, alpha_mode="BLEND"),
                          T(*p) @ S(es*s, es*s*0.4, es*s*0.7), "cloud", cast_shadow=False))
    # polar cap
    items.append(item(ct.sphere(1.0, 20, 12), mat("#f4f8ff", .85, 0, "icecap"),
                      T(ec[0], ec[1]+es*0.92, ec[2]) @ S(es*0.42, es*0.2, es*0.42),
                      "icecap", cast_shadow=False))
    return items

def moon_planet(mc, ms):
    items = [item(ct.sphere(1.0, 36, 26),
                  mat("#9a9a9e", .95, 0, "moon", bump_strength=.35,
                      emissive="#2c2c30", emissive_strength=.25),
                  T(*mc) @ S(ms, ms, ms), "moon", cast_shadow=False)]
    crng = np.random.default_rng(5)
    for i in range(16):
        la = crng.uniform(-1.1, 1.1); lo = crng.uniform(-1.2, 1.2); s = crng.uniform(0.1, 0.3)
        p = mc + ms*0.99*np.array([math.cos(la)*math.sin(lo), math.sin(la),
                                   math.cos(la)*math.cos(lo)])
        items.append(item(ct.sphere(1.0, 14, 10), mat("#6e6e72", .98, 0, "mcrater"),
                          T(*p) @ S(ms*s, ms*s*0.35, ms*s), "mcrater", cast_shadow=False))
    return items

def air_particles(items, t, rotor_y, cx=0.0, strength=1.0, arrows=True):
    for i in range(110):
        s0, s1, s2, s3 = AIR_SEEDS[i]
        cyc = (t*0.55 + s0) % 1.0
        ang = s1*2*math.pi + t*0.7
        rad = 0.4 + 2.3*s2 + cyc*1.6
        y = rotor_y + 0.55 - cyc*(rotor_y+0.55)
        sc = (0.028 + 0.05*cyc) * strength
        items.append(item(ct.sphere(1.0, 10, 8), H.AIR_M,
                          T(cx + rad*math.cos(ang), max(y, 0.12), rad*math.sin(ang)-0.1)
                          @ S(sc, sc*2.6, sc), "air", cast_shadow=False))
    if arrows:
        for k in range(4):
            a = k*math.pi/2 + 0.6
            x, z = cx + 1.9*math.cos(a), 1.9*math.sin(a)-0.1
            items += H.arrow((x, rotor_y+0.85, z), (cx+(x-cx)*1.12, rotor_y-1.15, z*1.12),
                             H.BLUE_AR, 0.055, 0.3)

def dust_wash(items, t, cx=0.0):
    for i in range(40):
        s0, s1, s2, s3 = AIR_SEEDS[i]
        cyc = (t*0.8 + s1) % 1.0
        ang = s2*2*math.pi; rad = 2.2 + cyc*3.4; ws = 0.1+0.16*cyc
        items.append(item(ct.sphere(1.0, 9, 7), H.DUST_M,
                          T(cx+rad*math.cos(ang), 0.14+cyc*0.3, rad*math.sin(ang))
                          @ S(ws, ws*0.6, ws), "wash", cast_shadow=False))

def red_x_arrow(items, cx, cy=2.85, cz=0.9):
    items += H.arrow((cx, cy+0.75, cz), (cx, cy-0.7, cz), H.BLUE_AR, 0.05, 0.28)
    for d in [(0.42, 0.42), (-0.42, 0.42)]:
        items.append(item(ct.tube((cx-d[0], cy-d[1], cz+0.25),
                                  (cx+d[0], cy+d[1], cz+0.25), 0.07, 10),
                          H.RED_AR, name="red_x"))
    items.append(item(ct.tube((cx-0.42, cy+0.42, cz+0.25),
                              (cx+0.42, cy-0.42, cz+0.25), 0.07, 10),
                      H.RED_AR, name="red_x2"))

def make_scene(t, items, cam, tgt, fov, focus, env, dof=True):
    return ct.Scene(test_id=1, title="Helicopter Moon v2", t=t, duration=60.0,
                    items=items, cam_pos=cam, cam_target=tgt, fov=fov, env=env,
                    post=ct.post(dof=dof, focus=focus, aperture=9),
                    particles=[], labels=[], arrows=[],
                    shadow_center=(0, 1.2, 0), shadow_size=2048, far=180.0)

def scene(t):
    items = []
    # ---------- SEG 1: 0-5 Earth liftoff ----------
    if t < 5:
        earth_scenery(items, t)
        h = 2.6*seg(t, 2.0, 5.0)
        ra = t*4.5 + 2.2*t*t
        blur = 0.16*seg(t, 0.8, 2.2)
        items += H.helicopter(t, (0, h, 0), 0.5, 0.04*seg(t, 3, 5), 0.02*math.sin(t*1.2),
                              ra, ra*4.6, blur)
        if t > 1.2: air_particles(items, t, h+2.5, arrows=t > 3.2)
        if h < 2.2: dust_wash(items, t)
        f = smooth01(t/5)
        cam = (lerp(6.8, 5.4, f), lerp(2.2, 3.6, f), lerp(9.6, 8.0, f))
        tgt = (0, lerp(1.6, 3.4, f), -0.4)
        return make_scene(t, items, cam, tgt, 47, 11.0, env_earth())
    # ---------- SEG 2: 5-10 Moon explosion hook ----------
    if t < 10:
        lt = t - 5
        moon_scenery(items)
        boom_t = 2.2  # local explosion time (7.2s global)
        if lt < boom_t:
            vib = 0.02*seg(lt, 1.2, boom_t)*math.sin(t*55)
            ra = lt*3 + 3.2*lt*lt
            items += H.helicopter(t, (vib, abs(vib)*0.4, 0), 0.5, 0, vib*0.6,
                                  ra, ra*4.6, 0.16*seg(lt, 0.6, 1.6))
            # sparks of strain before boom
            if lt > 1.7:
                for i in range(14):
                    s = SPARKS[i]
                    a = s[0]*2*math.pi; r = 0.8+s[1]*1.6
                    items.append(item(ct.sphere(0.045, 8, 6), SPARK,
                                      T(r*math.cos(a), 2.1+s[2]*0.5, r*math.sin(a)-0.1),
                                      "pre_spark", cast_shadow=False))
            cam = (lerp(6.4, 5.2, smooth01(lt/boom_t)), 2.6, lerp(9.0, 7.6, smooth01(lt/boom_t)))
            return make_scene(t, items, cam, (0, 1.8, -0.4), 47, 10.5, env_moon())
        bt = lt - boom_t  # time since explosion
        # wreck: tilted fuselage sinking, blades detached flying
        fall = seg(bt, 0, 1.1)
        items += H.helicopter(t, (0.3*fall, 0.55*math.sin(min(bt*2.2, math.pi))*0.5 - 0.12*fall, 0),
                              0.5+0.35*fall, 0.28*fall, 0.5*fall,
                              8.0, 8.0, 0.0)
        # flying rotor blades
        for i in range(4):
            a = i*math.pi/2 + 0.7
            d = min(bt*7.5, 9.0)
            bx = math.cos(a)*d; bz = math.sin(a)*d - 0.1
            by = 2.5 + bt*3.2 - bt*bt*2.6
            if by > 0.15:
                items.append(item(ct.box(2.9, 0.045, 0.34), H.BLADE,
                                  T(bx, by, bz) @ RY(a + bt*9) @ RZ(bt*5), "fly_blade"))
        # fireball
        if bt < 1.5:
            fr = 1.0 + 3.6*seg(bt, 0, 0.55)
            fade = 1 - seg(bt, 0.8, 1.5)
            fm = mat("#ff7a1a", .5, 0, "fire", emissive="#ff5a00",
                     emissive_strength=2.2*fade+0.3, alpha=0.92*fade, alpha_mode="BLEND")
            cm = mat("#ffd23e", .5, 0, "fire_core", emissive="#ffb400",
                     emissive_strength=2.8*fade+0.3, alpha=0.95*fade, alpha_mode="BLEND")
            items.append(item(ct.sphere(1.0, 26, 18), fm,
                              T(0, 1.45+bt*0.7, 0) @ S(fr, fr*0.82, fr), "fireball",
                              cast_shadow=False))
            items.append(item(ct.sphere(1.0, 22, 16), cm,
                              T(0, 1.45+bt*0.7, 0) @ S(fr*0.55, fr*0.48, fr*0.55), "fire_core",
                              cast_shadow=False))
            for i in range(10):  # flame tongues
                s = SPARKS[i]; a = s[0]*2*math.pi
                items.append(item(ct.sphere(1.0, 12, 9), fm,
                                  T(math.cos(a)*fr*0.85, 1.7+bt*0.7+(s[1]-0.3)*fr*0.7,
                                    math.sin(a)*fr*0.85) @ S(fr*0.34, fr*0.3, fr*0.34),
                                  "flame", cast_shadow=False))
        # sparks ballistic
        for i in range(90):
            s = SPARKS[i]
            a = s[0]*2*math.pi; el = 0.25+s[1]*1.15; v = 4.5+s[2]*7.5
            x = math.cos(a)*math.cos(el)*v*bt
            z = math.sin(a)*math.cos(el)*v*bt
            y = 1.7 + math.sin(el)*v*bt - 2.6*bt*bt
            if y > 0.05 and bt < 2.6:
                items.append(item(ct.sphere(0.05, 8, 6), SPARK,
                                  T(x, y, z) @ S(1, 2.4, 1), "spark", cast_shadow=False))
        # debris chunks
        for i in range(26):
            s = DEBRIS[i]
            a = s[0]*2*math.pi; v = 2.5+s[1]*5.5
            x = math.cos(a)*v*bt; z = math.sin(a)*v*bt
            y = max(0.12, 1.6 + (2.5+s[2]*4)*bt - 3.0*bt*bt)
            sc = 0.1+s[3]*0.3
            items.append(item(ct.box(sc*1.6, sc*0.5, sc), H.DARK if i % 2 else H.ORANGE,
                              T(x, y, z) @ RY(bt*(3+s[4]*6)) @ RX(bt*4), "debris"))
        # smoke rising
        for i in range(16):
            s = SPARKS[i]
            age = bt - i*0.07
            if age > 0:
                r = 0.5+age*0.85
                items.append(item(ct.sphere(1.0, 14, 10), SMOKE,
                                  T((s[0]-0.5)*2.2, 2.2+age*1.55, (s[1]-0.5)*2.2)
                                  @ S(r, r*0.75, r), "smoke", cast_shadow=False))
        # shockwave ring
        if bt < 0.9:
            rr = 1.0 + bt*11
            items.append(item(ct.cyl(rr, rr, 0.07, 48),
                              mat("#d8d8dc", .9, 0, "shock", alpha=0.35*(1-bt/0.9),
                                  alpha_mode="BLEND"),
                              T(0, 0.16, 0), "shockwave", cast_shadow=False))
        shake = 0.34*math.exp(-bt*2.6)
        cam = (5.2 + shake*math.sin(t*47), 2.6 + shake*math.sin(t*53+1),
               7.6 + shake*math.cos(t*41))
        expo = 1.0 + 0.85*math.exp(-bt*4.5)
        return make_scene(t, items, cam, (0, 1.9, -0.2), 47, 9.5, env_moon(expo))
    # ---------- SEG 3: 10-25 Earth mechanism, 360 orbit ----------
    if t < 25:
        lt = t - 10
        earth_scenery(items, t)
        h = 2.4 + 0.14*math.sin(lt*1.2)
        # rotor speed ramp: fast -> slow-mo explain -> fast
        def spd(x):
            if x < 2: return lerp(9, 2.6, seg(x, 0, 2))
            if x < 10: return 2.6
            if x < 12.5: return lerp(2.6, 9, seg(x, 10, 12.5))
            return 9.0
        ra = sum(spd(i*0.05) for i in range(int(lt/0.05)))*0.05
        blur = 0.16*seg(spd(lt), 5, 9)
        yaw = 0.5 + 0.14*math.sin(lt*2.0)*math.exp(-lt/4)
        items += H.helicopter(t, (0, h, 0), yaw, 0.03, 0.025*math.sin(t*1.1),
                              ra, ra*4.6, blur)
        air_particles(items, t, h+2.5, arrows=True)
        if 5 < lt < 11:  # torque arc while camera at rear half
            items += H.arc_arrow((0, 0, -0.1), 2.05, 2.6, 0.7, h+1.35, H.YELLOW, 0.055)
        # full 360 orbit, ease in/out, height wave
        f = smooth01(lt/15)
        ang = 0.65 + f*2*math.pi
        rad = 9.2 - 1.1*math.sin(f*math.pi)
        cam = (rad*math.sin(ang), 3.4 + 2.6*math.sin(f*math.pi*1.15), rad*math.cos(ang))
        tgt = (0, h+1.5, -0.3)
        return make_scene(t, items, cam, tgt, 46, rad, env_earth())
    # ---------- SEG 4: 25-40 Moon reality ----------
    if t < 40:
        lt = t - 25
        moon_scenery(items)
        vib = 0.012*math.sin(t*47)*seg(lt, 2, 4)*(1-seg(lt, 12.5, 14.5))
        def spd(x):
            if x < 2: return lerp(1.5, 13, seg(x, 0, 2))
            if x < 12.5: return 13.0
            return lerp(13, 2.5, seg(x, 12.5, 15))
        ra = sum(spd(i*0.05) for i in range(int(lt/0.05)))*0.05
        blur = 0.16*seg(spd(lt), 5, 11)
        items += H.helicopter(t, (vib, abs(vib)*0.3, 0), 0.5, 0, vib*0.5,
                              ra, ra*4.6, blur)
        # barely disturbed dust
        for i in range(16):
            s = AIR_SEEDS[i]; ang = s[1]*2*math.pi; rad = 1.6+s[2]*1.4
            items.append(item(ct.sphere(0.05, 8, 6), H.MOONDUST_M,
                              T(rad*math.cos(ang), 0.1+0.05*math.sin(t*0.8+i),
                                rad*math.sin(ang)), "moondust", cast_shadow=False))
        if lt > 4: red_x_arrow(items, 2.35)
        shrug = seg(lt, 8, 9.5)*(1-seg(lt, 12, 13.5))
        items += H.astronaut(t, (3.0, 0, 2.4), -0.7, shrug=shrug)
        f = smooth01(lt/15)
        ang = 0.62 - 0.34*f
        rad = lerp(10.4, 8.2, f)
        cam = (rad*math.sin(ang), lerp(3.4, 2.5, f), rad*math.cos(ang))
        return make_scene(t, items, cam, (0.4, 1.8, -0.2), 46, rad, env_moon())
    # ---------- SEG 5: 40-50 split contrast ----------
    if t < 50:
        lt = t - 40
        # backdrop halves
        items.append(item(ct.box(26, 17, 0.4), mat("#3d7fc4", .95, 0, "sky_l",
                          emissive="#1d4a78", emissive_strength=.5),
                          T(-13, 6.5, -15), "backdrop_l", cast_shadow=False))
        items.append(item(ct.box(26, 17, 0.4), mat("#05070d", .95, 0, "sky_r"),
                          T(13, 6.5, -15), "backdrop_r", cast_shadow=False))
        items.append(item(ct.box(0.14, 17, 0.5), mat("#f5f5f5", .6, 0, "divider",
                          emissive="#ffffff", emissive_strength=.7),
                          T(0, 6.5, -14.8), "divider", cast_shadow=False))
        # ground halves
        items.append(item(ct.box(26, 0.14, 30), mat("#5d8a44", .95, 0, "g_l", bump_strength=.2),
                          T(-13, -0.07, -2), "ground_l"))
        items.append(item(ct.box(26, 0.14, 30), mat("#8a8a8e", .97, 0, "g_r", bump_strength=.25),
                          T(13, -0.07, -2), "ground_r"))
        for px, pz in [(-7.6, -3.4), (-8.6, 0.8)]:
            items += H.glb_items("PLT_001_Palm.glb", T(px, 0, pz) @ RY(0.6) @ S(0.8))
        star_m = mat("#ffffff", .5, 0, "star", emissive="#ffffff", emissive_strength=1.6)
        for sp in STAR_POS:
            if sp[0] > 2 and sp[2] < -22:
                items.append(item(ct.sphere(0.09, 8, 6), star_m, T(*sp), "star", cast_shadow=False))
        for rx, rz, rs in ROCKS[:14]:
            items.append(item(ct.sphere(rs, 12, 9), H.ROCK,
                              T(6.5+abs(rx)*0.55, rs*0.35, rz) @ S(1.25, 0.75, 1), "rock"))
        # Earth heli hovering left, Moon heli grounded right
        h = 2.0 + 0.13*math.sin(lt*1.3)
        items += H.helicopter(t, (-2.75, h, 0), 0.45, 0.03, 0.02*math.sin(t),
                              lt*9, lt*41, 0.16)
        air_particles(items, t, h+2.5, cx=-2.75, arrows=True)
        vib = 0.012*math.sin(t*47)
        items += H.helicopter(t, (2.75+vib, 0, 0), 0.45, 0, 0,
                              lt*13, lt*60, 0.16)
        red_x_arrow(items, 2.75+2.1)
        items += H.astronaut(t, (5.5, 0, 2.2), -0.8,
                             shrug=seg(lt, 4, 5.5)*(1-seg(lt, 8, 9.5)))
        f = smooth01(lt/10)
        cam = (lerp(-1.6, 1.6, f), lerp(3.8, 3.2, f), lerp(20.5, 18.5, f))
        e = env_earth(); e.fog_density = 0.004
        return make_scene(t, items, cam, (0, 2.2, -0.3), 48, 18.0, e)
    # ---------- SEG 6: 50-60 Earth tick / Moon cross ----------
    lt = t - 50
    items.append(item(ct.box(150, 95, 0.5), mat("#02040a", .98, 0, "space_bg",
                      emissive="#010206", emissive_strength=.4),
                      T(0, 6, -48), "space_bg", cast_shadow=False))
    star_m = mat("#ffffff", .5, 0, "star", emissive="#ffffff", emissive_strength=1.7)
    for sp in STAR_POS:
        if sp[2] < -22:
            items.append(item(ct.sphere(0.1, 8, 6), star_m, T(*sp), "star", cast_shadow=False))
    ec = np.array([-2.55, 2.9, -16.0]); mc = np.array([2.7, 2.7, -16.5])
    drift = 0.35*math.sin(lt*0.35)
    items += earth_planet(ec + np.array([0, 0.12*math.sin(lt*0.5), 0]), 1.95)
    items += moon_planet(mc + np.array([0, 0.1*math.cos(lt*0.45), 0]), 1.55)
    # tick pop-in with bounce
    def pop(x):
        if x <= 0: return 0.0
        if x >= 1: return 1.0
        return 1 + 2.2*(x-1)**3 + 1.2*(x-1)**2  # ease-out-back-ish
    ts = pop(seg(lt, 2.0, 2.9))
    if ts > 0.01:
        cx, cy, cz = -2.55, 5.95, -14.5
        p0 = (cx-0.95*ts, cy-0.1*ts, cz); p1 = (cx-0.28*ts, cy-0.85*ts, cz)
        p2 = (cx+1.05*ts, cy+0.95*ts, cz)
        items.append(item(ct.tube(p0, p1, 0.21*ts, 14), TICK, name="tick1", cast_shadow=False))
        items.append(item(ct.tube(p1, p2, 0.21*ts, 14), TICK, name="tick2", cast_shadow=False))
        for p in (p0, p1, p2):
            items.append(item(ct.sphere(0.21*ts, 14, 10), TICK, T(*p), "tick_joint",
                              cast_shadow=False))
    cs = pop(seg(lt, 4.2, 5.1))
    if cs > 0.01:
        cx, cy, cz = 2.7, 5.35, -15.0; d = 0.75*cs
        items.append(item(ct.tube((cx-d, cy-d, cz), (cx+d, cy+d, cz), 0.2*cs, 14),
                          CROSS, name="cross1", cast_shadow=False))
        items.append(item(ct.tube((cx-d, cy+d, cz), (cx+d, cy-d, cz), 0.2*cs, 14),
                          CROSS, name="cross2", cast_shadow=False))
        for p in [(cx-d, cy-d, cz), (cx+d, cy+d, cz), (cx-d, cy+d, cz), (cx+d, cy-d, cz)]:
            items.append(item(ct.sphere(0.2*cs, 14, 10), CROSS, T(*p), "cross_joint",
                              cast_shadow=False))
    f = smooth01(lt/10)
    cam = (drift, lerp(4.1, 4.5, f), lerp(7.5, 5.2, f))
    e = env_moon(1.02); e.fog_density = 0.0
    e.sky_top = hex_color("#010204"); e.sky_horizon = hex_color("#010204")
    e.ground_ambient = (0.0, 0.0, 0.0)
    e.sky_ambient = (0.05, 0.06, 0.09)

    return make_scene(t, items, cam, (0.1, 3.8, -16), 47, 20.0, e, dof=False)

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="preview")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=3600)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--times", default="")
    a = ap.parse_args()
    from PIL import Image
    session = ct.RenderSession(1080, 1920, 1.0)
    if a.mode == "preview":
        os.makedirs(os.path.join(HERE, "previews_v2"), exist_ok=True)
        times = [float(x) for x in a.times.split(",")] if a.times else \
            [2.5, 4.5, 6.5, 7.4, 8.5, 12, 17, 22, 30, 36, 45, 55, 58.5]
        for t in times:
            img, stats = session.render_scene(scene(float(t)), overlay=False)
            p = os.path.join(HERE, "previews_v2", f"v2_t{t:05.1f}.png")
            Image.fromarray(np.asarray(img, np.uint8)).save(p)
            print(p, f"{stats['wall_s']:.2f}s tris={stats['triangles']} items={stats['items']}", flush=True)
    elif a.mode == "render":
        d = os.path.join(HERE, "frames_v2"); os.makedirs(d, exist_ok=True)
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
                          open(os.path.join(HERE, "render_manifest_v2.json"), "w"), indent=1)
        print(f"segment done rendered={len(walls)} mean={statistics.mean(walls) if walls else 0:.3f} wall={time.time()-t0:.0f}s", flush=True)
    session.close()

if __name__ == "__main__":
    main()
