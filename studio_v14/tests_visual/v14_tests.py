#!/usr/bin/env python3
"""V14 visual improvements + TEST01-18. Imports V12 renderer/modules read-only;
all new code/output under studio_v14. Silent, no text except TEST17 labels."""
import sys, os, math, json, time, subprocess, statistics
import numpy as np
V12 = os.path.expanduser("~/workspace/3d_animation/studio_v12")
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ["renderer","asset_import","quality_control","character","clothing",
          "environment","architecture","materials","animals"]:
    p = os.path.join(V12, d)
    if p not in sys.path: sys.path.insert(0, p)
import capability_tests as ct
import environment_v4 as env4
import architecture_v4 as arch4
import ice_water_v4 as ice4
import glb_loader_v3 as glb
import camel_v4
from renderer_v3 import Item, Material, InstancedItem

T, RY, RX, RZ, S = ct.T, ct.RY, ct.RX, ct.RZ, ct.S
FPS = 60
# V14 human spec tweak: low cap instead of tall turban (chef-like in V12),
# darker short beard, earthy robe. Applied before first character build.
ct._CHAR_SPECS[("human1","robe")].update(headwear="cap", beard="short",
    beard_color=(96,70,50), headwear_color=(150,128,96))
ct._CHAR_SPECS[("human1","tunic")].update(headwear="cap", beard="short",
    beard_color=(96,70,50), headwear_color=(150,128,96))

def mat(color, rough=0.9, name="m", **kw):
    return Material(color=color, roughness=rough, name=name, **kw)
def item(mesh, material, matrix=None, name="it", **kw):
    return Item(mesh, material, np.eye(4) if matrix is None else matrix,
                name=name, **kw)
def ell(rx, ry, rz, material, matrix, name="ell"):
    return item(ct.sphere(1.0, 20, 14), material,
                np.asarray(matrix,float) @ S(rx, ry, rz), name)
def ground_simple(r=60):
    return [item(ct.displaced_disc(size=r*2, seg=48, amp=1.6, flat_r=14),
                 ct.mat_sand(), T(0,0,-6), "ground")]
def scene(tid, t, items, cam, dur=3.0, env=None, post_=None, labels=None,
          arrows=None, shadow_center=(0,1,0), far=320.0):
    pos, tgt, fov, focus = cam
    sc = ct.Scene(test_id=1, title=f"V14 TEST{tid:02d}", t=t, duration=dur,
        items=items, cam_pos=pos, cam_target=tgt, fov=fov,
        env=env or ct.desert_env(shadow_radius=18),
        post=post_ or ct.post(dof=True, focus=focus, aperture=9),
        labels=labels or [], arrows=arrows or [],
        shadow_center=shadow_center, far=far)
    return sc
def camkey(t, keys): return ct.keyframe(t, keys)

# ---------------------------------------------------------------- builders
def b01(t):  # portrait
    items = ground_simple()
    items += arch4.yakhchal_v4(center=(0,0,-13))
    h, j, _ = ct.human_items("human1","Observe",t,T(0,0,0),"robe")
    items += h
    h2, _, _ = ct.human_items("human2","Observe",t,T(1.6,0,-2.2)@RY(-0.3),"tunic")
    items += h2
    cam = camkey(t, [(0,(0.55,1.62,2.05),(0,1.42,0),42,2.1),
                     (3,(-0.45,1.56,1.75),(0,1.42,0),42,1.8)])
    return scene(1,t,items,cam)
