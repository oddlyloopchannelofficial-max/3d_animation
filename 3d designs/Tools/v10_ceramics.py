"""Hand-drawn radial profiles in millimetres. Y grows from the foot to the lip."""
from mesh import *
from scipy.interpolate import PchipInterpolator
from numpy import pi,sin,cos
# name, glaze, handles, wall thickness, height:radius
profiles="""Espresso jade 1 3 0:19 4:19 8:22 35:29 53:31
Breakfast_mug sea 1 4 0:33 4:33 8:38 25:41 86:40 96:42
Tea_cup ivory 1 3 0:21 6:22 11:31 32:44 58:49 62:51
Cappuccino rust 1 4 0:25 6:25 12:34 31:45 60:47 68:45
Tankard midnight 1 5 0:46 5:48 13:44 28:45 118:36 132:40
Soup_crock ochre 2 5 0:40 8:41 20:59 52:66 69:62 74:65
Bouillon sea 2 3 0:35 5:35 15:48 42:58 54:59
Punch_bowl jade 0 6 0:74 10:73 19:105 56:141 122:165 135:171
Rice_bowl ivory 0 4 0:26 8:26 13:33 45:58 63:62
Noodle_bowl midnight 0 5 0:40 8:40 19:56 62:94 85:97 89:101
Salad_bowl rust 0 6 0:63 6:64 19:92 64:122 101:131
Mixing_bowl ochre 0 5 0:61 6:63 31:89 76:105 112:117 117:123
Dip_bowl sea 0 3 0:20 4:20 9:29 22:38 32:40
Ramekin ivory 0 4 0:37 4:37 8:41 32:42 35:45 42:45
Tea_saucer jade 0 3 0:30 4:31 6:38 10:54 16:73 19:76
Dinner_plate midnight 0 4 0:73 5:73 8:94 16:113 23:137
Pasta_plate ivory 0 4 0:54 5:54 9:63 23:83 36:99 39:122
Side_plate rust 0 3 0:42 4:42 7:58 14:87 16:95
Serving_platter sea 0 5 0:108 6:108 11:134 17:163 26:177 31:179
Incense_dish ochre 0 3 0:18 5:18 8:23 11:52 16:56
Bud_vase sea 0 3 0:19 5:20 29:33 52:29 95:10 121:11
Pear_vase ivory 0 4 0:35 6:36 37:57 68:58 138:24 175:17 193:22
Moon_flask midnight 2 5 0:43 8:45 76:96 108:100 177:69 201:22 224:25
Trumpet_vase jade 0 5 0:45 7:47 20:37 106:29 204:41 241:72
Gourd_vase rust 0 4 0:37 8:40 68:76 135:37 179:51 232:16 245:18
Bottle_vase ochre 0 4 0:39 6:40 97:47 133:41 155:17 201:15 208:19
Lotus_vase ivory 0 5 0:54 8:55 24:45 86:92 142:76 157:59 189:73
Ball_vase sea 0 4 0:36 5:37 32:64 68:72 109:58 132:32
Brush_pot midnight 0 5 0:42 8:42 14:44 112:45 128:48
Orchid_pot jade 0 6 0:48 7:47 15:51 103:73 112:81 126:80
Terracotta_planter rust 0 8 0:66 9:67 123:95 131:103 155:104
Bonsai_dish ochre 0 6 0:86 9:87 16:108 38:124 61:126 66:134
Water_matka rust 0 7 0:65 13:68 68:125 146:139 219:104 249:56 271:64 278:70
Milk_churn ivory 2 6 0:77 9:79 25:87 172:94 213:60 247:54 260:61
Oil_cruet jade 1 4 0:34 9:38 95:47 143:27 155:16 207:12 216:17
Amphora rust 2 6 0:29 18:36 86:78 176:105 234:95 271:44 326:40 342:51
Storage_jar midnight 0 6 0:66 11:67 84:102 137:98 172:71 191:74
Honey_pot ochre 0 4 0:40 6:40 45:62 73:58 89:41 96:46
Spice_jar sea 0 3 0:22 4:23 10:29 43:31 62:23 73:25
Mortar jade 0 12 0:49 9:50 18:47 39:72 78:79 89:80
Egg_cup ivory 0 3 0:23 5:24 10:12 19:10 27:19 51:23 57:24
Goblet midnight 0 4 0:34 5:35 12:14 22:9 67:9 82:31 109:43 141:38
Pedestal_bowl sea 0 5 0:56 7:56 17:38 52:32 70:74 97:113 111:121
Cake_stand ivory 0 6 0:69 7:70 20:46 72:28 90:53 102:142 110:151
Salt_cellar ochre 0 3 0:22 5:23 13:35 23:36 30:31
Sake_flask jade 0 4 0:31 7:33 41:41 93:26 121:14 139:19
Tea_tumbler sea 0 4 0:22 5:23 12:29 56:34 81:33 88:36
Lassi_cup rust 0 4 0:29 9:31 103:44 126:48 131:53
Candle_holder midnight 0 4 0:38 6:39 11:31 25:15 78:14 86:30 91:30 96:16 119:16
Fruit_compote ochre 0 5 0:54 6:55 19:24 48:18 64:38 89:96 112:111 132:112"""
glazes=dict(jade='4a8976',sea='327690',rust='b05836',ivory='ece0c5',midnight='304764',ochre='cf8c38')
def build(i,line):
 name,color,handles,thick,*pairs=line.split();w=int(thick);h,r=np.array([list(map(int,p.split(':'))) for p in pairs]).T
 H=h[-1];fn=PchipInterpolator(h,r);foot=min(w*1.5,H*.38)
 if name in ('Egg_cup','Goblet','Pedestal_bowl','Cake_stand','Candle_holder','Fruit_compote'):foot=H*dict(Egg_cup=.44,Goblet=.56,Pedestal_bowl=.65,Cake_stand=.95,Candle_holder=.86,Fruit_compote=.61)[name]
 y=np.linspace(0,H,67);a=np.linspace(0,pi,11)[1:-1];inside=np.linspace(H,foot,60)
 radius=np.r_[.01,r[0]*.86,fn(y),r[-1]-w/2+w/2*cos(a),fn(inside)-w,.01]
 height=np.r_[0,0,y,H+w/2*sin(a),inside,foot]
 t=np.linspace(0,2*pi,97)[None];# Flutes fade to zero near the foot and rolled lip. Maintain inner clearance.
 depth=min(.34*w,.023*r.max());lobe=[12,16,20,24,28][i%5]
 fluting=(np.sin(pi*np.clip((height/H-.09)/.79,0,1))**2)[:,None]*cos(lobe*t)
 R=radius[:,None]+depth*fluting;Y=height[:,None]+0*t
 p,f=grid(np.stack([R*sin(t),Y,R*cos(t)],2)*.001)
 m=Model();rng=np.random.default_rng(i+741)
 a,b=np.mgrid[:384,:384];tex=np.ones((384,384,3))*rgb(glazes[color])*255
 tex*=(.99+.038*sin(a*.64)+.021*sin(a*.185)+.029*rng.normal(size=a.shape))[:,:,None]
 tex[rng.random(a.shape)<.007]*=.62
 # Porcelain slip pattern with a repeating underglaze motif
 theta=2*pi*b/384;line=.33+.024*sin((6+i%7)*theta)
 tex[np.abs(a/384-line)<.004]=[221,186,126] if color!='ivory' else [46,87,102]
 tex[np.abs(a/384-.274)<.003]=[232,212,175] if color!='ivory' else [46,87,102]
 glaze=m.mat('Thrown glaze','ffffff',.29 if color!='rust' else .68,tex=tex)
 rim=m.mat('Slip','efca82' if color!='ivory' else '345a65',.38)
 uv=np.stack([t/(2*pi)+0*Y,np.broadcast_to(np.linspace(0,1,len(Y))[:,None],Y.shape)],2).reshape(-1,2)
 row=np.arange(len(f))//192;band=np.isin(row,[60,62,68,69,70,71,72,73,74,75,76,77])
 for sel,mat in [(band,rim),(~band,glaze)]:m.part(p,f[sel,::-1],mat,uv)
 for s in [1,-1][:int(handles)]:
  t=np.linspace(0,pi,65);a=np.linspace(0,2*pi,25)[:,None]
  yc=H*(.58+.32*cos(t));xc=np.interp(yc,[yc[-1],yc[0]],fn([yc[-1],yc[0]]))+.39*H*sin(t)
  xc+=np.maximum(0,fn(yc)-xc)*1.09
  dr=np.clip(w*1.35,3,10);angle=np.arctan2(np.gradient(yc),np.gradient(xc))
  pts=np.stack([s*(xc-dr*sin(angle)*cos(a)),yc+dr*cos(angle)*cos(a),dr*sin(a)+t*0],2)
  v,faces=grid(pts*.001);m.part(v,faces if s==1 else faces[:,::-1],glaze,np.stack(np.broadcast_arrays(t/pi,a/(2*pi)),2).reshape(-1,2))
 # Close the bottom and interior centre holes
 for start,side in [(0,1),(len(p)-97,-1)]:
  ring=p[start:start+97];v=np.vstack([ring,[0,ring[0,1],0]])
  faces=np.array([[j,j+1,97] for j in range(96)])
  m.part(v,faces[:,::side],glaze,v[:,::2])
 m.save('out10/OBJ_%03d_%s.glb'%(i+1,name))
if __name__=='__main__':
 for i,line in enumerate(profiles.splitlines()):build(i,line)
