"""How Do Underground Bunkers Work? — code-built 3D technical explainer.

Workflow: 3D models in code -> cel-shaded colours/outlines -> cinematic
camera moves -> rendered silent video (1080x1920, 30 fps, 60 s).
No voice, music, SFX, baked-in text or watermark: add those in CapCut.
"""
import math, random, subprocess
from PIL import Image, ImageDraw

W, H, FPS, SECONDS = 1080, 1920, 30, 60
U = W / 720.0  # design units were authored at 720 wide
OUT = "underground-bunker-explainer.mp4"  # written next to where you run the script

# camera keyframes: (time, azimuth deg, zoom, target x, target y)
CAM = [(0,-26,98,0,0.35),(6,-8,118,0,-0.25),(13,20,90,0,-2.15),
       (16,8,104,0,-2.2),(20,-18,110,0,-2.2),(23,-6,150,-2.55,-1.85),
       (28,14,150,-2.35,-2.05),(31,6,146,2.45,-2.6),(36,-14,140,2.3,-2.55),
       (38,-8,156,-1.75,-2.5),(41,8,156,0.1,-2.5),(44,18,148,1.55,-2.5),
       (47,8,92,0,-2.15),(54,-16,90,0,-2.15),(57,-22,82,0,-0.6),
       (60,-26,98,0,0.35)]

def clamp(v,a=0.0,b=1.0): return max(a,min(b,v))
def ease(t): t=clamp(t); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
def bell(t,a,b,c,d): return ease((t-a)/(b-a))*(1-ease((t-c)/(d-c)))
def shade(c,f,a=255):
    return tuple(max(0,min(255,int(v*f))) for v in c[:3])+(a,)

INK=(20,23,28,255); CONCRETE=(154,158,160); CONCRETE_D=(116,122,126)
STEEL=(128,140,150); STEEL_D=(82,94,104); SOIL=(122,90,60); SOIL_D=(94,68,44)
GRASS=(110,158,76); WOOD=(146,104,66); BLUE=(64,156,232); CYAN=(92,208,232)
ORANGE=(244,150,52); YELLOW=(255,214,64); RED=(196,64,54); CREAM=(232,224,204)

class Cam:
    def __init__(self,t):
        for i in range(len(CAM)-1):
            if CAM[i][0] <= t <= CAM[i+1][0]:
                a,b=CAM[i],CAM[i+1]; break
        else:
            a,b=CAM[-2],CAM[-1]
        f=ease((t-a[0])/(b[0]-a[0]))
        self.az=math.radians(lerp(a[1],b[1],f))
        self.zoom=lerp(a[2],b[2],f)*U
        self.tx,self.ty=lerp(a[3],b[3],f),lerp(a[4],b[4],f)
        self.el=0.28
    def project(self,p):
        x,y,z=p[0]-self.tx,p[1]-self.ty,p[2]
        ca,sa=math.cos(self.az),math.sin(self.az)
        x,z=x*ca-z*sa,x*sa+z*ca
        ce,se=math.cos(self.el),math.sin(self.el)
        y,z=y*ce-z*se,y*se+z*ce
        s=self.zoom*(1+z*0.035)
        return (W/2+x*s,H*0.52-y*s)
    def depth(self,pts):
        return sum(p[0]*math.sin(self.az)+p[2]*math.cos(self.az) for p in pts)/len(pts)