def b02(t):  # walk -> run -> turn -> sit/stand poses
    items = ground_simple()
    items += env4.palm_tree(height=8.5, lean=0.12, seed=39, matrix=T(-4.5,0,-5)@RY(0.7))
    if t < 1.2:
        x = -2.2 + 1.55*t; preset, amt, clip, yaw = "walk_cycle",1.0,"Observe",math.pi/2
        pos=(x,0,0)
    elif t < 2.1:
        x = -0.34 + 2.6*(t-1.2); preset, amt, clip, yaw = "run_cycle",1.0,"Observe",math.pi/2
        pos=(x,0,0)
    elif t < 2.55:
        preset, amt, clip = "turn", (t-2.1)/0.45, "Observe"; yaw=math.pi/2; pos=(2.0,0,0)
    else:
        preset, amt, clip, yaw, pos = "sit", min(1,(t-2.55)/0.45), "Observe", 0.4, (2.0,0,0)
        items.append(item(ct.box(0.9,0.45,0.5), ct.mat_stone(), T(2.0,0.225,-0.28),"bench"))
    h,j,_ = ct.human_items("human1",clip,t,T(*pos)@RY(yaw),"tunic",
                           preset=preset, preset_amount=amt)
    items += h
    cam = camkey(t, [(0,(-2.0,1.7,5.6),(-1.6,1.0,0),46,5.8),(1.5,(0.6,1.7,5.6),(0.2,1.0,0),46,5.8),(3,(2.9,1.6,4.8),(2.0,0.9,0),46,5.0)])
    return scene(2,t,items,cam)
def b03(t):  # lift / carry with IK block
    items = ground_simple()
    items += arch4.yakhchal_v4(center=(-6,0,-14))
    if t < 1.0:
        amt = ct.seg(t,0.15,0.95)
        h,j,_ = ct.human_items("human1","Observe",t,T(0,0,0)@RY(0.5),"tunic",
                               preset="bend", preset_amount=amt)
        items += h
        items += ct.place(ice4.ice_block_v4(0.54,0.40,0.40,seed=4),
                          T(0.22,0.20,0.42)@RY(0.5))
    else:
        x = 1.15*(t-1.0)
        h,j,_ = ct.human_items("human1","Walk",t,T(x,0,0.4*(t-1))@RY(math.pi/2-0.35),
                               "tunic", carry=dict(block_w=0.54,block_h=0.40,block_d=0.40))
        items += h
        if j.get("block_matrix") is not None:
            items += ct.place(ice4.ice_block_v4(0.54,0.40,0.40,seed=4), j["block_matrix"])
    cam = camkey(t, [(0,(2.6,1.8,4.6),(0,0.9,0),46,5.2),(3,(4.2,1.9,5.0),(1.4,1.0,0.4),46,5.5)])
    return scene(3,t,items,cam)
def b04(t):  # clothing bend/walk, robe vs tunic
    items = ground_simple()
    amt = math.sin(min(t/1.6,1)*math.pi) if t<1.6 else 0
    for kind,gar,x,yaw in [("human1","robe",-1.1,0.25),("human2","tunic",1.1,-0.25)]:
        if t < 1.6:
            h,_,_ = ct.human_items(kind,"Observe",t,T(x,0,0)@RY(yaw),gar,
                                   preset="bend",preset_amount=amt)
        else:
            z = 1.5*(t-1.6)
            h,_,_ = ct.human_items(kind,"Walk",t,T(x*0.8,0,z)@RY(0),gar)
        items += h
    cam = camkey(t, [(0,(0,1.7,6.2),(0,1.0,0),46,6.2),(3,(0.6,1.6,6.8),(0,1.0,1.2),46,5.6)])
    return scene(4,t,items,cam)

_CAMEL=None
def camel_items(t, matrix):
    global _CAMEL
    if _CAMEL is None: _CAMEL=camel_v4.load_camel()
    items,info=camel_v4.camel_items(_CAMEL,t=t,matrix=matrix,gait="pace",overlay=1,saddle=False)
    return items

def b05(t):
    items = ground_simple()
    items += env4.mountain_range(seed=8)
    x = -1.6 + 0.59*t
    items += camel_items(t, T(x,0,0)@RY(math.pi/2))
    # load on back beside hump (V12 matka hung under belly)
    h,_,_ = ct.human_items("human1","Walk",t,T(x+2.0,0,0.9)@RY(math.pi/2),"tunic")
    items += h
    cam = camkey(t, [(0,(-1.0,2.0,7.5),(0,1.5,0),46,8),(3,(1.8,2.1,7.0),(0.8,1.5,0),46,7.5)])
    return scene(5,t,items,cam)

