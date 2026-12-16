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
 col=row[7];wild=i in (21,22,23,30,31)
 style='spots' if i in (9,22,23,30,43,45) else 'bars' if i in (21,31) else 'weave'
 fabric(m,'Mantle',col,i,style);fabric(m,'Chest','dbcaad' if i<41 else 'b8c7b0',i+9)
 m.mat('Charcoal','221e22',.6);m.mat('Cornea','100e0e',.17);m.mat('Ivory','fff4d9');m.mat('Inner ear','b97e70');m.mat('Honey','ae7238');m.mat('Mane','633b29')
 def eyes(y,z,r,w,j):
  for s in [-1,1]:
   for color,k,d in [(6,1,0),(3,.79,.33),(4,.227,.89)]:
    oval(m,[s*(w+d*r),y+(.37*r if color==4 else 0),z+r*d],[r*k]*3,color,j)
 def wave(t,angle,axis=0):
  a=np.zeros((len(t),3));a[:,axis]=angle;return a
 if i in [43,46,47,48]:
  snake=i==43;lat=i in (43,46)
  count=15 if snake else 7
  m.rig([('Segment'+str(k),k-1,np.array([0.,0.,L*(.43-k/count)])) for k in range(count)])
  def weights(v):
   u=np.clip((.43-v[:,2]/L)*count,0,count-1);a=np.floor(u);w=u-a
   return np.c_[a,np.minimum(a+1,count-1),a,a],np.c_[1-w,w,w*0,w*0]
  shape=[.018,.29,.64,.87,.92,1,1,1,.88,1.15,.08] if snake else [.08,.14,.37,.76,.93,1,1,.94,.83,.61 if i!=48 else .79,.025]
  sweep(m,[[0,R if snake else 0,(t-.5)*L,R*w,R*w*(.85 if snake else .93)] for t,w in zip(np.linspace(0,1,len(shape)),shape)],0,weights,2,99)
  eyes(1.37*R if snake else R*.16,.418*L,R*.135 if snake else R*.062,R*(1 if snake else .58),0)
  if not snake:
   for s in [-1,1]:
    sweep(m,[[s*.53*R,0,.194*L,.12*L,.13*R],[s*1.62*R,-.32*R,.042*L,.087*L,.087*R],[s*2.51*R,-.53*R,-.123*L,.002*L,.004*R]],0,weights,0)
    tail=[[.04*R,0,-.412*L,.11*L,.13*R],[1.13*R,0,-.516*L,.073*L,.083*R],[2.12*R,0,-.64*L,.002*L,.003*R]]
    for t in tail:t[0]*=s
    if lat:tail=[[y,x,z,b,a] for x,y,z,a,b in tail]
    sweep(m,tail,0,weights,1 if lat else 0)
   sweep(m,[[0,.78*R,.02*L,.133*L,.17*R],[0,1.41*R,-.04*L,.051*L,.069*R],[0,1.88*R,-.118*L,.002*L,.003*R]],0,weights,1)
   if i==47:oval(m,[0,-R*.28,.48*L],[.264*R,.184*R,.085*L],0,0)
  t=np.linspace(0,1,61);m.clip('Slither' if snake else 'Swim',t*(2.6 if snake else 1.2 if i!=48 else 4.3),{k:wave(t,(19 if snake else 1+14*(k/count)**2)*sin(2*pi*t-k*(.8 if snake else .56)),int(lat)) for k in range(count)})
 elif i>=49:
  crab=i==50;limbs=10 if crab else 8
  m.rig([('Core',-1,np.zeros(3))]+[('Arm'+str(k),0,np.array([0,A*.58,0])) for k in range(limbs)])
  oval(m,[0,A*.84,0],[R,A*(.49 if crab else 1.22),L*.48],0,0)
  eyes(A*1.14,L*.404,H*.26,R*.53,0)
  for k in range(limbs):
   ang=2*pi*k/limbs if not crab else ((k%5-2)*.42+pi*(k//5))
   if crab and k>=5:ang=pi-(k%5-2)*.42
   p=np.array([[R*d*cos(ang+.19*sin(d*2)),A*y,R*d*sin(ang+.19*sin(d*2))] for d,y in ([(.48,.77),(1.5,1.24),(2,.34),(2.4,.07)] if crab else [(.4,.72),(1,.33),(1.64,.18),(2.4,.14),(3,.27),(3.4,.67),(3.17,.88)])])
   cord(m,p,[.22*R,.18*R,.11*R,.013*R],0,k+1)
   if crab and k%5==4:
    for s in [-1,1]:cord(m,[p[1],p[1]+[R*s*.26,.026,.04],p[1]+[R*s*.073,.06,.084]],[.019,.014,.001],0,k+1)
   elif not crab:
    for x in p[1:-1]:oval(m,x-[0,.11*R,0],[R*.093]*3,1,k+1)
  t=np.linspace(0,1,37);m.clip('Scuttle' if crab else 'Pulse',t*(1 if crab else 3),{k+1:wave(t,8*sin(2*pi*t+2.3*k),1) for k in range(limbs)})
 else:
  rept=i in [41,42,44,45];hoof=i in [9,10,11,12,13,14,15,16,18,28,29,30,31,32,33]
  y=A-.77*R if not rept else A*.74
  neck={30:.695,18:.424,14:.288,15:.29,31:.28,28:.334,29:.3,37:.28,34:.18,35:.12,36:.11}.get(i,.04 if rept else .108)
  Y=y+neck*A;Z=L*.52+H*.49;d=.065*A if not rept else .025*A
  legs=[];bones=[('Chest',-1,np.zeros(3)),('Neck',0,np.array([0,y,L*.29])),('Head',1,np.array([0,Y,Z])),('Tail',0,np.array([0,y,-.41*L]))]
  for j in range(4):
   s=(-1)**j;front=j<2;x=R*(.61 if not rept else .91)*s;z=L*(.308 if front else -.31)
   leg=y-d;offset=leg*(.115 if front else -.135)
   p=np.array([x,y,z]);q=np.array([x*(1.19 if not rept else 1.78),d+leg*.47,z+offset]);e=np.array([x*(1.08 if not rept else 2.07),d,z])
   legs.append((p,q,e));k=len(bones);bones.extend([('Limb%d'%j,0,p),('Shank%d'%j,k,q),('Foot%d'%j,k+1,e)])
  m.rig(bones)
  sweep(m,[[0,y+a*R,L*z,R*w,R*h] for z,a,w,h in [(-.51,0,.035,.027),(-.45,0,.66,.7),(-.32,0,.94,1),(-.12,.01,.92,.92),(.09,-.06,1,1.058),(.29,.01,.94,1.09),(.43,.05,.66,.79),(.49,.08,.03,.04)]],0,0,2,49,41,.034 if i==13 else .007)
  cord(m,[[0,y,L*.24],[0,y+(Y-y)*.52,L*.42],[0,Y,Z]],[.85*R,.67*R,.85*H],0,1)
  oval(m,[0,Y,Z],[H,H*.99 if not rept else .56*H,H*1.09],0,2)
  W=H*(.85 if i in [16,33,41,42] else .621)
  sweep(m,[[0,Y-.14*H,Z+.32*H,.85*H,.74*H],[0,Y-.25*H,Z+.83*H,W,.5*H],[0,Y-.37*H,Z+.77*H+M,W*.78,.36*H],[0,Y-.43*H,Z+.81*H+M,.05*H,.04*H]],1 if i in [7,8,20,21,24,25,28] else 0,2)
  if i!=19:oval(m,[0,Y-.274*H,Z+.77*H+M],[W*.71,.215*H,.14*H],5 if i==16 else 2,2)
  eyes(Y+H*.166,Z+H*.652,H*(.167 if i in [8,17,38,39,40] else .109),.738*H,2)
  for s in [-1,1]:
   if E:
    broad=i in [19,20,26,27,34,35,36,39,40];w=E*.63 if broad else H*.39
    sweep(m,[[s*.612*H,Y+.36*H,Z-.22*H,H*.32,w*.56],[s*(H*.81+w*.28),Y+.72*H+E*.25,Z-.33*H,H*.22,w],[s*(H*.72+w*.53),Y+.64*H+E,Z-.47*H,H*.027,w*(.34 if broad else .041)]],2 if i==27 else 0,2,1)
   if i in [9,10,11,12,28,29,30]:
    end=H*(1.42 if i in [9,10,11] else .92)
    cord(m,[[s*.53*H,Y+.61*H,Z],[s*end,Y+1.18*H,Z-.38*H],[s*end*1.17,Y+H*(1.47 if i<12 else 2.47),Z-1.14*H]],[H*.185,H*.112,H*.013],4 if i<12 else 7,2)
    if i in [28,29]:
     for a in [1.43,1.81,2.12]:cord(m,[[s*H,Y+a*H,Z-(a-1)*.69*H],[s*1.43*H,Y+(a+.49)*H,Z-(a-1)*.41*H]],[H*.068,H*.008],7,2)
   if i==19:cord(m,[[s*.41*H,Y-.31*H,Z+.8*H],[s*.48*H,Y-H,Z+H*1.53],[s*.62*H,Y-.75*H,Z+H*2.37]],[H*.14,H*.11,H*.003],4,2)
   if i==27:oval(m,[s*H*.67,Y+.17*H,Z+.58*H],[.274*H,.34*H,.24*H],2,2)
   if i in [8,20,21,22,23,38,39,40]:
    for u in [-1,0,1]:cord(m,[[s*.39*H,Y-.37*H,Z+.68*H+M],[s*1.37*H,Y+H*(.22*u-.34),Z+H+M]],[.012*H,.001*H],4,2)
  if i==19:cord(m,[[0,Y,Z+H*.8],[0,Y-1.1*H,Z+H*1.35],[0,.29*A,Z+H*1.67],[0,.22*A,Z+H*2.13],[0,.31*A,Z+H*2.57]],[H*.46,H*.33,H*.26,H*.13],0,2)
  if i==32:cord(m,[[0,Y,Z+.64*H+M],[0,Y+1.07*H,Z+H+M]],[.3*H,.008*H],4,2)
  if i==18:oval(m,[0,y+R*.79,-.078*L],[R*.77,1.12*R,.219*L],0,0)
  if i==45:oval(m,[0,y+.24*R,0],[R*1.12,R*.88,.52*L],7,0)
  if i==20:
   for a in np.linspace(0,2*pi,22,endpoint=False):oval(m,[H*cos(a),Y+H*sin(a),Z-.39*H],[.46*H,.58*H,.51*H],7,1)
  if i in [14,15,31]:cord(m,[[0,y+R,L*.26],[0,Y+.47*H,Z-.74*H],[0,Y+H,Z-.21*H]],[.243*H,.39*H,.12*H],2,1)
  if T:
   tailend=max(.09*A,y-.76*T)
   if i in [8,17,38]:tailend=y+.84*T
   thick=R*(.77 if rept or i==37 else .57 if i in [24,25,38] else .105 if hoof else .18)
   cord(m,[[0,y+.17*R,-.39*L],[0,y+.12*R,-.51*L],[.23*R,(y+tailend)*.49,-.51*L-T*(.45 if not hoof else .19)],[.17*R,tailend,-.51*L-T*(.87 if rept else .39)]],[thick,thick*.9,thick*.73,thick*.04],2 if i in [14,31] else 0,3)
  for j,(p,q,e) in enumerate(legs):
   k=4+j*3;w=R*(.345 if hoof else .38)
   def skin(v):
    t=np.interp(v[:,1],[e[1],q[1]-.11*y,q[1]+.11*y,p[1]],[1,1,0,0])
    return np.tile([k,k+1,0,0],(len(v),1)),np.c_[1-t,t,t*0,t*0]
   rows=[]
   for a,width in [(0,.51),(.11,.43),(.36,.47),(.5,.56),(.74,1.07),(.92,1.42),(1,.85)]:
    u=e+(q-e)*2*a if a<=.5 else q+(p-q)*2*(a-.5)
    rows.append([*u,width*w*1.32,width*w])
   sweep(m,rows,2 if i==27 else 0,skin,1)
   oval(m,e+[0,-.21*d,.45*w],[.77*w,.79*d,1.13*w],2 if hoof else 0,k+2)
   if not hoof:
    for a in [-1,0,1]:oval(m,e+[a*w*.4,-.33*d,1.23*w],[.282*w,.47*d,.47*w],0,k+2)
  t=np.linspace(0,1,61);a=2*pi*t
  m.clip('Look',3.6*t,{1:wave(t,6*sin(a)),2:wave(t,13*sin(a+.6),1),3:wave(t,(22 if i==7 else 9)*sin(2*a),1)})
  # Two-link sagittal IK, linear stance segment and smooth toe clearance.
  tracks={1:wave(t,2*sin(2*a)),2:wave(t,-1.4*sin(2*a)),3:wave(t,10*sin(a),1)}
  dur=np.clip(.94*np.sqrt(A),.36,2.1);stride=.51*(y-d)
  for j,(p,q,e) in enumerate(legs):
   f=(t+[0,.5,.73,.23][j])%1;u=np.clip((f-.61)/.39,0,1)
   z=stride*(.305-f+u*u*(3-2*u));b=y-d-.089*y*sin(pi*u)**2
   l1,l2=np.linalg.norm((q-p)[1:]),np.linalg.norm((e-q)[1:])
   length=np.hypot(z,b);alpha=np.arccos(np.clip((l1*l1+length**2-l2*l2)/(2*l1*length),-1,1))*(1 if j<2 else -1)
   upper=np.arctan2(z,b)+alpha;lower=np.arctan2(z-l1*sin(upper),b-l1*cos(upper))
   U=np.arctan2(q[2]-p[2],p[1]-q[1])-upper;V=np.arctan2(e[2]-q[2],q[1]-e[1])-lower
   k=4+3*j
   for l,angle in enumerate([U,V-U,-V]):tracks[k+l]=wave(t,np.degrees(angle))
  m.clip('Walk',t*dur,tracks);m.j['asset']['extras']['speed_m_s']=float(stride/dur)
 m.save(target(key))
