"""Tornado Truck: original code-built 3D explainer.

Geometry, colours, camera moves, animation timing and captions are all code.
Render: 720x1280, 24 fps, 60 s. No voice baked in (add in CapCut).
"""
import math, random, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SECONDS = 720, 1280, 24, 60
OUT = "tornado-truck-explainer.mp4"  # written next to where you run the script
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_fonts = {}
def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT, size)
    return _fonts[size]

SCENES = [
    ("TORNADO TRUCK", "This pickup is about to sit inside a tornado. First, it needs armour."),
    ("IMPACT!", "But flying wood hits like bullets, and thin metal folds like a crushed can."),
    ("STEEL CAGE", "A steel cage spreads every impact, then thick plates lock over the body."),
    ("LAYERED WINDOWS", "Glass is the weak point, so layered bulletproof windows replace it."),
    ("ROOF CAMERA", "Now the driver can barely see, so a roof camera becomes the truck's eyes."),
    ("TOO HEAVY", "All that steel makes it incredibly heavy, and the normal engine struggles."),
    ("×2 POWER", "A stronger tuned engine gives it the power to move again."),
    ("6 WHEELS", "A third axle spreads the load across six wheels."),
    ("LIFT DANGER", "But wind can still get underneath and flip it like an umbrella."),
    ("SIDE SKIRTS", "So the body drops flat, and side skirts seal the gap."),
    ("ANCHOR SPIKES", "Four ground spikes bite into the earth and hold it in place."),
    ("250 MPH TEST", "Now a 250-mile-per-hour tornado can rage around it — and the truck stays put."),
]
# camera keyframes per scene boundary: (azimuth deg, zoom, target x, target y)
CAM = [(-28,118,0,1.0),(16,132,0.3,1.0),(-22,122,0,1.05),(12,165,0.25,1.45),
       (-14,140,0.2,1.55),(18,122,0,0.95),(-24,120,0,0.9),(14,126,-0.3,0.85),
       (-18,122,0,0.9),(12,128,0,0.75),(-14,142,0.4,0.6),(-20,112,0,1.0)]

def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def ease(t): t = clamp(t); return t*t*(3-2*t)
def lerp(a, b, t): return a + (b-a)*t
def shade(c, f): return tuple(max(0, min(255, int(v*f))) for v in c)

RED=(198,50,43); STEEL=(140,152,160); STEEL_D=(96,108,118); DARK=(46,52,60)
GLASS=(158,208,228); YELLOW=(255,214,64); WHITE=(255,255,255); INK=(18,20,26)