_ANIM = {}
def anim_items(key, path, clip, t, matrix):
    if key not in _ANIM: _ANIM[key] = glb.load_glb_v3(path)
    a=_ANIM[key]
    cols={"dog":"#b98d5f","bird":"#5a4a3a"}
    mats={}
    for n,m in a.materials_by_name.items():
        mm=m.copy(); mm.texture=None; mm.normal_texture=None; mm.bump_texture=None
        mm.color=ct.hex_color(cols.get(key,"#999999")); mm.roughness=0.92; mats[n]=mm
    its,_ = a.pose_items(clip, t, matrix, materials_by_name=mats)
    return its
DOG = os.path.expanduser("~/workspace/3d_animation/production_system_v6/animals/assets/afk_dog.glb")
BIRD = os.path.expanduser("~/workspace/3d_animation/production_system_v6/animals2/assets/afk_bird.glb")
def b06(t):  # dog walk->trot (CC BY Labrador, scale 0.27 measured)
    items = ground_simple()
    items += env4.vegetation_scatter(grass_count=90, shrub_count=18, radius=16, seed=20)
    clip = "Walk" if t<1.5 else "Trot"
    x = -2.6 + (1.1*t if t<1.5 else 1.65+1.9*(t-1.5))
    items += anim_items("dog",DOG,clip,t,T(x,0.02,0)@RY(math.pi/2)@S(0.27))
    h,_,_ = ct.human_items("human1","Walk",t,T(x-1.3,0,1.0)@RY(math.pi/2),"tunic")
    items += h
    cam = camkey(t, [(0,(-1.6,1.3,5.6),(-0.8,0.6,0),46,6),(3,(2.4,1.4,5.4),(1.2,0.6,0),46,5.8)])
    return scene(6,t,items,cam)
def b07(t):  # bird flight
    items = ground_simple()
    items += env4.palm_tree(height=9,lean=0.14,seed=41,matrix=T(-5,0,-6)@RY(1.2))
    items += env4.palm_tree(height=7.5,lean=0.1,seed=43,matrix=T(6,0,-9)@RY(2.6))
    items += env4.mountain_range(seed=11)
    x = -4.5 + 3.0*t; y = 2.6 + 0.9*math.sin(t*1.4) + 0.35*t; z = -1.5+0.8*math.sin(t*0.9)
    items += anim_items("bird",BIRD,"Flap",t,T(x,y,z)@RY(math.pi/2)@S(0.55))
    cam = camkey(t, [(0,(-2.5,3.2,7.5),(-2,3.0,-1),46,8),(3,(3.0,4.2,7.5),(2.5,3.8,-1),46,8)])
    return scene(7,t,items,cam)
