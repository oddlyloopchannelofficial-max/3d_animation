"""Z-forward, Y-up fauna studies. Metres. Walk is in place, see extras for speed."""
from studio import *
# nose-to-rump core, shoulder height, breadth radius, head radius, muzzle, ear, tail, coat
traits="""66 56 12 11 12 10 35 b97d44
40 27 7 7 4 6 29 b3a798
174 142 37 21 24 16 83 e8e2d6
186 154 46 24 25 17 88 684535
208 164 50 26 24 20 89 48423e
87 75 18 12 13 11 16 b59673
93 79 25 13 11 12 17 e6d9bd
167 163 35 21 36 16 94 885139
132 123 26 18 26 28 72 96897f
122 79 29 19 16 13 24 dca59b
31 22 9 7 5 15 5 b39076
208 192 41 19 23 11 66 c99d63
293 291 79 62 43 78 124 948c81
153 118 32 25 16 12 95 cca368
176 112 36 26 15 11 102 da873f
116 75 20 16 11 8 88 c79a51
122 83 17 13 8 7 86 dbb369
94 82 18 14 17 12 49 88827c
56 41 10 8 11 10 47 cb6835
158 127 45 28 20 12 13 684330
117 86 36 24 12 11 9 e6dfce
117 109 21 14 16 16 18 b38152
146 129 31 18 20 20 18 82705a
192 306 45 23 28 21 104 d3aa65
148 134 32 19 29 15 66 e9e2cf
272 174 68 39 42 22 73 898481
265 144 78 52 51 17 39 897275
42 41 10 9 6 6 68 917353
94 112 36 23 15 9 0 373637
68 81 21 15 10 7 0 49403a
83 108 21 13 13 16 104 b48762
20 16 5 4 3 3 22 a86032
20 11 4 3 4 2 19 766155
9 6 2 1.7 1.8 1.3 9 988d82
142 39 29 19 65 0 183 66704c
119 36 26 21 54 0 149 455448
128 6 3.5 4 6 0 1 958342
18 5 3 2.3 4 0 26 74a153
41 18 17 5 4 0 8 70633b
238 49 33 17 1 0 1 517787
224 48 32 17 1 0 1 678794
958 240 152 50 1 0 1 405668
29 16 13 7 1 0 1 b3513c
17 9 11 3 1 0 1 d65c35""".splitlines()
def animal(key):
 i=int(key[-3:]);m=make(key);row=traits[i-7].split();L,A,R,H,M,E,T=np.array(row[:7],float)/100
 cat=i<=23
 H*=[1.09,1.08,1.04,1.06,1.04][i-21]
 M*=.57 if cat else .91
 R*=[.85,.91,.91,1,.92][i-21]
 E*=1.24 if cat else 1.12
 col=['d87926','bb792e','d09648','756e66','bf4e19'][i-21];wild=i in (21,22,23,30,31)
 style='spots' if i in (9,22,23,30,43,45) else 'bars' if i in (21,31) else 'weave'
 rng=np.random.default_rng(i)
 def fur(name,size,body):
  v,u=np.mgrid[:size,:size]/size
  light=1+.055*rng.normal(size=u.shape)+.025*cos(212*u+sin(41*v))
  if body:light*=1-.23*sin(2*pi*u)
  c=rgb(col)*light[:,:,None]
  if body and cat:
   if i==21:
    x=v*14+.29*sin(2*pi*u*2+13*v)+.13*sin(39*u+17*v)
    mask=(cos(2*pi*x)>.43+.44*cos(2*pi*u*3+16*v)) | ((cos(2*pi*(x+.29))>.86)&(sin(38*u+22*v)>.31))
   else:
    mask=np.zeros_like(u,bool)
    for r in range(10 if i==22 else 14):
     for j in range(8 if i==22 else 12):
      X=(u-(r+rng.uniform(.15,.85))/(10 if i==22 else 14)+.5)%1-.5
      Y=v-(j+rng.uniform(.14,.86))/(8 if i==22 else 12)
      theta=np.arctan2(Y,X)
      radius=np.hypot(X,Y)*rng.uniform(.85,1.21)+.003*sin(theta*5)
      mask|=(radius<.019) if i==23 else ((radius<.041)&(radius>.021)&(cos(3*theta+r) < .88))
   c[mask]=rgb('251916')*light[mask,None]
  if body:
   fade=np.clip((-sin(2*pi*u)-.58)*3,0,1)[:,:,None]
   c=c*(1-fade)+fade*rgb('f5e3c7')*light[:,:,None]
  m.mat(name,'ffffff',.84,tex=255*c)
 fur('Mantle',384,True);fabric(m,'Chest','f7ead2',i+9)
 m.mat('Charcoal','221e22',.6);m.mat('Cornea','100e0e',.17);m.mat('Ivory','fff4d9');m.mat('Inner ear','b97e70');m.mat('Honey','ae7238');m.mat('Mane','633b29')
 fur('Guard hairs',96,False)
 def eyes(y,z,r,w,j):
  for s in [-1,1]:
   for mat,dx,dy,dz,rx,ry,rz in [(2,0,0,0,.172,.126,.09),(6,0,0,.05,.113,.105,.07),(3,-.02,0,.096,.062,.084,.032),(4,-.044,.039,.123,.022,.022,.014),(1,0,.147,-.055,.192,.054,.083)]:
    oval(m,[s*(.515+dx)*H,Y+(.148+dy)*H,Z+(.912+dz)*H],[rx*H,ry*H,rz*H],mat,j)
 def wave(t,angle,axis=0):
  a=np.zeros((len(t),3));a[:,axis]=angle;return a
 if True:
  rept=i in [41,42,44,45];hoof=i in [9,10,11,12,13,14,15,16,18,28,29,30,31,32,33]
  y=A-.77*R if not rept else A*.74
  neck={30:.695,18:.424,14:.288,15:.29,31:.28,28:.334,29:.3,37:.28,34:.18,35:.12,36:.11}.get(i,.04 if rept else .108)
  Y=y+neck*A;Z=L*.52+H*.49;d=.065*A if not rept else .025*A
  legs=[];bones=[('Chest',-1,np.zeros(3)),('Neck',0,np.array([0,y,L*.29])),('Head',1,np.array([0,Y,Z])),('Tail',0,np.array([0,y,-.41*L]))]
  for j in range(4):
   s=(-1)**j;front=j<2;x=R*(.61 if not rept else .91)*s;z=L*(.308 if front else -.31)
   leg=y-d;offset=leg*(.115 if front else -.135)
   p=np.array([x,y,z]);q=np.array([x*(1.05 if not rept else 1.78),d+leg*.47,z+offset]);e=np.array([x*(1.01 if not rept else 2.07),d,z])
   legs.append((p,q,e));k=len(bones);bones.extend([('Limb%d'%j,0,p),('Shank%d'%j,k,q),('Foot%d'%j,k+1,e)])
  m.rig(bones)
  sweep(m,[[0,y+a*R,L*z,R*w,R*h] for z,a,w,h in [(-.51,0,.035,.027),(-.45,0,.66,.7),(-.32,0,.94,1),(-.12,.108,.76,.77),(.09,-.03,.94,1.03),(.29,.02,1,1.09),(.43,.05,.66,.79),(.49,.08,.03,.04)]],0,0,2,49,41,.034 if i==13 else .007)
  cord(m,[[0,y,L*.24],[0,y+(Y-y)*.52,L*.42],[0,Y,Z]],[.85*R,.67*R,.9*H],8,1)
  oval(m,[0,Y,Z],[H,H*.99 if not rept else .56*H,H*1.09],8,2)
  W=H*(.85 if i in [16,33,41,42] else (.59 if cat else .50))
  sweep(m,[[0,Y-.14*H,Z+.32*H,.85*H,.74*H],[0,Y-.25*H,Z+.83*H,W,.5*H],[0,Y-.37*H,Z+.77*H+M,W*.78,.36*H],[0,Y-.43*H,Z+.81*H+M,.05*H,.04*H]],8,2)
  nose=Z+.80*H+M
  oval(m,[0,Y-.506*H,nose-.16*H],[.41*H,.22*H,.27*H],1,2)
  oval(m,[0,Y-.475*H,nose-.05*H],[.394*H,.041*H,.187*H],2,2)
  for side in (-1,1):
   oval(m,[side*.207*H,Y-.327*H,nose-.059*H],[.274*H,.201*H,.253*H],1,2)
  oval(m,[0,Y-.199*H,nose+.111*H],[.24*H,.137*H,.135*H],2,2)
  eyes(Y+H*.166,Z+H*.652,H*(.167 if i in [8,17,38,39,40] else .109),.738*H,2)
  for s in [-1,1]:
   if cat:
    for mat,z,r in [(2,-.16,.324),(5,-.055,.225)]:
     oval(m,[s*.744*H,Y+.754*H,Z+z*H],[r*H,r*H,.125*H],mat,2)
   else:
    for mat,z,w in [(2,-.19,.38),(5,-.087,.255)]:
     sweep(m,[[s*x*H,Y+.52*H+t*E,Z+z*H,H*r*.165,H*r*w] for x,t,r in [(.61,0,.86),(.70,.36,1),(.78,.95 if mat==2 else .81,.045)]],mat,2,1)
   if cat:
    for u in [-1,0,1]:
     cord(m,[[s*.23*H,Y-.34*H,nose+.16*H],[s*.73*H,Y-.31*H,nose+.22*H],[s*1.32*H,Y+H*(.17*u-.39),nose+.13*H]],[.009*H,.006*H,.001*H],4,2)
    for u in range(3):
     oval(m,[s*(.13+.06*u)*H,Y+(.42+.118*u)*H,Z+(.96-.087*u)*H],[(.154 if i==21 else .055)*H,.037*H,.044*H],2,2)
    if i==23:
     cord(m,[[s*.46*H,Y+.12*H,Z+.95*H],[s*.45*H,Y-.12*H,Z+1.04*H],[s*.42*H,Y-.36*H,nose]],[.043*H,.05*H,.02*H],2,2)
  thick=R*(.144 if cat else .53)
  pts=[[0,y+.17*R,-.39*L],[0,y+.12*R,-.51*L],[.22*R,y-.24*T,-.51*L-.28*T],[.42*R,y-.5*T,-.51*L-.41*T],[.74*R,y-.569*T,-.51*L-.53*T],[1.04*R,y-(.625 if cat else .665)*T,-.51*L-.65*T]]
  pts[4]=list(.46*np.array(pts[3])+.54*np.array(pts[5]))
  cord(m,pts[:5],[thick*x for x in ([1,1,.88,.86,.8] if cat else [.5,.73,1,.92,.62])],8,3)
  cord(m,[np.array(pts[4])*.89+np.array(pts[3])*.11,pts[5]],[thick*(.84 if cat else .67),thick*(.75 if cat else .04)],1 if i==25 else 2,3)
  if cat:oval(m,pts[-1],[thick*.75]*3,2,3)
  for j,(p,q,e) in enumerate(legs):
   k=4+j*3;w=R*(.345 if hoof else .38)
   def skin(v):
    t=np.interp(v[:,1],[e[1],q[1]-.11*y,q[1]+.11*y,p[1]],[1,1,0,0])
    return np.tile([k,k+1,0,0],(len(v),1)),np.c_[1-t,t,t*0,t*0]
   rows=[]
   for a,width in [(0,.51),(.11,.43),(.36,.47),(.5,.56),(.74,1.07),(.92,1.42),(1,.85)]:
    u=e+(q-e)*2*a if a<=.5 else q+(p-q)*2*(a-.5)
    rows.append([*u,width*w*1.32,width*w])
   sweep(m,rows,8,skin,1)
   oval(m,e+[0,-.21*d,.45*w],[.77*w,.79*d,1.13*w],2 if i==25 else 8,k+2)
   if not hoof:
    for a in [-1,0,1]:oval(m,e+[a*w*.4,-.33*d,1.23*w],[.282*w,.47*d,.47*w],1 if i==25 else 8,k+2)
  t=np.linspace(0,1,61);a=2*pi*t
  m.clip('Look',3.6*t,{1:wave(t,2.7*sin(a)),2:wave(t,10*sin(a+.6)**3,1),3:wave(t,(22 if i==7 else 9)*sin(2*a),1)})
  # Two-link sagittal IK, linear stance segment and smooth toe clearance.
  tracks={1:wave(t,2*sin(2*a)),2:wave(t,-1.4*sin(2*a)),3:wave(t,(7 if cat else 11)*sin(a-.67),1)}
  dur=np.clip(.94*np.sqrt(A),.36,2.1);stride=.44*(y-d)
  for j,(p,q,e) in enumerate(legs):
   f=(t+[0,.5,.73,.23][j])%1;u=np.clip((f-.61)/.39,0,1)
   z=stride*(.305-f+u*u*(3-2*u));b=y-d-.068*y*sin(pi*u)**2
   l1,l2=np.linalg.norm((q-p)[1:]),np.linalg.norm((e-q)[1:])
   length=np.hypot(z,b);alpha=np.arccos(np.clip((l1*l1+length**2-l2*l2)/(2*l1*length),-1,1))*(1 if j<2 else -1)
   upper=np.arctan2(z,b)+alpha;lower=np.arctan2(z-l1*sin(upper),b-l1*cos(upper))
   U=np.arctan2(q[2]-p[2],p[1]-q[1])-upper;V=np.arctan2(e[2]-q[2],q[1]-e[1])-lower
   k=4+3*j
   for l,angle in enumerate([U,V-U,-V]):tracks[k+l]=wave(t,np.degrees(angle))
  m.clip('Walk',t*dur,tracks);m.j['asset']['extras']['speed_m_s']=float(stride/dur)
 m.j['asset']['extras']['source']='Tools/v92_predators.py'
 m.save(Path('out')/target(key).name)
if __name__=='__main__':
 for index in range(21,26):animal('ANM_%03d'%index)