class Cam:
    def __init__(self, t):
        i = min(int(t//5), 11); local = t - i*5
        f = ease(local/1.1)  # move into the scene framing, then hold + drift
        a, b = CAM[max(i-1,0)], CAM[i]
        self.az = math.radians(lerp(a[0], b[0], f) + 8*local/5)
        self.zoom = lerp(a[1], b[1], f)
        self.tx, self.ty = lerp(a[2], b[2], f), lerp(a[3], b[3], f)
        self.el = 0.30
    def project(self, p):
        x, y, z = p[0]-self.tx, p[1]-self.ty, p[2]
        ca, sa = math.cos(self.az), math.sin(self.az)
        x, z = x*ca - z*sa, x*sa + z*ca
        ce, se = math.cos(self.el), math.sin(self.el)
        y, z = y*ce - z*se, y*se + z*ce
        s = self.zoom * (1 + z*0.04)
        return (W/2 + x*s, H*0.50 - y*s)
    def depth(self, pts):
        return sum(p[0]*math.sin(self.az) + p[2]*math.cos(self.az) for p in pts)/len(pts)

class Scene:
    def __init__(self, cam):
        self.cam, self.faces = cam, []
    def poly(self, pts, colour, layer=0, outline=INK, width=3):
        self.faces.append((layer, self.cam.depth(pts), pts, colour, outline, width))
    def box(self, cx, cy, cz, sx, sy, sz, colour, layer=0):
        x0,x1,y0,y1,z0,z1 = cx-sx/2,cx+sx/2,cy-sy/2,cy+sy/2,cz-sz/2,cz+sz/2
        v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        for idx,f in [((0,1,2,3),0.7),((4,5,6,7),1.0),((0,1,5,4),0.52),
                      ((3,2,6,7),1.14),((0,3,7,4),0.84),((1,2,6,5),0.9)]:
            self.poly([v[i] for i in idx], shade(colour,f), layer)
    def prism(self, profile, width, colour, layer=0, dy=0.0, dx=0.0, roll=0.0):
        """Extrude an (x,y) side profile along z. roll rotates around x-axis."""
        def pt(x, y, z):
            y2 = y + dy
            if roll:
                c, s = math.cos(roll), math.sin(roll)
                y2, z = 0.45 + (y2-0.45)*c - z*s, (y2-0.45)*s + z*c
            return (x+dx, y2, z)
        near = [pt(x,y,width/2) for x,y in profile]
        far  = [pt(x,y,-width/2) for x,y in profile]
        self.poly(far, shade(colour,0.68), layer)
        n = len(profile)
        for i in range(n):
            a, b = profile[i], profile[(i+1)%n]
            f = 1.12 if b[1] >= a[1] and abs(b[0]-a[0]) > abs(b[1]-a[1]) else 0.88
            self.poly([far[i], far[(i+1)%n], near[(i+1)%n], near[i]], shade(colour,f), layer)
        self.poly(near, colour, layer)
    def flat(self, profile, z, colour, layer=1, dy=0.0, dx=0.0, roll=0.0, width=3):
        pts=[]
        for x,y in profile:
            y2=y+dy; zz=z
            if roll:
                c,s=math.cos(roll),math.sin(roll)
                y2,zz=0.45+(y2-0.45)*c-zz*s,(y2-0.45)*s+zz*c
            pts.append((x+dx,y2,zz))
        self.poly(pts, colour, layer, width=width)
    def wheel(self, cx, cy, cz, r=0.44, layer=2):
        n=24
        ring=[(cx+r*math.cos(2*math.pi*i/n), cy+r*math.sin(2*math.pi*i/n)) for i in range(n)]
        for i in range(n):
            a,b=ring[i],ring[(i+1)%n]
            self.poly([(a[0],a[1],cz-0.14),(b[0],b[1],cz-0.14),(b[0],b[1],cz+0.14),(a[0],a[1],cz+0.14)],(32,34,40),layer)
        self.poly([(x,y,cz+0.14) for x,y in ring],(42,44,52),layer)
        hub=[(cx+0.19*math.cos(2*math.pi*i/n),cy+0.19*math.sin(2*math.pi*i/n),cz+0.16) for i in range(n)]
        self.poly(hub,(185,192,198),layer)
        cap=[(cx+0.07*math.cos(2*math.pi*i/n),cy+0.07*math.sin(2*math.pi*i/n),cz+0.17) for i in range(n)]
        self.poly(cap,(90,98,106),layer)
    def tube(self, a, b, colour, width=9, layer=3):
        self.faces.append((layer, self.cam.depth([a,b]), [a,b], colour, INK, width))
    def draw(self, img):
        d=ImageDraw.Draw(img)
        for _,_,pts,colour,outline,width in sorted(self.faces, key=lambda f:(f[0],f[1])):
            p=[self.cam.project(q) for q in pts]
            if len(p)==2:
                d.line(p, fill=outline, width=width+5)
                d.line(p, fill=colour, width=width)
            else:
                # PIL wide polygon outlines are very slow; fill + line is ~20x faster
                d.polygon(p, fill=colour)
                if width:
                    d.line(p + [p[0]], fill=outline, width=width, joint="curve")
        return d

# ---------- background ----------
def make_sky():
    img=Image.new("RGB",(W,H),(110,140,160)); d=ImageDraw.Draw(img)
    for y in range(H):
        f=y/H
        d.line([(0,y),(W,y)],fill=(int(78+58*f),int(104+52*f),int(130+42*f)))
    return img
SKY=make_sky()
rng=random.Random(7)
RAIN=[(rng.random(),rng.random()) for _ in range(110)]
DEBRIS=[(rng.random(),rng.random(),rng.uniform(0.5,1.4)) for _ in range(26)]

def background(img, t, tornado=0.0):
    d=ImageDraw.Draw(img,"RGBA")
    # storm clouds
    for i in range(7):
        cx=((i*173 + t*14) % (W+260))-130; cy=70+(i%3)*58
        for k in range(4):
            d.ellipse([cx+k*52-90,cy-34+(k%2)*16,cx+k*52+40,cy+42],fill=(58,70,86,235))
    # distant barn + silo (left), hay bales (right)
    d.rectangle([30,478,150,606],fill=(128,62,54,255))
    d.polygon([(22,480),(90,420),(158,480)],fill=(88,48,44,255))
    d.rectangle([70,532,110,606],fill=(70,40,36,255))
    d.rectangle([166,430,202,606],fill=(150,156,160,255))
    d.ellipse([166,410,202,448],fill=(110,116,122,255))
    for bx,by in [(586,592),(662,612)]:
        d.ellipse([bx-44,by-30,bx+44,by+30],fill=(206,172,92,255),outline=INK,width=3)
        d.arc([bx-28,by-20,bx+28,by+20],0,360,fill=(160,128,62,255),width=3)
    if tornado>0:
        cx=360+math.sin(t*1.7)*26; top,bot=170,830
        for i in range(70):
            f=i/69; y=lerp(top,bot,f); w=lerp(265,34,f**0.8)*tornado
            off=math.sin(t*6+i*0.55)*16*(1-f)
            d.ellipse([cx-w+off,y-13,cx+w+off,y+13],fill=(82,96,110,int(150-55*f)))
        for i in range(14):
            f=i/13; y=lerp(top+30,bot-40,f); w=lerp(240,44,f)*tornado
            d.arc([cx-w,y-20,cx+w,y+20],start=(t*160+i*40)%360,end=(t*160+i*40)%360+150,fill=(150,164,176,170),width=5)
        for a,b,sp in DEBRIS:
            ang=t*2.6*sp+a*6.28; rad=60+b*190
            x=cx+math.cos(ang)*rad; y=280+b*500+math.sin(ang*1.3)*26
            d.rectangle([x-9,y-4,x+9,y+4],fill=(120,88,58,255))
    return d

def arrows(d, pts_list, colour):
    for (x1,y1,x2,y2) in pts_list:
        d.line([(x1,y1),(x2,y2)],fill=colour,width=9)
        ang=math.atan2(y2-y1,x2-x1)
        for da in (2.65,-2.65):
            d.line([(x2,y2),(x2+24*math.cos(ang+da),y2+24*math.sin(ang+da))],fill=colour,width=9)

# ---------- truck state from timeline ----------
def state(t):
    s={}
    s['armour']=ease((t-1.2)/3.0)                       # plates fly in
    s['dent']=ease((t-6.0)/1.2)*(1-ease((t-9.4)/0.6))  # impact scene
    s['cage']=ease((t-10.4)/2.6)
    s['thick']=ease((t-13.0)/1.8)
    s['layers']=ease((t-15.4)/3.2)
    s['turret']=ease((t-20.4)/2.0)
    s['heavy']=ease((t-25.4)/2.0)*(1-ease((t-30.2)/1.6))
    s['power']=ease((t-30.4)/2.4)
    s['axle']=ease((t-35.4)/2.4)
    s['lift']=ease((t-40.4)/2.2)*(1-ease((t-45.0)/1.4))
    s['drop']=ease((t-45.4)/2.2)
    s['skirt']=ease((t-47.2)/2.0)
    s['spikes']=ease((t-50.4)/2.6)
    s['storm']=ease((t-54.2)/2.6)
    s['shake']=math.sin(t*38)*0.035*s['dent'] + math.sin(t*30)*0.012*s['storm']
    s['body_dy']= -0.13*s['heavy'] -0.30*s['drop'] + 0.22*s['lift']
    s['roll']=0.16*s['lift']
    s['drive']=0.35*math.sin(clamp((t-31)/3.4)*math.pi) if 31<t<34.4 else 0.0
    return s

BODY=[(-2.25,0.55),(-2.25,1.28),(-0.58,1.28),(-0.46,1.98),(0.52,1.98),
      (1.06,1.26),(2.14,1.16),(2.28,0.82),(2.28,0.55)]
WINDOW=[(-0.26,1.80),(0.36,1.80),(0.72,1.38),(-0.26,1.38)]

def build(t, cam):
    s=state(t); sc=Scene(cam); dy=s['body_dy']; dx=s['shake']+s['drive']; roll=s['roll']
    # ground, road, dashes, fence
    sc.poly([(-11,0,-4.5),(11,0,-4.5),(11,0,10),(-11,0,10)],(94,142,74),layer=-6,width=1)
    sc.poly([(-11,0.02,-1.35),(11,0.02,-1.35),(11,0.02,1.35),(-11,0.02,1.35)],(70,73,80),layer=-5,width=1)
    dash_off=(t*1.4 if 31<t<34.4 else 0)%1.6
    for i in range(-5,6):
        x=i*1.6-dash_off
        sc.poly([(x,0.035,-0.07),(x+0.8,0.035,-0.07),(x+0.8,0.035,0.07),(x,0.035,0.07)],(232,220,150),layer=-4,width=1)
    for i in range(-4,5):
        sc.box(i*1.05,0.5,-1.95,0.09,1.0,0.09,(104,78,52),layer=-3)
    sc.tube((-4.4,0.82,-1.95),(4.4,0.82,-1.95),(104,78,52),width=5,layer=-3)
    sc.tube((-4.4,0.45,-1.95),(4.4,0.45,-1.95),(104,78,52),width=5,layer=-3)

    # far wheels, chassis, body
    wheel_xs=[-1.45,1.45]+([-0.35] if s['axle']>0 else [])
    for x in (-1.45,1.45): sc.wheel(x+dx,0.44,-0.72,layer=0)
    if s['axle']>0: sc.wheel(-0.35+dx,0.44+(1-s['axle'])*1.5,-0.72,layer=0)
    sc.box(dx,0.52+dy*0.5,0,4.5,0.24,1.34,DARK,layer=0)
    sc.prism(BODY,1.45,RED,layer=1,dy=dy,dx=dx,roll=roll)
    # bed interior + door + details on near side
    sc.flat([(-2.12,1.28),(-0.66,1.28),(-0.66,1.06),(-2.12,1.06)],0.74,shade(RED,0.72),dy=dy,dx=dx,roll=roll)
    sc.flat(WINDOW,0.74,GLASS,dy=dy,dx=dx,roll=roll)
    sc.tube((0.06+dx,1.84+dy,0.76),(0.06+dx,1.34+dy,0.76),INK,width=5,layer=3)
    sc.flat([(-0.42,1.28),(0.86,1.28),(0.86,0.62),(-0.42,0.62)],0.735,shade(RED,0.94),dy=dy,dx=dx,roll=roll,width=2)
    sc.box(0.62+dx,1.14+dy,0.78,0.26,0.07,0.06,DARK,layer=3)          # handle
    sc.box(2.30+dx,0.94+dy,0.42,0.08,0.22,0.34,(255,226,130),layer=3) # headlight
    sc.box(2.30+dx,0.94+dy,-0.42,0.08,0.22,0.34,(255,226,130),layer=3)
    sc.box(-2.30+dx,0.92+dy,0.45,0.08,0.2,0.3,(150,30,28),layer=3)    # tail light
    sc.box(0.95+dx,1.32+dy,0.86,0.08,0.3,0.22,DARK,layer=3)           # mirror

    # armour plates fly in (scene 1), stay for the rest
    a=s['armour']
    if a>0:
        lift=(1-a)*2.6; out=(1-a)*1.6
        sc.box(-1.4+dx,1.38+dy+lift,0,1.85,0.15,1.66,STEEL,layer=2)     # bed roof
        sc.box(0.02+dx,2.06+dy+lift,0,1.25,0.15,1.62,STEEL,layer=2)     # cab roof
        sc.box(dx,0.86+dy,0.84+out,4.62,0.64,0.12,STEEL,layer=2)        # side plate
        sc.box(dx,1.22+dy,0.86+out,4.62,0.09,0.13,RED,layer=2)         # red stripe
        for sx in (-1.55,0.0,1.55):
            sc.tube((sx+dx,0.56+dy,0.91+out),(sx+dx,1.16+dy,0.91+out),STEEL_D,width=4,layer=3)
        sc.box(2.38+dx+out,0.92+dy,0,0.13,0.92,1.58,STEEL,layer=2)      # nose plate
        sc.box(-2.38+dx-out,0.95+dy,0,0.13,0.95,1.58,STEEL,layer=2)     # rear plate
    # dented thin panel during impact scene
    if s['dent']>0:
        d=s['dent']
        sc.flat([(-0.9,1.22),(0.5,1.22),(0.5,0.66),(-0.9,0.66)],0.93,shade(STEEL,1-0.35*d),dy=dy,dx=dx,width=2)
        for cx,cy in [(-0.5,0.95),(-0.05,0.85),(0.25,1.05)]:
            sc.flat([(cx-0.16*d,cy),(cx,cy+0.13*d),(cx+0.16*d,cy),(cx,cy-0.13*d)],0.95,STEEL_D,dy=dy,dx=dx,width=2)
    # steel cage builds segment by segment
    if s['cage']>0:
        segs=[]
        for z in (0.86,-0.86):
            segs += [((-2.3,0.6,z),(-2.3,2.12,z)),((-0.55,0.6,z),(-0.55,2.12,z)),
                     ((0.62,0.6,z),(0.62,2.12,z)),((2.34,0.6,z),(2.34,1.3,z)),
                     ((-2.3,2.12,z),(0.62,2.12,z)),((-2.3,1.34,z),(2.34,1.34,z))]
        segs += [((-2.3,2.12,-0.86),(-2.3,2.12,0.86)),((0.62,2.12,-0.86),(0.62,2.12,0.86)),
                 ((-0.55,2.12,-0.86),(-0.55,2.12,0.86))]
        show=int(s['cage']*len(segs)+0.999)
        for p,q in segs[:show]:
            sc.tube((p[0]+dx,p[1]+dy,p[2]),(q[0]+dx,q[1]+dy,q[2]),STEEL_D,width=6,layer=4)
    # thick plates + rivets over the cage
    if s['thick']>0:
        k=s['thick']
        sc.box(dx,0.90+dy,0.96,4.7,0.72*k+0.01,0.14,STEEL_D,layer=3)
        sc.box(-0.85+dx,2.18+dy,0,3.1,0.14,1.78,STEEL_D,layer=3)
        if k>0.7:
            for i in range(9):
                x=-2.05+i*0.51+dx
                sc.flat([(x-0.045,1.28),(x+0.045,1.28),(x+0.045,1.19),(x-0.045,1.19)],1.04,DARK,dy=dy,width=1)
    # layered windows slide in
    if s['layers']>0:
        for i in range(3):
            p=ease(s['layers']*1.6-i*0.3)
            if p<=0: continue
            off=(1-p)*1.1
            sc.flat([(x+off,y) for x,y in WINDOW],0.88+i*0.07,shade(GLASS,1-i*0.16),dy=dy,dx=dx,layer=4)
    # roof camera turret
    if s['turret']>0:
        rise=(1-s['turret'])*0.9
        sc.box(0.05+dx,2.48+dy-rise,0,0.66,0.44,0.66,DARK,layer=4)
        yaw=math.sin(t*1.4)*0.5
        lx=0.05+dx+math.cos(yaw)*0.48; lz=math.sin(yaw)*0.48
        sc.tube((0.05+dx,2.52+dy-rise,0),(lx,2.52+dy-rise,lz),INK,width=16,layer=5)
        sc.box(lx,2.52+dy-rise,lz,0.2,0.2,0.2,(30,34,42),layer=5)
    # side skirts unfold to the road
    if s['skirt']>0:
        h=0.62*s['skirt']
        sc.box(dx,0.62-h/2,0.88,4.66,h,0.1,STEEL_D,layer=3)
        sc.box(dx,0.62-h/2,-0.88,4.66,h,0.1,shade(STEEL_D,0.8),layer=0)
    # anchor spikes drive into the ground
    if s['spikes']>0:
        for x,z in [(-1.75,0.8),(1.75,0.8),(-1.75,-0.8),(1.75,-0.8)]:
            top=0.62; bot=lerp(0.62,-0.55,s['spikes'])
            sc.tube((x+dx,top,z),(x+dx+0.12,bot,z),STEEL_D,width=13,layer=4)
            sc.tube((x+dx+0.12,bot,z),(x+dx+0.2,bot-0.22*s['spikes'],z),DARK,width=7,layer=4)
    # near wheels last so they sit over plates/skirts
    for x in (-1.45,1.45): sc.wheel(x+dx,0.44+0.20*s['lift'],0.72,layer=6)
    if s['axle']>0: sc.wheel(-0.35+dx,0.44+(1-s['axle'])*1.5,0.72,layer=6)
    return sc,s

def overlay(img,t,cam,s):
    d=ImageDraw.Draw(img,"RGBA")
    scene=min(int(t//5),11); label,script=SCENES[scene]; local=t-scene*5
    # scene-specific 2D cues
    if scene==1:  # debris streaks hitting the side
        for i in range(9):
            f=((t*1.5+i/9)%1.0); x=lerp(780,470,f); y=590+i*30+math.sin(i*7)*16
            d.line([(x,y),(x+74,y-16)],fill=(122,90,58,255),width=8)
    if scene==4 and s['turret']>0.6:  # camera view cone
        p=cam.project((0.55,2.52,0))
        d.polygon([p,(W-30,760),(W-190,900)],fill=(255,236,150,70))
    if scene==5:  # weight arrows
        arrows(d,[(180,330,180,470),(360,300,360,450),(540,330,540,470)],(232,76,60,255))
    if scene==6:  # power gauge + exhaust
        d.rounded_rectangle([150,930,570,982],radius=24,fill=(30,34,42,230),outline=WHITE,width=3)
        d.rounded_rectangle([158,938,158+404*s['power'],974],radius=18,fill=(94,196,96,255))
        for i in range(6):
            f=((t*1.2+i/6)%1.0); x=86-f*70; y=742-f*44; r=12+f*26
            d.ellipse([x-r,y-r,x+r,y+r],fill=(205,212,218,int(170*(1-f))))
    if scene==8:  # wind under the body
        arrows(d,[(40,806,250,776),(30,856,280,830),(470,806,690,776)],(190,224,244,255))
    if scene==10 and s['spikes']>0.7:  # soil cracks
        for cx in (120,600):
            for ang in (0.4,1.1,1.9,2.7):
                d.line([(cx,815),(cx+math.cos(ang)*74,815+abs(math.sin(ang))*30)],fill=(70,52,34,255),width=5)
    # rain (heavier in the storm)
    n=int(46+64*s['storm'])
    for i in range(n):
        a,b=RAIN[i]; x=(a*(W+80)+t*190)%(W+80)-40; y=(b*(H+60)+t*620)%(H+60)-30
        d.line([(x,y),(x-11,y+30)],fill=(214,230,240,150),width=3)
    # label with pop-in
    pop=1+0.22*math.exp(-local*7)*math.sin(local*16)
    lf=font(max(30,int(56*pop)))
    d.text((W/2,118),label,font=lf,anchor="mm",fill=YELLOW,stroke_width=5,stroke_fill=INK)
    # progress bar
    d.rectangle([0,0,W,8],fill=(0,0,0,90)); d.rectangle([0,0,W*t/SECONDS,8],fill=YELLOW)
    # captions: wrapped, active word highlighted
    words=script.split(); lines=textwrap.wrap(script,width=30)
    active=int(clamp(local/5)*len(words))
    cf=font(35); line_h=46; box_h=len(lines)*line_h+30; y0=H-box_h-34
    d.rounded_rectangle([26,y0,W-26,H-24],radius=22,fill=(10,12,16,205))
    idx=0
    for li,line in enumerate(lines):
        lw=line.split(); widths=[d.textlength(w+" ",font=cf) for w in lw]
        x=W/2-sum(widths)/2; y=y0+16+li*line_h
        for w,ww in zip(lw,widths):
            col=YELLOW if idx==active else WHITE
            d.text((x,y),w,font=cf,fill=col,stroke_width=2,stroke_fill=INK)
            x+=ww; idx+=1
    return img

def frame(t):
    img=SKY.copy(); s=state(t)
    background(img,t,tornado=s['storm'])
    cam=Cam(t); sc,_=build(t,cam); sc.draw(img)
    return overlay(img,t,cam,s)

if __name__=="__main__":
    proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
        "-r",str(FPS),"-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-crf","19",
        "-movflags","+faststart",OUT],stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
    for i in range(FPS*SECONDS):
        proc.stdin.write(frame(i/FPS).tobytes())
        if i%240==0: print(f"{i//FPS}s rendered",flush=True)
    proc.stdin.close(); proc.wait(); print(OUT)