def b08(t):  # procedural fish swim (no fish GLB in library)
    items = []
    sand = mat("#7d8b74",1.0,"seabed")
    items.append(item(ct.displaced_disc(size=60,seg=40,amp=0.7,flat_r=6),sand,T(0,-1.6,-4),"seabed"))
    rock = mat("#5d6a63",0.95,"rock")
    for i,(x,z,s) in enumerate([(-3,-3,0.8),(2.5,-4,1.1),(0,-6,1.4),(-1.5,1.5,0.5)]):
        items.append(ell(s,s*0.55,s*0.8,rock,T(x,-1.45,z),"rock"))
    weed = mat("#2e6b46",0.9,"weed")
    for i in range(14):
        x=-4+ (i*0.63)%8; z=-3.5+ (i%4)*0.9
        sway=0.12*math.sin(t*2+i)
        items.append(item(ct.tube((x,-1.6,z),(x+sway,-0.2+0.15*math.sin(i),z),0.035,6),weed,name="weed"))
    for fi,(off,sc,col) in enumerate([(0,1.0,"#a86a44"),(-1.6,0.7,"#5d7d8c"),(-2.6,0.55,"#9c8a54")]):
        x = -3.2 + 2.1*t + off; y = 0.25+0.25*math.sin(t*2.2+fi*1.7); z=-0.6*fi
        body = mat(col,0.55,f"fish{fi}")
        wag = 0.35*math.sin(t*7+fi)
        loc=[ell(0.62*sc,0.30*sc,0.16*sc,body,T(0,0,0),"fish_body"),
             ell(0.30*sc,0.22*sc,0.13*sc,body,T(0.55*sc,0.02,0),"fish_head"),
             ell(0.30*sc,0.34*sc,0.035*sc,body,T(-0.78*sc,0,0)@RY(wag),"fish_tail"),
             ell(0.26*sc,0.16*sc,0.03*sc,body,T(-0.08,0.30*sc,0)@RZ(-0.35),"dorsal")]
        for sx in (-1,1):
            loc.append(ell(0.045*sc,0.045*sc,0.03*sc,mat("#14181c",0.4,"eye"),
                           T(0.68*sc,0.09*sc,sx*0.12*sc),"fish_eye"))
            loc.append(item(ct.cone(0.13*sc,0.30*sc,8),body,
                            T(0.15*sc,-0.12*sc,sx*0.16*sc)@RX(sx*1.1)@S(1,1,0.3),"fin"))
        items += ct.place(loc, T(x,y,z)@RY(-0.08*math.cos(t*7+fi)))
    bub = mat("#cfe8f2",0.2,"bubble",alpha=0.45)
    for i in range(22):
        x=-3.5+(i*0.37)%7; y=-1.3+((t*0.55+i*0.23)%2.6); z=-2+(i%5)*0.7
        items.append(ell(0.035,0.035,0.035,bub,T(x,y,z),"bubble"))
    env = ct.desert_env(fog=0.045)
    env.sky_top=tuple(np.array(ct.hex_color("#0d4a66"))*1.1)
    env.sky_horizon=tuple(np.array(ct.hex_color("#3d8aa8")))
    env.fog_color=tuple(np.array(ct.hex_color("#2c6d8a")))
    env.sun_color=tuple(np.array(ct.hex_color("#bfe6f2"))*1.6)
    cam = camkey(t, [(0,(-1.5,0.7,6.0),(-1,0.1,0),46,6.5),(3,(2.0,0.8,6.0),(1.4,0.2,0),46,6.5)])
    return scene(8,t,items,cam,env=env)
def b09(t):  # architecture small-brick adobe
    items = env4.desert_environment(palms=True, path=True)
    items += arch4.yakhchal_v4(center=(0,0,-9))
    items += ct.glb_static("windcatcher", T(11,0,-13)@RY(-0.4)@S(0.85))
    h,_,_ = ct.human_items("human1","Walk",t,T(-2+0.9*t,0,-1.5)@RY(math.pi/2),"robe")
    items += h
    cam = camkey(t, [(0,(9,4.5,10),(0,3.2,-8),47,20),(3,(6.5,3.2,6.5),(0,3.0,-8),47,15)])
    return scene(9,t,items,cam,shadow_center=(0,2,-6))
def b10(t):  # desert environment (priority fix)
    items = env4.desert_environment(palms=True, path=True)
    items += arch4.yakhchal_v4(center=(0,0,-10))
    h,_,_ = ct.human_items("human1","Walk",t,T(-3+1.2*t,0,2.5)@RY(math.pi/2),"tunic")
    items += h
    items += camel_items(t, T(4.5-0.59*t,0,-3.5)@RY(-math.pi/2))
    cam = camkey(t, [(0,(-10,5.5,15),(0,2.5,-6),48,26),(3,(7,4.0,13),(0,2.8,-7),48,22)])
    return scene(10,t,items,cam,shadow_center=(0,2,-4))
def b11(t):  # mountains + vegetation
    items = [env4.terrain(seed=15, amp=3.2)]
    items += env4.mountain_range(seed=15, snowline=0.72)
    items += env4.vegetation_scatter(grass_count=260, shrub_count=70, radius=26, seed=31)
    items += env4.rock_scatter(count=90, radius=26, seed=33)
    for (x,z,h,lean,yaw) in [(-7,-4,8.5,0.13,0.5),(8,-7,9.5,0.1,2.2),(-12,3,7.5,0.16,1.4)]:
        items += env4.palm_tree(height=h,lean=lean,seed=51,matrix=T(x,0,z)@RY(yaw))
    cam = camkey(t, [(0,(-9,4.2,14),(0,4,-18),48,30),(3,(8,5.5,12),(0,5,-20),48,30)])
    return scene(11,t,items,cam,shadow_center=(0,2,-6))
