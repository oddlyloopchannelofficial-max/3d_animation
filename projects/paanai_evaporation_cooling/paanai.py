#!/usr/bin/env python3
"""AC illama paanai thanni epdi kulirudhu? 60s silent code-3D explainer.
Evaporation cooling through porous clay pot. NOT a fridge, no ice claim;
humidity/airflow limits shown. 12x5s, hook first, tick/cross finale, loop.
No text/captions/audio. Procedural genuine 3D, ModernGL studio_v12 renderer.
Rendering steps applied: noise displacement (ground), procedural modeling,
instanced-style foliage, PBR materials, shadow mapping, water material/ripple,
emissive sun/tick, particle droplets/vapour/dust, light bloom+grade.
Volumetric light: selective fake sun rays only (CPU budget)."""
import sys, os, math, json, time, statistics
import numpy as np
V12 = os.path.expanduser("~/workspace/3d_animation/studio_v12")
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ["renderer", "asset_import", "quality_control", "character",
          "clothing", "environment", "architecture", "materials", "animals"]:
    p = os.path.join(V12, d)
    if p not in sys.path: sys.path.insert(0, p)
import capability_tests as ct
from renderer_v3 import Item, Material, Environment, hex_color
T, RY, RX, RZ, S = ct.T, ct.RY, ct.RX, ct.RZ, ct.S
FPS = 60

def mat(color, rough=.7, metal=0., name="m", **kw):
    return Material(color=color, roughness=rough, metallic=metal, name=name, **kw)
def item(mesh, material, matrix=None, name="it", **kw):
    return Item(mesh, material, np.eye(4) if matrix is None else matrix, name=name, **kw)
def smooth01(f): f=min(1,max(0,f)); return f*f*(3-2*f)
def seg(t,a,b): return smooth01((t-a)/(b-a))
def pulse(t,a,b): return seg(t,a,a+1)*(1-seg(t,b-1,b)) if b-a>2 else seg(t,a,b)

# materials (PBR, semantic colour)
CLAY   = mat("#a65a38",.92,0,"clay",bump_strength=.35)
CLAY_D = mat("#7c3f26",.95,0,"clay_wet",bump_strength=.35)
CLAY_L = mat("#c07a4e",.9,0,"clay_light",bump_strength=.3)
WATER  = mat("#2e7fc2",.12,0,"water",alpha=.82,alpha_mode="BLEND",ripple=.6,emissive="#123f63",emissive_strength=.35)
WATER_C= mat("#57b7e8",.1,0,"water_cold",alpha=.9,alpha_mode="BLEND",ripple=.6,emissive="#1b5f8a",emissive_strength=.5)
STEEL  = mat("#b9c1c9",.28,.92,"steel")
STEEL_D= mat("#7e8894",.38,.9,"steel_dark")
WOOD   = mat("#7a5a3c",.88,0,"wood",bump_strength=.2)
WOOD_D = mat("#543d29",.92,0,"wood_dark",bump_strength=.2)
WALL   = mat("#dfc491",.95,0,"wall",bump_strength=.12)
ROOF   = mat("#b5502f",.9,0,"roof_tiles",bump_strength=.25)
GROUND = mat("#c9a86a",.97,0,"courtyard",bump_strength=.3)
LEAF   = mat("#3e8f3a",.85,0,"leaf",bump_strength=.2)
LEAF_D = mat("#2c6e2e",.88,0,"leaf_dark",bump_strength=.2)
TRUNK  = mat("#6b4a30",.95,0,"trunk",bump_strength=.3)
SUN_M  = mat("#ffd23e",.4,0,"sun",emissive="#ffb400",emissive_strength=2.2)
RAY    = mat("#ffdf7a",.5,0,"sun_ray",alpha=.35,alpha_mode="BLEND",emissive="#ffbf00",emissive_strength=1.2)
VAPOUR = mat("#cfeaff",.6,0,"vapour",alpha=.12,alpha_mode="BLEND",emissive="#7fc4ee",emissive_strength=.45)
DROP   = mat("#7fd0f5",.15,0,"droplet",alpha=.9,alpha_mode="BLEND",emissive="#2e7fc2",emissive_strength=.6)
GREEN  = mat("#27c24c",.45,0,"tick",emissive="#14963a",emissive_strength=.8)
RED    = mat("#e03a2e",.45,0,"cross",emissive="#a81f14",emissive_strength=.8)
ORANGE = mat("#ff8a1e",.45,0,"heat_arrow",emissive="#e56a00",emissive_strength=.9)
BLUE_A = mat("#2ea3e8",.45,0,"cool_arrow",emissive="#1478b8",emissive_strength=.9)
CLOUD  = mat("#f4f7fa",.95,0,"cloud")
STONE  = mat("#8d8578",.95,0,"stone",bump_strength=.3)