class Scene:
    def __init__(self,cam): self.cam,self.faces,self.bunker_vis=cam,[],1.0
    def poly(self,pts,colour,layer=0,width=3):
        if len(colour)==3: colour=colour+(255,)
        self.faces.append((layer,self.cam.depth(pts),pts,colour,width))
    def box(self,cx,cy,cz,sx,sy,sz,colour,layer=0,alpha=255):
        x0,x1,y0,y1,z0,z1=cx-sx/2,cx+sx/2,cy-sy/2,cy+sy/2,cz-sz/2,cz+sz/2
        v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
           (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        for idx,f in [((0,1,2,3),0.68),((4,5,6,7),1.0),((0,1,5,4),0.5),
                      ((3,2,6,7),1.13),((0,3,7,4),0.84),((1,2,6,5),0.9)]:
            self.poly([v[i] for i in idx],shade(colour,f,alpha),layer)
    def flat(self,profile,z,colour,layer=1,width=3,alpha=255):
        self.poly([(x,y,z) for x,y in profile],shade(colour,1,alpha),layer,width)
    def disc(self,cx,cy,z,r,colour,layer=3,alpha=255,n=24):
        pts=[(cx+r*math.cos(2*math.pi*i/n),cy+r*math.sin(2*math.pi*i/n),z) for i in range(n)]
        self.poly(pts,shade(colour,1,alpha),layer)
    def cyl_y(self,cx,cy,cz,r,h,colour,layer=2,alpha=255,n=18):
        ring=[(cx+r*math.cos(2*math.pi*i/n),cz+r*math.sin(2*math.pi*i/n)) for i in range(n)]
        for i in range(n):
            a,b=ring[i],ring[(i+1)%n]
            f=0.72+0.4*abs(math.sin(2*math.pi*i/n))
            self.poly([(a[0],cy-h/2,a[1]),(b[0],cy-h/2,b[1]),(b[0],cy+h/2,b[1]),(a[0],cy+h/2,a[1])],
                      shade(colour,f,alpha),layer,width=2)
        self.poly([(x,cy+h/2,z) for x,z in ring],shade(colour,1.12,alpha),layer,width=2)
    def cyl_x(self,cx,cy,cz,r,length,colour,layer=2,alpha=255,n=14):
        ring=[(cy+r*math.cos(2*math.pi*i/n),cz+r*math.sin(2*math.pi*i/n)) for i in range(n)]
        for i in range(n):
            a,b=ring[i],ring[(i+1)%n]
            f=0.72+0.4*abs(math.cos(2*math.pi*i/n))
            self.poly([(cx-length/2,a[0],a[1]),(cx+length/2,a[0],a[1]),
                       (cx+length/2,b[0],b[1]),(cx-length/2,b[0],b[1])],
                      shade(colour,f,alpha),layer,width=2)
    def tube(self,a,b,colour,width=7,layer=4,alpha=255):
        self.faces.append((layer,self.cam.depth([a,b]),[a,b],shade(colour,1,alpha),width))
    def draw(self,img):
        d=ImageDraw.Draw(img,"RGBA")
        for layer,_,pts,colour,width in sorted(self.faces,key=lambda f:(f[0],f[1])):
            if 0 <= layer <= 7 and self.bunker_vis < 1.0:
                colour = colour[:3] + (int(colour[3]*self.bunker_vis),)
                if colour[3] <= 2: continue
            p=[self.cam.project(q) for q in pts]
            wdt=max(1,int(width*U))
            if len(p)==2:
                if colour[3]>200: d.line(p,fill=INK,width=wdt+int(4*U))
                d.line(p,fill=colour,width=wdt)
            else:
                d.polygon(p,fill=colour)
                if width and colour[3]>60:
                    d.line(p+[p[0]],fill=INK if colour[3]>200 else (20,23,28,colour[3]),
                           width=wdt,joint="curve")
        return d

# ---------------- background ----------------
def make_sky():
    img=Image.new("RGB",(W,H),(150,190,220)); d=ImageDraw.Draw(img)
    for y in range(H):
        f=y/H
        d.line([(0,y),(W,y)],fill=(int(126+74*f),int(172+52*f),int(214+26*f)))
    return img
SKY=make_sky(); rng=random.Random(11)
GRASS_PTS=[(rng.uniform(-7,7),rng.uniform(-2.5,4.5)) for _ in range(90)]
ROCKS=[(rng.uniform(-5.2,5.2),rng.uniform(-7.4,-0.4),rng.uniform(0.08,0.22)) for _ in range(26)]

def background(img,t,cam):
    d=ImageDraw.Draw(img,"RGBA")
    d.ellipse([W-300,90,W-130,260],fill=(255,226,140,255),outline=INK,width=int(3*U))
    for i in range(6):  # clouds, 60 s loop drift
        cx=((i*251+t*7)%(W+360))-180; cy=120+(i%3)*95
        for k in range(4):
            d.ellipse([cx+k*74-120,cy-42+(k%2)*20,cx+k*74+52,cy+52],fill=(248,250,252,238))
    for i in range(5):  # birds
        bx=((i*307+t*36)%(W+200))-100; by=300+(i%3)*70+math.sin(t*2+i)*10
        flap=math.sin(t*9+i*2)*10*U
        d.arc([bx-26*U,by-flap,bx,by+16*U],200,340,fill=(50,64,78,255),width=int(4*U))
        d.arc([bx,by-flap,bx+26*U,by+16*U],200,340,fill=(50,64,78,255),width=int(4*U))
    # rolling hills
    d.polygon([(0,760),(260,600),(560,720),(820,580),(W,700),(W,980),(0,980)],fill=(126,168,92,255))
    d.polygon([(0,860),(330,720),(680,840),(W,740),(W,1020),(0,1020)],fill=(104,152,78,255))
    return d

def tree(sc,x,z,s=1.0,layer=-1):
    sc.box(x,0.55*s,z,0.16*s,1.1*s,0.16*s,(110,78,50),layer=layer)
    for dx,dy,r in [(0,1.55,0.72),(-0.48,1.25,0.5),(0.48,1.28,0.52)]:
        pts=[(x+dx*s+r*s*math.cos(2*math.pi*i/16),dy*s+r*s*math.sin(2*math.pi*i/16),z) for i in range(16)]
        sc.poly(pts,shade((74,138,70),0.92+0.1*dx),layer)

# ---------------- timeline state ----------------
def state(t):
    s={}
    s['reveal']=ease((t-6)/7)*(1-ease((t-56.0)/2.8))
    s['explode']=bell(t,13.6,16.2,18.0,20.0)
    s['air']=bell(t,19.6,21.5,27.0,28.6)+bell(t,43.8,44.8,46.6,47.6)
    s['water_glow']=bell(t,27.6,29.2,34.6,36.0)+bell(t,46.8,47.8,49.8,50.8)
    s['energy_glow']=bell(t,30.0,31.6,34.6,36.0)+bell(t,50.0,51.0,53.2,54.2)
    s['hl_bed']=bell(t,36.2,37.0,38.2,39.0)
    s['hl_food']=bell(t,38.8,39.6,40.8,41.6)
    s['hl_comms']=bell(t,41.4,42.2,43.4,44.2)
    s['xray']=bell(t,43.8,45.4,53.0,54.6)
    s['dim']=bell(t,54.0,55.6,56.8,59.2)
    s['lights']=1-s['dim']
    return s

def glow_rect(d,cam,x,y,w,h,colour,alpha):
    if alpha<=0.02: return
    pts=[cam.project((x-w/2,y-h/2,1.45)),cam.project((x+w/2,y-h/2,1.45)),
         cam.project((x+w/2,y+h/2,1.45)),cam.project((x-w/2,y+h/2,1.45))]
    d.polygon(pts,fill=colour+(int(52*alpha),))
    d.line(pts+[pts[0]],fill=colour+(int(235*alpha),),width=int(7*U),joint="curve")

def build(t,cam):
    s=state(t); sc=Scene(cam)
    # soil volume (back) + grass surface + trees
    sc.box(0,-4.0,-0.25,17.0,8.0,3.1,SOIL_D,layer=-3)
    sc.poly([(-20,0,-6),(20,0,-6),(20,0,18),(-20,0,18)],shade(GRASS,1),layer=-2,width=1)
    for x,z,ts in [(-5.0,-2.6,1.25),(-3.9,-3.2,0.95),(4.5,-2.8,1.15),(5.6,-2.0,0.9),(3.6,-3.6,0.8)]:
        tree(sc,x,z,ts,layer=-1)
    # entrance shaft + ladder
    sc.box(-0.42,-0.58,0,0.12,1.2,1.0,CONCRETE_D,layer=1)
    sc.box(0.42,-0.58,0,0.12,1.2,1.0,CONCRETE_D,layer=1)
    for i in range(5):
        y=-0.18-i*0.24
        sc.tube((-0.24,y,0.32),(0.24,y,0.32),STEEL_D,width=5,layer=3)
    sc.tube((-0.24,0.02,0.32),(-0.24,-1.12,0.32),STEEL_D,width=5,layer=3)
    sc.tube((0.24,0.02,0.32),(0.24,-1.12,0.32),STEEL_D,width=5,layer=3)
    # bunker interior shell
    sc.flat([(-3.7,-4.08),(3.7,-4.08),(3.7,-1.18),(-3.7,-1.18)],-1.08,(206,198,178),layer=0,width=2)
    sc.box(0,-4.12,0,7.7,0.16,2.3,(150,146,138),layer=1)          # floor
    sc.box(0,-1.14,0,7.7,0.18,2.3,CONCRETE,layer=1)               # roof slab
    for dx in (-1.35,1.25):                                        # room dividers w/ doorway
        sc.box(dx,-3.86,0,0.13,0.44,2.1,CONCRETE_D,layer=2)
        sc.box(dx,-1.56,0,0.13,0.72,2.1,CONCRETE_D,layer=2)
    # ceiling lights
    for lx in (-2.5,0,2.45):
        sc.box(lx,-1.32,0.4,0.62,0.09,0.3,(255,238,170),layer=4,
               alpha=int(70+185*s['lights']))
    # ---- left room: ventilation + filter + crates ----
    sc.cyl_y(-2.95,-0.62,0,0.17,1.55,STEEL,layer=3)               # intake pipe to surface
    sc.box(-2.95,0.28,0,0.62,0.22,0.62,STEEL_D,layer=9)           # surface vent cap
    for i in range(3):
        sc.box(-2.95,0.28,0.33,0.5,0.05,0.03,INK[:3],layer=10)
    sc.cyl_x(0.0,-1.52,0.55,0.14,6.1,STEEL,layer=3)               # ceiling duct
    for vx in (-0.2,1.9):
        sc.box(vx,-1.78,0.55,0.44,0.34,0.4,STEEL_D,layer=3)
    sc.box(-2.95,-2.25,0.25,0.95,1.15,0.95,STEEL,layer=3)         # filter unit
    for i,col in enumerate([BLUE,(240,240,240),ORANGE]):
        sc.box(-2.95,-1.92-i*0.3,0.76,0.78,0.2,0.06,col,layer=4)
    sc.disc(-2.95,-2.78,0.76,0.27,(52,60,68),layer=4)             # fan
    for i in range(3):
        a=t*7+i*2.09
        sc.tube((-2.95,-2.78,0.79),(-2.95+0.23*math.cos(a),-2.78+0.23*math.sin(a),0.79),
                (190,200,208),width=6,layer=5)
    for i,(cx,cy) in enumerate([(-2.15,-3.72),(-1.72,-3.72),(-1.94,-3.28)]):
        sc.box(cx,cy,0.25,0.42,0.42,0.6,WOOD if i<2 else (120,132,96),layer=3)
    # ---- centre room: bunk beds, food shelf, comms desk ----
    for px in (-1.18,-0.28):
        sc.tube((px,-4.05,0.55),(px,-2.35,0.55),STEEL_D,width=6,layer=3)
    for by,blanket in [(-3.62,(84,128,178)),(-2.78,(196,110,84))]:
        sc.box(-0.73,by,0.25,1.05,0.2,0.85,CREAM,layer=3)
        sc.box(-0.58,by+0.13,0.28,0.72,0.09,0.88,blanket,layer=4)
        sc.box(-1.08,by+0.14,0.28,0.3,0.11,0.6,(250,250,248),layer=4)
    for px in (0.28,1.02):                                        # shelf uprights
        sc.tube((px,-4.05,0.45),(px,-2.15,0.45),WOOD,width=6,layer=3)
    can_cols=[RED,ORANGE,(96,168,96),BLUE,YELLOW,(170,96,170)]
    for si,sy in enumerate((-3.95,-3.35,-2.75)):
        sc.box(0.65,sy,0.45,0.86,0.08,0.55,WOOD,layer=3)
        for ci in range(4):
            sc.cyl_y(0.36+ci*0.2,sy+0.2,0.45,0.075,0.3,can_cols[(si*4+ci)%6],layer=4,n=10)
    sc.box(0.62,-3.98,0.75,0.95,0.1,0.55,WOOD,layer=4)            # desk (front, below shelf)
    sc.box(0.45,-3.68,0.78,0.52,0.42,0.34,(52,60,68),layer=5)     # radio
    sc.flat([(0.28,-3.82),(0.62,-3.82),(0.62,-3.54),(0.28,-3.54)],0.97,
            (120,232,190),layer=6,alpha=int(90+165*s['lights']))
    sc.tube((0.66,-3.5,0.7),(0.95,-2.75,0.7),INK[:3],width=4,layer=5)  # antenna
    sc.disc(0.82,-3.72,0.97,0.07,RED,layer=6,alpha=255 if int(t*2)%2 else 90)
    # surface antenna mast
    sc.tube((3.05,0,-0.6),(3.05,1.25,-0.6),STEEL_D,width=5,layer=9)
    sc.tube((2.78,1.0,-0.6),(3.32,1.0,-0.6),STEEL_D,width=4,layer=9)
    sc.disc(3.05,1.32,-0.6,0.09,RED,layer=9,alpha=255 if int(t*2)%2 else 80)
    # ---- right room: water tanks + battery rack ----
    for tx in (1.78,2.48):
        sc.cyl_y(tx,-3.18,0.15,0.34,1.75,(190,222,238),layer=3,alpha=105)
        sc.cyl_y(tx,-3.42,0.15,0.30,1.28,BLUE,layer=3,alpha=225)
        sc.cyl_y(tx,-2.24,0.15,0.36,0.14,STEEL_D,layer=4)
        sc.tube((tx,-2.2,0.15),(tx,-1.85,0.15),STEEL,width=6,layer=4)
    sc.tube((1.78,-1.85,0.15),(2.48,-1.85,0.15),STEEL,width=6,layer=4)
    sc.box(3.28,-3.05,0.2,0.62,2.0,0.8,STEEL_D,layer=3)           # battery cabinet
    for i in range(4):
        by=-3.78+i*0.48
        sc.box(3.28,by,0.63,0.48,0.36,0.06,(44,52,62),layer=4)
        lit=0.45+0.55*s['lights']*(0.7+0.3*math.sin(t*3+i))
        sc.disc(3.14,by+0.07,0.68,0.045,(110,232,130),layer=5,alpha=int(255*clamp(lit)))
        sc.disc(3.42,by+0.07,0.68,0.045,YELLOW,layer=5,alpha=int(255*clamp(lit)))
    # lightning bolt on cabinet
    sc.flat([(3.34,-2.28),(3.18,-2.62),(3.3,-2.62),(3.2,-2.92),(3.46,-2.56),(3.33,-2.56)],
            0.68,YELLOW,layer=5,alpha=int(120+135*clamp(s['energy_glow'])))
    # cables from batteries along ceiling
    sc.tube((3.28,-2.0,0.5),(3.28,-1.62,0.5),ORANGE,width=5,layer=4,
            alpha=int(90+165*clamp(s['energy_glow'])))
    sc.tube((3.28,-1.62,0.5),(-2.6,-1.62,0.5),ORANGE,width=5,layer=4,
            alpha=int(90+165*clamp(s['energy_glow'])))
    # ---- concrete shell: exploded panels + rebar ----
    ex=s['explode']*0.85; xray_a=int(255-150*s['xray'])
    sc.box(0,-1.08+ex,1.18,7.9,0.34,0.3,CONCRETE,layer=7,alpha=xray_a)     # roof panel
    sc.box(0,-4.22-ex,1.18,7.9,0.34,0.3,CONCRETE,layer=7,alpha=xray_a)     # floor panel
    sc.box(-3.82-ex,-2.65,1.18,0.34,3.4,0.3,CONCRETE,layer=7,alpha=xray_a) # left wall
    sc.box(3.82+ex,-2.65,1.18,0.34,3.4,0.3,CONCRETE,layer=7,alpha=xray_a)  # right wall
    if s['explode']>0.04:
        a=int(255*s['explode'])
        for i in range(13):  # rebar grid in roof/floor
            x=-3.6+i*0.6
            sc.tube((x,-1.24,1.05),(x,-0.94,1.05),ORANGE,width=4,layer=6,alpha=a)
            sc.tube((x,-4.38,1.05),(x,-4.08,1.05),ORANGE,width=4,layer=6,alpha=a)
        for i in range(6):   # rebar in side walls
            y=-3.9+i*0.52
            sc.tube((-3.98,y,1.05),(-3.66,y,1.05),ORANGE,width=4,layer=6,alpha=a)
            sc.tube((3.66,y,1.05),(3.98,y,1.05),ORANGE,width=4,layer=6,alpha=a)
        sc.tube((-3.8,-1.08,1.05),(3.8,-1.08,1.05),STEEL_D,width=5,layer=6,alpha=a)
        sc.tube((-3.8,-4.22,1.05),(3.8,-4.22,1.05),STEEL_D,width=5,layer=6,alpha=a)
    # ---- soil front cross-section with expanding cutaway hole ----
    rev=s['reveal']
    hw=lerp(0.45,4.05,rev); hh=lerp(0.12,1.66,rev); hcy=lerp(-0.25,-2.65,rev)
    soil_face=bell(t,5.0,7.0,56.8,59.0)  # cutaway face fades in/out for the loop
    soil_a=int(max(0,238*soil_face-35*s['xray']))
    z=1.62; ox,oy0,oy1=8.5,-10.5,0.0
    quads=[ [(-ox,oy0),(ox,oy0),(ox,hcy-hh),(-ox,hcy-hh)],                 # below hole
            [(-ox,hcy+hh),(ox,hcy+hh),(ox,oy1),(-ox,oy1)],                 # above hole
            [(-ox,hcy-hh),(-hw,hcy-hh),(-hw,hcy+hh),(-ox,hcy+hh)],         # left
            [(hw,hcy-hh),(ox,hcy-hh),(ox,hcy+hh),(hw,hcy+hh)] ]            # right
    for q in quads:
        sc.poly([(x,y,z) for x,y in q],shade(SOIL,1,soil_a),layer=8,width=2)
    for sy in (-0.75,-1.65,-2.55,-3.45,-4.35,-5.3,-6.25,-7.2):  # strata lines on soil border
        if hcy-hh < sy < hcy+hh:
            sc.tube((-ox,sy,z+0.01),(-hw,sy,z+0.01),SOIL_D,width=5,layer=9,alpha=soil_a)
            sc.tube((hw,sy,z+0.01),(ox,sy,z+0.01),SOIL_D,width=5,layer=9,alpha=soil_a)
        else:
            sc.tube((-ox,sy,z+0.01),(ox,sy,z+0.01),SOIL_D,width=5,layer=9,alpha=soil_a)
    for rx,ry,rr in ROCKS:
        if abs(rx)<hw+0.15 and hcy-hh-0.15<ry<hcy+hh+0.15: continue
        sc.disc(rx,ry,z+0.02,rr,(138,128,116),layer=9,alpha=soil_a,n=9)
    # grass tufts on surface
    for gx,gz in GRASS_PTS:
        sway=math.sin(t*1.6+gx*3)*0.05
        sc.tube((gx,0,gz),(gx+sway,0.17,gz),(74,138,66),width=3,layer=9)
    # dirt patch, stepping stones and flowers around the hatch
    patch=[(1.05*math.cos(2*math.pi*i/20),0.012,0.85*math.sin(2*math.pi*i/20)) for i in range(20)]
    sc.poly(patch,shade((150,120,84),1),layer=8,width=2)
    for i,(sx,sz) in enumerate([(0.15,1.25),(-0.12,1.95),(0.18,2.7),(-0.1,3.5)]):
        sc.poly([(sx+0.24*math.cos(2*math.pi*i/14),0.02,sz+0.15*math.sin(2*math.pi*i/14)) for i in range(14)],shade((168,164,152),1),layer=8,width=2)
    for i,(gx,gz) in enumerate(GRASS_PTS[::6]):
        sc.disc(gx,0.16,gz,0.055,[YELLOW,(240,140,170),(250,250,250)][i%3],layer=9,n=8)
    # ---- hatch on surface ----
    sc.box(0,0.07,0,1.25,0.14,1.05,STEEL_D,layer=10)
    sc.box(0,0.19,0,1.08,0.12,0.9,STEEL,layer=10)
    for i in range(4):
        sc.box(-0.42+i*0.28,0.13,0.54,0.14,0.1,0.03,YELLOW if i%2 else INK[:3],layer=11)
    ring=[(0.3*math.cos(2*math.pi*i/18),0.3,0.3*math.sin(2*math.pi*i/18)) for i in range(18)]
    for i in range(18):
        sc.tube(ring[i],ring[(i+1)%18],STEEL_D,width=6,layer=11)
    sc.tube((-0.3,0.3,0),(0.3,0.3,0),STEEL_D,width=5,layer=11)
    sc.tube((0,0.3,-0.3),(0,0.3,0.3),STEEL_D,width=5,layer=11)
    sc.bunker_vis=clamp(s['reveal']*1.6)
    return sc,s

AIR_PATH=[(-2.95,0.45,0.55),(-2.95,-1.52,0.55),(2.85,-1.52,0.55)]
def path_point(path,f):
    segs=[math.dist(path[i],path[i+1]) for i in range(len(path)-1)]
    d=f*sum(segs)
    for i,ln in enumerate(segs):
        if d<=ln:
            k=d/ln if ln else 0
            return tuple(lerp(path[i][j],path[i+1][j],k) for j in range(3))
        d-=ln
    return path[-1]

def overlay(img,t,cam,s):
    d=ImageDraw.Draw(img,"RGBA")
    # airflow particles
    air_a=clamp(s['air'])
    if air_a>0.03:
        for i in range(30):
            f=(t*0.14+i/30)%1.0
            p=cam.project(path_point(AIR_PATH,f)); r=(7+5*math.sin(i*7))*U
            d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=BLUE+(int(215*air_a),))
            d.ellipse([p[0]-r*0.45,p[1]-r*0.45,p[0]+r*0.45,p[1]+r*0.45],fill=(220,242,255,int(230*air_a)))
    # water bubbles
    if s['water_glow']>0.03:
        for i in range(16):
            tx=1.78 if i%2 else 2.48
            f=(t*0.25+i/16)%1.0
            p=cam.project((tx+math.sin(i*9)*0.16,-4.0+f*1.15,0.52)); r=6*U
            d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=(220,246,255,int(210*clamp(s['water_glow']))))
    # sequential highlights / system glows
    glow_rect(d,cam,-0.73,-3.15,1.35,1.85,YELLOW,s['hl_bed'])
    glow_rect(d,cam,0.65,-3.25,1.15,1.95,YELLOW,s['hl_food'])
    glow_rect(d,cam,0.55,-3.72,1.25,0.95,YELLOW,s['hl_comms'])
    glow_rect(d,cam,-2.95,-2.25,1.25,1.5,BLUE,clamp(s['air'])*0.9)
    glow_rect(d,cam,2.13,-3.15,1.75,2.15,CYAN,clamp(s['water_glow']))
    glow_rect(d,cam,3.28,-3.05,0.95,2.3,ORANGE,clamp(s['energy_glow']))
    # ceiling light glow / final dim
    if s['lights']>0.05 and s['reveal']>0.5:
        for lx in (-2.5,0,2.45):
            p=cam.project((lx,-1.45,0.7)); r=95*U*s['lights']
            d.ellipse([p[0]-r,p[1]-r*0.55,p[0]+r,p[1]+r*0.55],fill=(255,240,180,int(34*s['lights'])))
    if s['dim']>0.02:
        d.rectangle([0,0,W,H],fill=(4,6,12,int(165*s['dim'])))
    return img

def frame(t):
    img=SKY.copy(); cam=Cam(t)
    background(img,t,cam)
    sc,s=build(t,cam); sc.draw(img)
    return overlay(img,t,cam,s)

if __name__=="__main__":
    proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
        "-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",
        "-crf","20","-movflags","+faststart",OUT],stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
    for i in range(FPS*SECONDS):
        proc.stdin.write(frame(i/FPS).tobytes())
        if i%(FPS*5)==0: print(f"{i//FPS}s rendered",flush=True)
    proc.stdin.close(); proc.wait(); print(OUT)