def b12(t):  # ice/water macro, irregular block
    items = ground_simple()
    items.append(item(ct.box(7.5,0.55,3.4), ct.mat_brick(rep=(30,4)), T(0,0.28,-1.2),"basin_wall"))
    items += ct.place(ice4.basin_ice_water(w=7.0,d=2.9,sheet_frac=0.15+0.55*ct.seg(t,0,3),
                                           time_s=t, water_y=0.58), T(0,0,-1.2))
    items += ct.place(ice4.ice_block_v4(0.85,0.62,0.62,seed=7),
                      T(-0.7,0.62,1.55)@RY(0.45+0.08*t))
    items += ct.place(ice4.ice_block_v4(0.5,0.38,0.4,seed=12), T(1.2,0.50,1.7)@RY(-0.3))
    cam = camkey(t, [(0,(3.0,2.0,5.2),(-0.2,0.7,0.2),44,5.6),
                     (3,(2.0,1.6,4.2),(-0.4,0.7,0.6),44,4.4)])
    return scene(12,t,items,cam)
LIGHT_PRESETS = ["day","sunrise","sunset","night","indoor","macro","underground"]
def light_env(name):
    e = ct.desert_env(shadow_radius=16)
    def C(h,k=1.0): return tuple(np.array(ct.hex_color(h))*k)
    if name=="sunrise": e.sun_dir=np.array([0.85,0.22,0.45]); e.sun_color=C("#ffb37a",2.0); e.sky_horizon=C("#f2c9a0"); e.fog_color=C("#e8cdb2"); e.exposure=0.78
    elif name=="sunset": e.sun_dir=np.array([-0.85,0.18,0.4]); e.sun_color=C("#ff8f5a",1.9); e.sky_top=C("#3a4a7d",1.1); e.sky_horizon=C("#f0a878"); e.fog_color=C("#dcae92"); e.exposure=0.76
    elif name=="night": e.sun_dir=np.array([0.4,0.8,0.3]); e.sun_color=C("#9db8e8",0.55); e.sky_top=C("#0a1428",1.2); e.sky_horizon=C("#24344f"); e.fog_color=C("#1c2a42"); e.sky_ambient=C("#5a74a8",0.30); e.exposure=0.85
    elif name=="indoor": e.sun_dir=np.array([0.3,0.9,0.35]); e.sun_color=C("#ffe6c4",1.5); e.sky_top=C("#6b5a48"); e.sky_horizon=C("#8a7660"); e.fog_density=0.001; e.exposure=0.82
    elif name=="macro": e.sun_dir=np.array([0.6,0.55,0.65]); e.sun_color=C("#fff0d8",2.4); e.exposure=0.84
    elif name=="underground": e.sun_dir=np.array([0.2,0.95,0.2]); e.sun_color=C("#ffd9a0",0.9); e.sky_top=C("#14100c"); e.sky_horizon=C("#241c14"); e.fog_color=C("#1a140e"); e.fog_density=0.02; e.sky_ambient=C("#6a5a44",0.22); e.exposure=0.9
    e.sun_dir = e.sun_dir/np.linalg.norm(e.sun_dir)
    return e
def b13(t):  # lighting presets sliced over time (7 x ~0.43s)
    idx = min(int(t/3.0*len(LIGHT_PRESETS)), len(LIGHT_PRESETS)-1)
    name = LIGHT_PRESETS[idx]
    items = ground_simple()
    items += arch4.yakhchal_v4(center=(0,0,-12))
    h,_,_ = ct.human_items("human1","Observe",1.0,T(-1.4,0,0)@RY(0.4),"robe")
    items += h
    items += ct.place(ice4.ice_block_v4(0.6,0.45,0.45,seed=3), T(0.6,0.55,0.6)@RY(0.5))
    items.append(item(ct.box(1.0,0.32,0.8), ct.mat_stone(), T(0.6,0.16,0.6),"plinth"))
    if name in ("indoor","underground"):
        wall = arch4.adobe_material(seed=9) if name=="indoor" else arch4.stone_material()
        items.append(item(ct.box(14,7,0.5), wall, T(0,3.5,-5.5),"back_wall"))
        items.append(item(ct.box(0.5,7,12), wall, T(-6,3.5,0),"side_wall"))
    cam = (3.4,2.1,6.4,0,0)  # placeholder replaced below
    return scene(13,t,items,((3.4,2.1,6.4),(-0.3,1.3,-1),46,7),env=light_env(name))