# cached meshes (procedural modeling)
POT_PROFILE=[(.02,0),(.42,.02),(.62,.16),(.78,.48),(.82,.82),(.72,1.14),(.5,1.34),(.42,1.46),(.46,1.54),(.4,1.58)]
M_POT=ct.lathe(POT_PROFILE,44,"clay_pot")
M_POT_HALF=ct.lathe(POT_PROFILE,44,"clay_pot2")
M_LID=ct.lathe([(.02,.16),(.3,.13),(.46,.05),(.48,0)],36,"lid")
M_WATER_TOP=ct.cyl(.4,.4,.04,36,"water_top")
M_TUMBLER=ct.lathe([(.02,0),(.2,0),(.23,.06),(.26,.52),(.28,.56)],32,"tumbler")
M_STEEL_POT=ct.lathe([(.02,0),(.55,0),(.68,.1),(.72,.8),(.66,.92),(.7,.98)],40,"steel_pot")
M_SPH=ct.sphere(1,20,14,"sph"); M_SPH_S=ct.sphere(1,12,9,"sph_s")
M_BOX=ct.box(1,1,1,"box"); M_CYL=ct.cyl(1,1,1,24,"cyl"); M_CONE=ct.cone(1,1,14,"cone")
M_GROUND=ct.displaced_disc(size=60,seg=48,amp=.35,flat_r=7,seed=5,name="ground")
M_PLANE=ct.plane(30,30,"plane")

def tube_item(p0,p1,r,material,name="tube"):
    return item(ct.tube(tuple(p0),tuple(p1),r,10),material,name=name)
def tick(center,scale=1.0,material=GREEN):
    c=np.array(center,float); s=scale
    return [tube_item(c+[-.42*s,.05*s,0],c+[-.12*s,-.3*s,0],.09*s,material,"tick"),
            tube_item(c+[-.12*s,-.3*s,0],c+[.48*s,.42*s,0],.09*s,material,"tick")]
def cross(center,scale=1.0,material=RED):
    c=np.array(center,float); s=scale
    return [tube_item(c+[-.34*s,-.34*s,0],c+[.34*s,.34*s,0],.09*s,material,"cross"),
            tube_item(c+[-.34*s,.34*s,0],c+[.34*s,-.34*s,0],.09*s,material,"cross")]
def arrow(p0,p1,material,r=.05):
    p0=np.array(p0,float); p1=np.array(p1,float); d=p1-p0; L=np.linalg.norm(d); dn=d/L
    ang=math.atan2(dn[1],dn[0])-math.pi/2
    return [tube_item(p0,p1-dn*.22,r,material,"arrow"),
            item(M_CONE,material,T(*(p1-dn*.22))@RZ(ang)@S(r*3.2,.26,r*3.2),"arrow_head")]