def b14(t):  # spidercam wide->macro + DOF + slow-mo middle
    # nonlinear time: slow in middle segment
    u = t/3.0; tt = 3.0*(u if u<0.4 else 0.4+0.25*(u-0.4)/0.3 if u<0.7 else 0.65+0.35*(u-0.7)/0.3)
    items = env4.desert_environment(palms=False, path=True)
    items += arch4.yakhchal_v4(center=(0,0,-11))
    x = -2.5+1.3*tt
    h,j,_ = ct.human_items("human1","Walk",tt,T(x,0,1.5)@RY(math.pi/2),"tunic",
                           carry=dict(block_w=0.54,block_h=0.40,block_d=0.40))
    items += h
    if j.get("block_matrix") is not None:
        items += ct.place(ice4.ice_block_v4(0.54,0.40,0.40,seed=4,outline=True), j["block_matrix"])
    cam = camkey(u, [(0,(-13,10,17),(0,2,-5),48,30),(0.45,(-2.5,3.2,7.5),(-0.5,1.2,1),46,8),
                     (0.7,(0.8,1.9,4.6),(0.3,1.05,1.5),44,3.4),(1,(9,7,13),(0,3,-8),48,22)])
    return scene(14,t,items,cam,post_=ct.post(dof=True,focus=cam[3],aperture=13),
                 shadow_center=(0,2,-3))
def b15(t):  # cutaway sweep
    cut_x = 7.0 - 8.5*ct.seg(t,0.3,2.7)
    clip = (-1.0,0.0,0.0,cut_x)  # discard x>cut_x (dot(n,p)+w<0)
    items = ground_simple()
    _yk = arch4.yakhchal_v4(center=(0,0,-9), clip=clip, interior=True)
    for _it in _yk:
        if "inner" in (_it.name or ""): _it.clip = clip
    items += _yk
    items += env4.palm_tree(height=8.5,lean=0.12,seed=61,matrix=T(-9,0,-4)@RY(0.9))
    cam = camkey(t, [(0,(11,5.5,9),(0,3,-8),47,20),(3,(8.5,4.2,7.5),(0,2.6,-8.5),47,16)])
    return scene(15,t,items,cam,shadow_center=(0,2,-6))
def gear(r, teeth, thick, material, matrix, name="gear"):
    loc=[ell(r,r,thick/2,material,T(0,0,0),name)]
    for i in range(teeth):
        a=i/teeth*2*math.pi
        loc.append(item(ct.box(r*0.22,r*0.30,thick*0.92),material,
                        T(math.cos(a)*(r+r*0.10),math.sin(a)*(r+r*0.10),0)@RZ(a),name+"_tooth"))
    loc.append(ell(r*0.22,r*0.22,thick*0.75,mat("#3c4148",0.45,"steel_dark"),T(0,0,0),name+"_hub"))
    return ct.place(loc, matrix)