def env():
    e=Environment()
    e.sun_dir=np.array([.5,.78,.55]); e.sun_dir/=np.linalg.norm(e.sun_dir)
    e.sun_color=tuple(np.array(hex_color("#ffe7bd"))*2.7)
    e.fill_dir=np.array([-.6,.35,.5]); e.fill_dir/=np.linalg.norm(e.fill_dir)
    e.fill_color=tuple(np.array(hex_color("#a9cbe8"))*.45)
    e.sky_top=tuple(np.array(hex_color("#2f74c4"))*1.2)
    e.sky_horizon=tuple(np.array(hex_color("#cfe4ef"))*1.0)
    e.sky_ambient=tuple(np.array(hex_color("#9dbfd8"))*.5)
    e.ground_ambient=tuple(np.array(hex_color("#9a7f57"))*.5)
    e.fog_color=tuple(np.array(hex_color("#d8e2d8"))*.95)
    e.fog_density=.008; e.exposure=.95; e.bloom_strength=.28; e.vignette=.26
    e.shadow_radius=8.; e.shadow_strength=.95
    return e

def pot_group(items,center,scale=1.0,wet=0.0,lid_off=0.0,tilt=0.0,water_level=.86):
    c=np.array(center,float)
    base=T(*c)@RZ(tilt)@S(scale)
    items.append(item(M_POT,CLAY,base,"clay_pot"))
    if wet>0.02:  # dark wet band lower body = seepage
        prof=[(.63,.17),(.79,.49),(.83,.83),(.74,1.1)]
        items.append(item(ct.lathe(prof,44,"wet_band"),CLAY_D,
                     T(*c)@RZ(tilt)@S(scale*(1+.012*wet),scale,scale*(1+.012*wet)),"wet_band"))
    # rim highlight ring
    items.append(item(M_CYL,CLAY_L,T(*c)@RZ(tilt)@T(0,1.55*scale,0)@S(.45*scale,.07*scale,.45*scale),"rim"))
    # water inside visible at mouth
    wl=1.02+ .42*water_level
    items.append(item(M_WATER_TOP,WATER_C if wet>.4 else WATER,
                 T(*c)@RZ(tilt)@T(0,wl*scale,0)@S(scale,scale,scale),"pot_water"))
    # lid slides off sideways/up
    lx=lid_off*.72*scale; ly=lid_off*.18*scale
    items.append(item(M_LID,CLAY_L,T(c[0]+lx,c[1]+1.56*scale+ly,c[2])@RZ(tilt+lid_off*.5)@S(scale),"lid"))
    # stand ring
    items.append(item(M_CYL,STONE,T(c[0],c[1]-.06*scale,c[2])@S(.52*scale,.12*scale,.52*scale),"stand"))
    return c

def tree(items,x,z,scale=1.0,sway=0.0):
    items.append(item(M_CYL,TRUNK,T(x,1.5*scale,z)@RZ(.06*sway)@S(.22*scale,3*scale,.22*scale),"trunk"))
    rng=np.random.default_rng(7)
    for i in range(26):  # instanced-style foliage clusters
        a=rng.uniform(0,6.28); r=rng.uniform(.3,1.7)*scale; y=(3.1+rng.uniform(0,1.5))*scale
        s=rng.uniform(.45,.85)*scale
        items.append(item(M_SPH_S,LEAF if i%2 else LEAF_D,
            T(x+math.cos(a)*r+sway*.12,y,z+math.sin(a)*r*.7)@S(s,s*.72,s),"foliage"))
    for i in range(7):  # hanging leaves animated
        a=i/7*6.28
        items.append(item(M_CONE,LEAF,T(x+math.cos(a)*1.5*scale+sway*.2,2.9*scale,z+math.sin(a)*1.0*scale)@RX(math.pi)@S(.18*scale,.8*scale,.18*scale),"leaf_drop"))

def scene(t):
    items=[]
    # courtyard set
    items.append(item(M_GROUND,GROUND,T(0,-.02,-2),"ground"))
    items.append(item(M_PLANE,mat("#d9bd85",.97,0,"court",bump_strength=.25),T(0,.01,0),"courtyard"))
    # house back wall + roof + window/door
    items.append(item(M_BOX,WALL,T(0,2.2,-3.4)@S(11,4.4,.4),"house_wall"))
    items.append(item(M_BOX,ROOF,T(0,4.75,-3.1)@RX(.32)@S(11.6,.28,2.6),"roof"))
    for i in range(7):
        items.append(item(M_BOX,mat("#9c4527",.9,0,"tile"),T(-4.5+i*1.5,4.62,-2.15)@RX(.32)@S(.14,.3,2.4),"tile_ridge"))
    items.append(item(M_BOX,WOOD_D,T(-2.7,1.25,-3.15)@S(1.25,2.5,.18),"door"))
    items.append(item(M_BOX,mat("#7fb6d9",.2,.1,"window",emissive="#3d7ea6",emissive_strength=.3),T(2.6,2.7,-3.15)@S(1.7,1.3,.16),"window"))
    items.append(item(M_BOX,WOOD,T(2.6,2.7,-3.05)@S(.12,1.3,.1),"window_bar"))
    items.append(item(M_BOX,WOOD,T(2.6,2.7,-3.05)@S(1.7,.12,.1),"window_bar2"))
    # sun + rays (emissive, selective volumetric fake)
    sun_pos=np.array([-2.7,4.55,-1.2])
    sun_pulse=1+.06*math.sin(t*2.2)
    items.append(item(M_SPH,SUN_M,T(*sun_pos)@S(.62*sun_pulse),"sun"))
    for i in range(8):
        a=i/8*6.28+t*.25
        p0=sun_pos+np.array([math.cos(a)*.85,math.sin(a)*.85,0])
        p1=sun_pos+np.array([math.cos(a)*1.35,math.sin(a)*1.35,0])
        items.append(tube_item(p0,p1,.055,RAY,"sun_ray"))
    # clouds drifting
    for cx,cy,cs,sp in [(2.8,5.9,.9,.12),(-.6,6.5,.65,.09),(4.6,5.2,.55,.15)]:
        x=((cx+t*sp+6)%12)-6
        for dx,dy,s in [(0,0,1),(.75,-.08,.72),(-.75,-.06,.66)]:
            items.append(item(M_SPH_S,CLOUD,T(x+dx*cs,cy+dy*cs,0-2)@S(.85*cs*s,.42*cs*s,.5*cs*s),"cloud"))
    sway=math.sin(t*1.6)*(1+ (2.2 if 30<=t<35 else 0))
    tree(items,3.15,-1.7,1.05,sway*.35)
    tree(items,-3.7,-2.1,.8,sway*.25)
    # props: baskets, stones, small pots
    for x,z,s in [(-2.5,.7,.5),(2.7,.9,.42),(-3.1,-.4,.38)]:
        items.append(item(M_POT,CLAY_L,T(x,0,z)@S(s),"small_pot"))
    for i,(x,z) in enumerate([(-1.9,1.5),(2.1,1.7),(-2.9,1.9)]):
        items.append(item(M_SPH_S,STONE,T(x,.14,z)@S(.42,.24,.34),"stone"))

    # ---- story state by segment
    # main pot centre; moves for comparisons via camera mostly
    wet = seg(t,13,24)                 # seepage darkening
    lid_off = seg(t,9,11)*(1-seg(t,52,54)) + seg(t,54,56)*0  # open mid, closed finale-ish
    if t>=54: lid_off = seg(t,54,56)*.9
    pour = pulse(t,.6,4.6) + pulse(t,50.6,54.6) + pulse(t,55.4,59.4)
    pour=min(1,pour)
    tilt = -.62*pour
    pot_c=np.array([-.55,.12,.35])
    # steel vessel right (comparison segments stronger)
    steel_heat = pulse(t,4.5,15) + pulse(t,38,45)*.6
    items.append(item(M_STEEL_POT,STEEL,T(1.55,.12,.15)@S(1.05),"steel_pot"))
    items.append(item(M_WATER_TOP,mat("#e88a4a" if steel_heat>.4 else "#7fc4e8",.15,0,"steel_water",alpha=.9,alpha_mode="BLEND",emissive="#c2521a" if steel_heat>.4 else "#2e7fc2",emissive_strength=.7*steel_heat+.2),
                 T(1.55,1.02,.15)@S(1.55,1,1.55),"steel_water"))
    items.append(item(M_CYL,STEEL_D,T(1.55,1.16,.15)@S(.68,.07,.68),"steel_lid"))
    if steel_heat>.05:  # heat shimmer wisps red/orange
        for i in range(10):
            ph=(t*.55+i/10)%1
            items.append(item(M_SPH_S,mat("#ff9a5c",.6,0,"heat",alpha=.16*steel_heat,alpha_mode="BLEND",emissive="#e56a00",emissive_strength=.8),
                T(1.55+math.sin(t*3+i)*.35,1.3+ph*1.5,.15)@S(.22+ph*.3,.34,.22),"heat_wisp"))
    # main clay pot
    pot_group(items,pot_c,1.18,wet=wet,lid_off=lid_off,tilt=tilt,
              water_level=.9-.35*seg(t,44,50)+.3*seg(t,50,52))
    # tumbler front right of pot, fills during pour
    tum=np.array([.72,.02,1.15])
    items.append(item(M_TUMBLER,STEEL,T(*tum)@S(1.15),"tumbler"))
    fill=.25+.7*min(1,seg(t,.8,4.4)+seg(t,50.8,54.4))
    if t>55: fill=.95
    items.append(item(M_CYL,WATER_C,T(tum[0],.08+fill*.42,tum[2])@S(.27,.05,.27),"tumbler_water"))
    if pour>.03:  # pour stream from tilted pot mouth to tumbler (water shader tube)
        mouth=pot_c+np.array([.95,1.72,.55])
        for i in range(7):
            f=i/6
            p=mouth*(1-f)+np.array([tum[0],.72,tum[2]])*f
            p[1]+=math.sin(f*math.pi)*.12
            items.append(item(M_SPH_S,WATER_C,T(*p)@S(.075*pour+.02,.13,.075*pour+.02),"pour_stream"))
        for i in range(8):  # splash droplets
            a=t*7+i*2.4
            items.append(item(M_SPH_S,DROP,T(tum[0]+math.cos(a)*.16,.78+abs(math.sin(t*6+i))*.18,tum[2]+math.sin(a)*.16)@S(.045),"splash"))
    # pores macro dots 10-20s on pot surface
    pore=pulse(t,9.5,20.5)
    if pore>.03:
        rng=np.random.default_rng(11)
        for i in range(46):
            a=rng.uniform(-.9,.9); y=rng.uniform(.35,1.25); r=.8-.18*abs(y-.8)
            p=pot_c+np.array([math.sin(a)*r*1.18,y*1.18,math.cos(a)*r*1.18+.06])
            items.append(item(M_SPH_S,CLAY_D,T(*p)@S(.02*pore+.006),"pore"))
    # seep droplets through wall 15-30s
    seep=pulse(t,14.5,31)
    if seep>.03:
        for i in range(22):
            ph=(t*.35+i/22)%1; a=-.85+ (i%10)/9*1.7; y=1.15-ph*.75; r=.84-.15*abs(y-.8)
            p=pot_c+np.array([math.sin(a)*r*1.2,y*1.18,math.cos(a)*r*1.2+.08])
            items.append(item(M_SPH_S,DROP,T(*p)@S(.028*seep+.008),"seep_drop"))
    # evaporation vapour 20-40s, breeze carries right 30-35, humidity trapped 35-40
    evap=pulse(t,19.5,41)
    if evap>.03:
        breeze=2.4 if 30<=t<35 else .35
        humid=1.0 if 35<=t<40 else 0.0
        for i in range(22):
            ph=(t*(.28 if humid else .5)+i/22)%1
            x=pot_c[0]+math.sin(i*2.7+t)*.55+ph*breeze
            y=1.0+ph*(1.4 if humid else 2.4)
            z=pot_c[2]+.55+math.cos(i*1.9)*.3
            s=(.09+ph*.22)*evap
            items.append(item(M_SPH_S,VAPOUR,T(x,y,z)@S(s,s*1.25,s),"vapour"))
        if humid:  # grey humidity cloud cap
            for dx in (-.7,0,.7):
                items.append(item(M_SPH_S,mat("#9aa7b4",.95,0,"humid",alpha=.55,alpha_mode="BLEND"),
                    T(pot_c[0]+dx,3.05+math.sin(t*2+dx)*.08,pot_c[2]+.3)@S(.85,.42,.6),"humidity_cloud"))
    # heat leaving arrows 25-30, cool arrows in finale
    if 25<=t<30.5:
        for dx in (-.7,0,.7):
            bob=math.sin(t*4+dx*3)*.12
            items+=arrow((pot_c[0]+dx,1.7+bob,1.05),(pot_c[0]+dx*1.5,2.85+bob,1.05),ORANGE,.055)
    if 40<=t<45:  # shade comparison: blue cool arrow to pot, red cross steel sun side
        items+=arrow((-2.2,3.4,.9),(-.9,2.2,.9),BLUE_A,.06)
    # refill stream 50-52 from steel? jug: small clay jug pouring in (top-up)
    if 49.5<=t<52.5:
        jug=np.array([.45,2.85,.7])
        items.append(item(M_POT,CLAY_L,T(*jug)@RZ(-.9)@S(.4),"jug"))
        for i in range(6):
            f=i/5; p=jug+np.array([-.45,0,0])*(1-f)+np.array([pot_c[0],1.95,pot_c[2]])*f
            items.append(item(M_SPH_S,WATER,T(*p)@S(.06,.11,.06),"refill_stream"))
    # tick / cross beats (no text)
    if t<5 or t>=50:
        s=seg(t,.4,1.6) if t<5 else seg(t,50.4,51.6)
        if s>.05: items+=tick((1.45,2.75,1.0),.72*s)
    if 5<=t<10: items+=cross((1.6,2.7,.9),.8*seg(t,5.4,6.4))
    if 35<=t<40: items+=cross((1.8,3.75,.7),.62*seg(t,35.4,36.4))
    if 40<=t<45:
        items+=tick((-1.75,3.15,.8),.7*seg(t,40.4,41.4))
        items+=cross((1.75,2.65,.8),.62*seg(t,41,42))
    if 45<=t<50:  # not fridge: ice cube cross (no ice claim)
        items.append(item(M_BOX,mat("#8fd8f7",.18,0,"ice",alpha=.92,alpha_mode="BLEND",emissive="#7fc4ee",emissive_strength=.4),
                     T(1.65,2.35,.85)@RY(t*.8)@S(.55,.55,.55),"ice_cube"))
        items+=cross((1.65,3.35,.85),.66*seg(t,45.4,46.4))
    # falling leaves particles always (genuine motion)
    for i in range(16):
        ph=(t*.14+i/16)%1
        x=3.0-ph*2.6+math.sin(t*2+i)*.25; y=4.2-ph*3.9; z=-.6+math.cos(i*3.1)*.9
        items.append(item(M_CONE,LEAF,T(x,y,z)@RZ(t*2+i)@S(.09,.22,.09),"falling_leaf"))
    parts=ct.dust(t,n=55,center=(0,2.2,.6),spread=(7,4.2,3))
    # camera: continuous spidercam, loop returns to opening
    keys=[
        (0,(2.6,1.85,10.2),(.1,2.10,.2),47,7.8),
        (5,(1.7,1.65,8.9),(.35,2.00,.2),47,6.5),
        (10,(2.9,2.05,7.8),(1.35,1.90,.1),46,5.4),
        (15,(.9,1.55,6.9),(-.55,1.80,.35),45,4.5),
        (20,(-1.5,1.45,7.2),(-.55,1.85,.35),45,4.8),
        (25,(-2.4,2.15,8.2),(-.4,2.15,.3),46,5.9),
        (30,(.4,2.45,9.0),(-.2,2.25,.3),46,6.6),
        (35,(2.7,2.25,8.6),(.1,2.25,.2),46,6.2),
        (40,(-2.9,2.05,9.2),(0,2.15,0),47,6.9),
        (45,(2.4,1.95,8.8),(.3,2.10,.2),46,6.4),
        (50,(1.4,1.75,8.2),(.1,2.05,.3),46,5.8),
        (55,(2.2,1.85,9.6),(.1,2.10,.2),47,7.2),
        (60,(2.6,1.85,10.2),(.1,2.10,.2),47,7.8),
    ]
    cam=keys[-1][1:]
    for (t0,p0,g0,f0,d0),(t1,p1,g1,f1,d1) in zip(keys,keys[1:]):
        if t<=t1:
            f=smooth01((t-t0)/(t1-t0))
            cam=(tuple(np.array(p0)+(np.array(p1)-np.array(p0))*f),
                 tuple(np.array(g0)+(np.array(g1)-np.array(g0))*f),
                 f0+(f1-f0)*f,d0+(d1-d0)*f); break
    pos,tgt,fov,focus=cam
    return ct.Scene(test_id=1,title="Paanai Evaporation Cooling",t=t,duration=60.0,
        items=items,cam_pos=pos,cam_target=tgt,fov=fov,env=env(),
        post=ct.post(dof=True,focus=focus,aperture=9),particles=parts,
        labels=[],arrows=[],shadow_center=(0,1.6,0),shadow_size=2048,far=90.0)