def b16(t):  # mechanical gears + piston pump
    items=[item(ct.box(7,0.3,4.5),mat("#6a6258",0.95,"floor"),T(0,-0.15,0),"floor"),
           item(ct.box(7,4.6,0.35),mat("#8a7f6e",0.95,"wall"),T(0,2.3,-1.6),"wall")]
    steel=mat("#9aa2ac",0.38,"steel"); brass=mat("#c29a4a",0.42,"brass")
    iron=mat("#4c5258",0.5,"iron")
    a=t*2.4
    items+=gear(0.85,14,0.28,brass,T(-1.35,1.75,0)@RZ(a))
    items+=gear(0.58,10,0.28,steel,T(0.08,1.75,0)@RZ(-a*14/10+0.31))
    items+=gear(0.42,9,0.24,iron,T(0.95,2.35,0)@RZ(a*14/9))
    # crank + piston
    cx,cy=-1.35+0.5*math.cos(a),1.75+0.5*math.sin(a)
    px=1.9; py=1.05+0.34*math.sin(a)
    items.append(item(ct.tube((cx,cy,0.25),(px,py,0.25),0.055,10),steel,name="rod"))
    items.append(item(ct.cyl(0.30,0.30,1.15,24),iron,T(px,0.45,0.25),"cylinder"))
    items.append(item(ct.cyl(0.24,0.24,0.20,24),brass,T(px,py-0.25,0.25),"piston"))
    items.append(item(ct.tube((px,1.65,0.25),(px+0.9,2.5,0.25),0.09,12),steel,name="pipe"))
    items.append(item(ct.cyl(0.42,0.42,0.9,24),mat("#7d3b2e",0.6,"tank"),T(2.95,0.45,0.25),"tank"))
    for x in (-2.6,2.6):
        items.append(item(ct.box(0.28,3.4,0.28),iron,T(x,1.7,-0.9),"post"))
    cam=camkey(t,[(0,(-2.8,2.4,7.6),(0.2,1.5,0),46,8.2),(3,(2.4,2.1,7.2),(0.4,1.5,0),46,7.8)])
    return scene(16,t,items,cam,env=light_env("indoor"))
def b17(t):  # outline/arrows/labels (only text test)
    items=ground_simple()
    items+=arch4.yakhchal_v4(center=(0,0,-11))
    h,j,_=ct.human_items("human1","Walk",t,T(-0.6+0.8*t,0,2.2)@RY(math.pi/2),"tunic",
                         carry=dict(block_w=0.54,block_h=0.40,block_d=0.40))
    items+=h
    bc=(0,1.2,1.2)
    if j.get("block_matrix") is not None:
        items+=ct.place(ice4.ice_block_v4(0.54,0.40,0.40,seed=4,outline=True),j["block_matrix"])
        bc=tuple(j["block_matrix"][:3,3])
    pulse=0.5+0.5*math.sin(t*4)
    arrows=[ct.Arrow((6,6.5,-13),(2.5,4.5,-11),0,3),ct.Arrow(tuple(np.array(bc)+[1.2,0.5,0.6]),bc,0,3)]
    for ar in arrows: items+=ct.arrow_3d(ar.p_from,ar.p_to,scale=0.55,pulse=pulse)
    labels=[ct.Label("Yakhchal dome",(0,7.6,-11),0,3,"right"),
            ct.Label("Carried ice",bc,0,3,"left"),
            ct.Label("Cool air in",(3.5,5.2,-11),0,3,"left")]
    cam=camkey(t,[(0,(7.5,3.8,10.5),(0,2.6,-5),50,17),(3,(6.0,3.2,9.5),(0.3,2.4,-5),50,15)])
    return scene(17,t,items,cam,labels=labels,arrows=arrows,shadow_center=(0,2,-4))
def b18(t):  # multi-character interaction
    items=ground_simple()
    items+=arch4.yakhchal_v4(center=(-7,0,-14))
    # two carriers + receiver gesture + dog + camel background
    h1,j1,_=ct.human_items("human1","Walk",t,T(-2.2+0.85*t,0,0.6)@RY(math.pi/2),"tunic",
                           carry=dict(block_w=0.54,block_h=0.40,block_d=0.40))
    items+=h1
    if j1.get("block_matrix") is not None:
        items+=ct.place(ice4.ice_block_v4(0.54,0.40,0.40,seed=4),j1["block_matrix"])
    h2,_,_=ct.human_items("human2","Walk",t,T(-3.4+0.85*t,0,-0.7)@RY(math.pi/2),"robe")
    items+=h2
    h3,_,_=ct.human_items("human1","Observe",t,T(2.6,0,0.2)@RY(-math.pi/2+0.3),"robe",
                          preset="gesture",preset_amount=0.8)
    items+=h3
    items+=anim_items("dog",DOG,"Trot",t,T(-1.5+1.15*t,0.02,1.9)@RY(math.pi/2)@S(0.27))
    items+=camel_items(t,T(3.5-0.59*t,0,-4.5)@RY(-math.pi/2))
    cam=camkey(t,[(0,(-4.5,2.6,8.5),(0,1.2,-1),47,10),(3,(3.5,2.4,8.0),(0.6,1.2,-0.5),47,9)])
    return scene(18,t,items,cam)

BUILDERS={1:b01,2:b02,3:b03,4:b04,5:b05,6:b06,7:b07,8:b08,9:b09,10:b10,
          11:b11,12:b12,13:b13,14:b14,15:b15,16:b16,17:b17,18:b18}
NAMES={1:"Human_Portrait",2:"Walk_Run_Turn_Sit",3:"Lift_Carry",4:"Clothing_Bend_Walk",
5:"Camel_Walk",6:"Dog_Walk_Trot",7:"Bird_Flight",8:"Fish_Swim",9:"Architecture",
10:"Desert_Environment",11:"Mountains_Vegetation",12:"Ice_Water_Macro",
13:"Lighting_Presets",14:"Spidercam_DOF_Slowmo",15:"Cutaway",16:"Mechanical_Gears_Pump",
17:"Outline_Arrows_Labels",18:"Multi_Character"}

def render_frames(tid, times, session):
    out=[]
    for t in times:
        sc=BUILDERS[tid](t)
        img,stats=session.render_scene(sc, overlay=(tid==17))
        out.append((t,img,stats))
        print(f"TEST{tid:02d} t={t:.2f} wall={stats['wall_s']:.2f}s tris={stats['triangles']}",flush=True)
    return out

def main():
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",default="preview")
    ap.add_argument("--tests",default="all"); ap.add_argument("--force",action="store_true")
    a=ap.parse_args()
    tids=list(range(1,19)) if a.tests=="all" else [int(x) for x in a.tests.split(",")]
    session=ct.RenderSession(1080,1920,1.0)
    from PIL import Image
    if a.mode=="preview":
        for tid in tids:
            d=os.path.join(HERE,"previews",f"test_{tid:02d}"); os.makedirs(d,exist_ok=True)
            paths=[]; caps=[]
            for t,img,st in render_frames(tid,[0.3,1.5,2.7],session):
                p=os.path.join(d,f"preview_t{t:.2f}.png")
                Image.fromarray(np.asarray(img,np.uint8)).save(p); paths.append(p); caps.append(f"V14 {tid:02d} t{t:.1f}")
            ct.contact_sheet(paths,os.path.join(d,"contact_sheet.png"),captions=caps)
    elif a.mode=="clip":
        report={}
        for tid in tids:
            d=os.path.join(HERE,"frames",f"test_{tid:02d}"); os.makedirs(d,exist_ok=True)
            total=180; walls=[]; t0=time.time()
            for fi in range(total):
                p=os.path.join(d,f"frame_{fi:06d}.jpg")
                if os.path.exists(p) and not a.force: continue
                sc=BUILDERS[tid](fi/FPS)
                img,st=session.render_scene(sc,overlay=(tid==17))
                walls.append(st["wall_s"])
                Image.fromarray(np.asarray(img,np.uint8)).save(p,quality=92)
                if fi%30==0: print(f"TEST{tid:02d} frame {fi}/{total} {st['wall_s']:.2f}s",flush=True)
            mp4=os.path.expanduser(f"~/workspace/your_files/V14_TEST_{tid:02d}_{NAMES[tid]}.mp4")
            subprocess.run(["ffmpeg","-y","-framerate","60","-i",os.path.join(d,"frame_%06d.jpg"),
                "-an","-c:v","libx264","-pix_fmt","yuv420p","-crf","20","-movflags","+faststart",
                "-r","60",mp4],check=True,capture_output=True,text=True)
            report[tid]={"mp4":mp4,"bytes":os.path.getsize(mp4),"frames":total,
                "mean_render_s":statistics.mean(walls) if walls else None,
                "wall_total_s":time.time()-t0}
            print(f"TEST{tid:02d} DONE {report[tid]}",flush=True)
            with open(os.path.join(HERE,"clip_report.json"),"w") as f: json.dump(report,f,indent=1)
    session.close()

if __name__=="__main__": main()