def main():
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",default="preview")
    ap.add_argument("--start",type=int,default=0); ap.add_argument("--end",type=int,default=3600)
    ap.add_argument("--force",action="store_true"); a=ap.parse_args()
    from PIL import Image
    session=ct.RenderSession(1080,1920,1.0)
    if a.mode=="preview":
        os.makedirs(os.path.join(HERE,"previews"),exist_ok=True)
        for t in [2,7,12,17,22,27,32,37,42,47,52,57]:
            img,stats=session.render_scene(scene(float(t)),overlay=False)
            p=os.path.join(HERE,"previews",f"paanai_t{t:02d}.png")
            Image.fromarray(np.asarray(img,np.uint8)).save(p)
            print(p,f"{stats['wall_s']:.2f}s tris={stats['triangles']} items={stats['items']}",flush=True)
    elif a.mode=="render":
        d=os.path.join(HERE,"frames"); os.makedirs(d,exist_ok=True)
        walls=[]; t0=time.time()
        for fi in range(a.start,a.end):
            p=os.path.join(d,f"frame_{fi:06d}.jpg")
            if os.path.exists(p) and not a.force: continue
            img,stats=session.render_scene(scene(fi/FPS),overlay=False)
            walls.append(stats["wall_s"])
            Image.fromarray(np.asarray(img,np.uint8)).save(p,quality=92)
            if fi%120==0:
                print(f"frame {fi}/{a.end} {stats['wall_s']:.2f}s mean={statistics.mean(walls):.2f} elapsed={(time.time()-t0)/60:.1f}min",flush=True)
                json.dump({"done_up_to":fi,"mean_s":statistics.mean(walls),"elapsed_s":time.time()-t0,"rendered":len(walls)},
                          open(os.path.join(HERE,"render_manifest.json"),"w"),indent=1)
        print(f"done rendered={len(walls)} mean={statistics.mean(walls) if walls else 0:.3f} wall={time.time()-t0:.0f}s",flush=True)
    session.close()
if __name__=="__main__": main()
