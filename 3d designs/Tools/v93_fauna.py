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
 if i in (26,27):H*=1.22;M*=.74;R*=.93
 if i==30:H*=1.1
 if i==33:M*=.78;H*=1.16;R*=.84
 col={26:'583321',27:'f8f4e8',28:'a76a38',29:'726050',30:'eabe73',31:'eeeada',32:'786f67',33:'84605c',35:'393636',36:'443933',37:'b07648',38:'ae532a',39:'756861',40:'947767',41:'505b37',42:'39463d',44:'65944d',45:'697449',46:'536b7e',47:'738ea3',48:'3a5265',49:'ae4835',50:'b83b21'}.get(i,row[7]);wild=i in (21,22,23,30,31)
 style='spots' if i in (9,22,23,30,43,45) else 'bars' if i in (21,31) else 'weave'
 rng=np.random.default_rng(i)
 v,u=np.mgrid[:256,:256]/256
 c=rgb(col)*(1+.046*rng.normal(size=v.shape)-.12*sin(2*pi*u))[:,:,None]
 if i==30:
  grid=np.stack(np.meshgrid(np.arange(7),np.arange(9)),2).reshape(-1,2)+rng.uniform(.1,.9,(63,2))
  ds=cKDTree(grid,boxsize=[7,9]).query(np.stack((7*u,9*v),2),k=2)[0]
  c[ds[:,:,1]-ds[:,:,0]>.098]*=rgb('9f542e')
 if i==31:c[sin(2*pi*(v*15+.34*sin(13*u+12*v)))>.08]*=.09
 if i==27:c[(v>.58)&(v<.84)]*=.12
 if i in (46,47,48,41,42,44):
  fade=np.clip((-sin(2*pi*u)-.16)*3,0,1)[:,:,None]
  c=c*(1-fade)+rgb('dfdfce')*fade
 if i==43:c[cos(v*67+2*sin(u*12))>.68]*=.39
 if i in (41,42,43,44):
  c*=1-.24*((cos(112*u*2+2*cos(150*v))+cos(190*v))<-.55)[:,:,None]
 m.mat('Mantle','ffffff',.79 if i<41 else .63 if i<=45 else .41,tex=255*c)

 fabric(m,'Chest','dbcaad' if i<41 else 'b8c7b0',i+9)
 m.mat('Charcoal','221e22',.6);m.mat('Cornea','100e0e',.17);m.mat('Ivory','fff4d9');m.mat('Inner ear','b97e70');m.mat('Honey','ae7238');m.mat('Mane','633b29')
 fabric(m,'Detail',col,i+7)
 m.mat('Horn','907252',.72)
 def eyes(y,z,r,w,j):
  for s in [-1,1]:
   if i==27:oval(m,[s*w,y-.045*H,z-.045*H],[.245*H,.319*H,.195*H],2,j)
   for color,k,d in [(6,1,0),(3,.73,.43),(4,.227,.89)]:
    oval(m,[s*(w+d*r),y+(.39*r if color==4 else 0),z+r*d+(.122*H if i==27 else 0)],[r*k]*3,color,j)
 def wave(t,angle,axis=0):
  a=np.zeros((len(t),3));a[:,axis]=angle;return a
 if i in (34,35,36,37,45):
  g=m.j
  if i==45:
   m.rig([('Back',-1,np.zeros(3)),('Neck',0,np.array([0,.074,.13]))]+[('Flipper%d'%j,0,np.array([.09*(-1)**j,.062,.116 if j<2 else -.116])) for j in range(4)])
   sweep(m,[[0,.032,0,.183,.129],[0,.068,0,.229,.169],[0,.092,0,.218,.157],[0,.148,0,.159,.118],[0,.172,0,.006,.004]],8,0,1)
   for z in [-.081,0,.081]:
    oval(m,[0,.166-.94*z*z,z],[.058,.013,.048],8,0)
   for h in [.067,.077]:
    t=np.linspace(0,2*pi,53);cord(m,np.c_[.168*cos(t),h+t*0,.226*sin(t)],.004,1,0)
   for j in range(5):
    z=(j-2)*.065
    for s in [-1,1]:
     cord(m,[[0,.173-.93*z*z,z],[.09*s,.153-.95*z*z,z+.014],[.146*s*(1-9*z*z),.088,z+.017]],[.002,.0025,.001],6,0)
   oval(m,[0,.084,.203],[.039,.043,.096],0,1)
   oval(m,[0,.098,.274],[.05,.046,.064],0,1)
   for s in [-1,1]:
    oval(m,[s*.043,.114,.302],[.011]*3,3,1)
    oval(m,[s*.049,.119,.307],[.003]*3,4,1)
   for j in range(4):
    s=(-1)**j;z=.121 if j<2 else -.121
    cord(m,[[.067*s,.067,z],[.145*s,.041,z],[.19*s,.022,z*.62]],[.04,.034,.021],0,j+2)
    for t in [-1,0,1]:cord(m,[[.18*s,.022,z*.64+t*.012],[.214*s,.008,z*.5+t*.018]],[.01,.002],1,j+2)
   t=np.linspace(0,3.5,61);o=t*0;m.clip('Explore',t,{1:np.c_[3*sin(t*2*pi/3.5),10*sin(t*2*pi/3.5)**3,o]})
  else:
   kang=i==37;size={34:.49,35:1.18,36:.82,37:1.46}[i];w={34:.163,35:.284,36:.212,37:.142}[i];dark=2 if i!=34 else 7
   def P(*x):return np.array(x)*size
   def ell(pos,rad,c,k):oval(m,P(*pos),P(*rad),c,k)
   def rope(points,width,c,k):cord(m,np.array(points)*size,np.array(width).tolist() if size==1 else [x*size for x in width],c,k)
   def loft(rows,c,k):sweep(m,np.array(rows)*size,c,k,1,32,40)
   neck=.882 if not kang else .925;zh=.221 if not kang else .287
   bones=[('Pelvis',-1,P(0,0,0)),('Chest',0,P(0,.53,0)),('Head',1,P(0,neck,zh))]
   for s in [-1,1]:
    k=len(bones);bones.extend([('Humerus'+str(s),1,P(w*s,.703,.123)),('Forearm'+str(s),k,P((w+.08)*s,.405,.164)),('Palm'+str(s),k+1,P((w+.06)*s,.12,.32))])
   m.rig(bones)
   loft([[0,.247,-.124,.023,.026],[0,.32,-.137,.152,.175],[0,.456,-.113,.185,w*.88],[0,.61,.017,.178,w*.92],[0,.735,.088,.171,w],[0,.807,.117,.112,w*.66],[0,.858,.16,.033,.051]],0,0)
   rope([[0,.69,.068],[0,.813,.152],[0,neck,zh]],[.125,.105,.097],0,1)
   if i==35:
    for side in (-1,1):ell((side*.183,.718,.069),(.164,.153,.18),8,1)
   if not kang:ell((0,.63,.153),(.81*w,.178,.055),dark,1)
   h=.096 if kang else .157 if i==35 else .14
   ell((0,neck,zh),(h,h*1.14,h),0,2)
   ell((0,neck-.037,zh+.77*h),(.82*h,.85*h,.64*h),1 if i==34 or kang else dark,2)
   ell((0,neck-.048,zh+1.28*h),(.63*h,.423*h,.95*h if kang else .39*h),0 if kang else dark,2)
   ell((0,neck-.041,zh+(2.14 if kang else 1.62)*h),(.31*h,.176*h,.16*h),2,2)
   for s in [-1,1]:
    j=3 if s<0 else 6
    if not kang:
     ell((s*.213*h,neck-.038,zh+1.734*h),(.091*h,.064*h,.043*h),3,2)
     ell((s*1.02*h,neck,zh+.113*h),(.19*h,.294*h,.097*h),5 if i==34 else 7,2)
    if kang:
     loft([[s*.042,neck+.034,zh-.02,.029,.019],[s*.081,neck+.125,zh-.045,.023,.034],[s*.095,neck+.21,zh-.08,.003,.004]],0,2)
    else:
     ell((s*h,neck,zh),(.32*h,.47*h,.18*h),dark,2)
     rope([[0,neck+.052,zh+.113],[.065*s,neck+.06,zh+.146],[.104*s,neck+.045,zh+.121]],[.022,.026,.011],0,2)
    for dx,dy,dz,rad,c in [(0,0,0,.153,6),(.012,0,.089,.111,3),(.021,.052,.18,.042,4)]:
     ell((s*h*(.389+dx),neck+h*(.139+dy),zh+h*(1.19+dz)),(rad*h,)*3,c,2)
    if kang:
     rope([[w*s,.71,.119],[.125*s,.573,.144],[.084*s,.561,.284],[.053*s,.508,.304]],[.052,.038,.029,.018],0,j)
     ell((.133*s,.314,-.018),(.111,.211,.14),0,0)
     rope([[.135*s,.298,.041],[.167*s,.108,-.154],[.163*s,.041,-.051]],[.094,.049,.032],0,0)
     ell((.16*s,.035,.091),(.046,.035,.222),7,0)
    else:
     a=(w+.074)*s
     rope([[s*w*.59,.726,.093],[a,.609,.109],[a,.413,.168]],[w*.59,w*.49,.081],0,j)
     rope([[a,.458,.147],[a,.27,.236],[a,.103,.341]],[.081,.092,.065],0,j+1)
     ell((a,.068,.353),(.086,.066,.081),dark,j+2)
     for k in range(4):ell((a+(k-1.5)*.032,.039,.407),(.017,.038,.048-.004*abs(k-1)),dark,j+2)
     rope([[s*w*.52,.4,-.098],[s*.164,.235,.014],[s*.157,.057,-.177]],[.131,.089,.049],0,0)
     ell((s*.157,.04,-.088),(.071,.039,.153),dark,0)
   if not kang:
    for side in [-1,1]:ell(((w+.009)*side,.062,.37),(.032,.036,.056),dark,5 if side<0 else 8)
   if kang:
    ell((0,.483,.042),(.115,.152,.049),1,0)
    for side in (-1,1):
     for digit in (-1,0,1):ell((.16*side+.023*digit,.028,.281),(.013,.02,.051-.012*abs(digit)),2,0)
     ell((side*.078,neck+.121,zh-.025),(.017,.049,.008),5,2)
   if kang or i==34:rope([[0,.394,-.192],[0,.212,-.374],[0,.067,-.637],[.071,.052,-.893]],[.113 if kang else .032,.07 if kang else .029,.035,.008],0,0)
   t=np.linspace(0,3.7,75);a=2*pi*t/3.7;o=t*0
   m.clip('Scan',t,{2:np.c_[3*sin(a),14*sin(a)**3,1.8*sin(2*a)]})
   if kang:
    t=np.linspace(0,.84,51);a=t/.84;phase=np.clip((a-.19)/.59,0,1)
    m.clip('Hop',t,{2:np.c_[6*sin(2*pi*a),a*0,a*0],3:np.c_[13*sin(2*pi*a),a*0,a*0],6:np.c_[13*sin(2*pi*a),a*0,a*0]})
    clip=g['animations'][-1];clip['channels'].append(dict(sampler=3,target=dict(node=1,path='translation')))
    clip['samplers'].append(dict(input=clip['samplers'][0]['input'],output=m.acc(np.c_[a*0,.23*sin(pi*phase)**2,a*0]),interpolation='LINEAR'))
 elif i in [43,46,47,48]:
  snake=i==43;lat=i in (43,46)
  count=15 if snake else 7
  m.rig([('Segment'+str(k),k-1,np.array([0.,0.,L*(.43-k/count)])) for k in range(count)])
  def weights(v):
   u=np.clip((.43-v[:,2]/L)*count,0,count-1);a=np.floor(u);w=u-a
   return np.c_[a,np.minimum(a+1,count-1),a,a],np.c_[1-w,w,w*0,w*0]
  shape=[.018,.29,.64,.87,.92,1,1,1,.88,1.23,.19] if snake else [.045,.14,.37,.76,.93,1,1,.94,.83,.61 if i!=48 else .79,.025]
  sweep(m,[[0,1.05*R if snake else 0,(t-.5)*L+(.07*L*max(0,1-t*10) if not snake else 0),R*w,R*w*(.85 if snake else .93)] for t,w in zip(np.linspace(0,1,len(shape)),shape)],0,weights,2,99)
  eyes(1.42*R if snake else R*.16,.418*L,R*.135 if snake else R*.084,R*(1 if snake else (.78 if i==48 else .58)),0)
  if snake:
   for side in (-1,1):
    cord(m,[[0,.91*R,.479*L],[0,.823*R,.516*L],[side*.29*R,.74*R,.536*L]],[.067*R,.052*R,.008*R],5,0)
  if not snake:
   for side in [-1,1]:
    if i==46:
     for k in range(5):
      zz=L*(.156+.022*k)
      cord(m,[[side*.89*R,.34*R,zz],[side*.966*R,0,zz-.016*L],[side*.932*R,-.31*R,zz-.02*L]],[.014*R,.023*R,.009*R],2,0)
    if i in (46,47,48):
     cord(m,[[side*.015*R,-.11*R,.488*L],[side*.45*R,-.28*R,.431*L],[side*(.77 if i==48 else .64)*R,-.29*R,.37*L]],[.009*R,.019*R,.012*R],2,0)
   if i==48:
    for k in range(-3,4):
     cord(m,[[k*.046*R,-.19*R,.48*L],[k*.104*R,-.68*R,.389*L],[k*.127*R,-.84*R,.27*L]],[.009*R,.021*R,.014*R],1,0)

   for s in [-1,1]:
    sweep(m,[[s*.53*R,0,.194*L,.12*L,.13*R],[s*1.62*R,-.32*R,.042*L,.087*L,.087*R],[s*2.51*R,-.53*R,-.123*L,.002*L,.004*R]],0,weights,0)
    tail=[[-.06*R,0,-.407*L,.074*L,.123*R],[1.13*R,0,-.488*L,.061*L,.083*R],[2.12*R,0,-.584*L,.002*L,.003*R]]
    for t in tail:t[0]*=s
    if lat:tail=[[y,x,z,b,a] for x,y,z,a,b in tail]
    sweep(m,tail,0,weights,1 if lat else 0)
   sweep(m,[[0,.78*R,.02*L,.133*L,.17*R],[0,(1.13 if i==48 else 1.41)*R,-.04*L,.051*L,.069*R],[0,(1.26 if i==48 else 1.88)*R,-.118*L,.002*L,.003*R]],0,weights,1)
   if i==47:oval(m,[0,-R*.28,.48*L],[.264*R,.184*R,.085*L],0,0)
  t=np.linspace(0,1,61);m.clip('Slither' if snake else 'Swim',t*(3.12 if snake else 1.68 if i!=48 else 5.2),{k:wave(t,(13 if snake else 1+16*(k/count)**2.6)*sin(2*pi*t-k*(.8 if snake else .56)),int(lat)) for k in range(count)})
 elif i>=49:
  crab=i==50;limbs=10 if crab else 8
  m.rig([('Core',-1,np.zeros(3))]+[('Arm'+str(k),0,np.array([0,A*.58,0])) for k in range(limbs)])
  oval(m,[0,A*.84,0],[R,A*(.49 if crab else .818),L*.48],0,0)
  for side in [-1,1]:
   oval(m,[side*.42*R,A*1.16,L*.399],[H*.46]*3,8,0)
  eyes(A*1.16,L*.399+H*.34,H*.249,R*.42,0)
  for k in range(limbs):
   ang=2*pi*k/limbs if not crab else ((k%5-2)*.42+pi*(k//5))
   if crab and k>=5:ang=pi-(k%5-2)*.42
   p=np.array([[R*d*cos(ang+.19*sin(d*2)),A*y,R*d*sin(ang+.19*sin(d*2))] for d,y in ([(.48,.77),(1.5,1.24),(2,.34),(2.4,.07)] if crab else [(.4,.72),(1,.4),(1.64,.28),(2.4,.24),(3,.27),(3.4,.67),(3.17,.88)])])
   cord(m,p,[.22*R,.18*R,.11*R,.013*R],0,k+1)
   if not crab:
    for j in range(1,5):
     for t1 in [0,.48]:
      loc=(1-t1)*p[j]+t1*p[j+1]
      oval(m,loc+[0,-R*(.18-.026*j),0],[.05*R,.039*R,.051*R],1,k+1)
   if crab and k%5==4:
    oval(m,p[1],[.32*R,.23*R,.274*R],8,k+1)
    for s in [-1,1]:cord(m,[p[1],p[1]+[R*s*.26,.026,.04],p[1]+[R*s*.073,.06,.084]],[.019,.014,.001],0,k+1)
   elif not crab:
    for x in p[1:-1]:oval(m,x-[0,.11*R,0],[R*.093]*3,1,k+1)
  t=np.linspace(0,1,37);m.clip('Scuttle' if crab else 'Pulse',t*(1.35 if crab else 3.64),{k+1:wave(t,(3 if crab else 4)*sin(2*pi*t+(pi*k if crab else .79*k)),1) for k in range(limbs)})
 else:
  rept=i in [41,42,44,45];hoof=i in [9,10,11,12,13,14,15,16,18,28,29,30,31,32,33]
  y=A-.77*R if not rept else max(A*.74,1.15*R)
  neck={30:.695,18:.424,14:.288,15:.29,31:.28,28:.334,29:.3,37:.28,34:.18,35:.12,36:.11}.get(i,.04 if rept else .108)
  Y=y+neck*A;Z=L*.52+H*.49;d=.065*A if not rept else .051*A
  legs=[];bones=[('Chest',-1,np.zeros(3)),('Neck',0,np.array([0,y,L*.29])),('Head',1,np.array([0,Y,Z])),('Tail',0,np.array([0,y,-.41*L]))]
  for j in range(4):
   s=(-1)**j;front=j<2;x=R*(.53 if not rept else .91)*s;z=L*(.308 if front else -.31)
   leg=y-d;offset=leg*(.115 if front else -.135)
   p=np.array([x,y,z]);q=np.array([x*(1.06 if not rept else 1.78),d+leg*.47,z+offset]);e=np.array([x*(1.08 if not rept else 2.07),d,z])
   legs.append((p,q,e));k=len(bones);bones.extend([('Limb%d'%j,0,p),('Shank%d'%j,k,q),('Foot%d'%j,k+1,e)])
  m.rig(bones)
  sweep(m,[[0,y+a*R,L*z,R*w,R*h] for z,a,w,h in [(-.51,0,.035,.027),(-.45,0,.66,.7),(-.32,0,.94,1),(-.12,.01,.92,.92),(.09,-.06,1,1.058),(.29,.01,.94,1.09),(.43,.05,.66,.79),(.49,.08,.03,.04)]],0,0,2,49,41,.034 if i==13 else .007)
  cord(m,[[0,y,L*.24],[0,y+(Y-y)*.52,L*.42],[0,Y,Z]],[.85*R,.67*R,(.43 if rept else .85)*H],0 if i in (30,31) else 8,1)
  oval(m,[0,Y,Z],[H,H*.99 if not rept else .48*H,H*1.09],8,2)
  W=H*(.85 if i in [16,33,41,42] else .621)
  sweep(m,[[0,Y-.14*H,Z+.32*H,.85*H,.74*H],[0,Y-.25*H,Z+.83*H,W,.5*H],[0,Y-.37*H,Z+.77*H+M,W*.78,.36*H],[0,Y-.43*H,Z+.81*H+M,.05*H,.04*H]],1 if i in [26,27,28,29,30] else 8,2)
  if i==31:oval(m,[0,Y-.31*H,Z+.66*H+M],[.54*H,.34*H,.34*H],2,2)
  if i not in (19,33,41,42,44):oval(m,[0,Y-.274*H,Z+.77*H+M],[W*(.34 if i in (38,39,40) else .58),.18*H,.14*H],5 if i in (16,39,40) else 2,2)
  eyes(Y+H*(.5 if i==33 else .166),Z+H*(.715 if i==33 else .652),H*(.167 if i in [8,17,38,39,40] else .109),.738*H,2)
  for s in [-1,1]:
   if i in (26,27,39,40):
    for mat,z,r in [(2 if i==27 else 8,-.19,.334),(5 if i!=27 else 2,-.068,.215)]:
     oval(m,[s*.747*H,Y+.744*H,Z+z*H],[r*H,r*H,.131*H],mat,2)
   elif E:
    broad=i in [19,20,26,27,34,35,36,39,40];w=E*.63 if broad else H*.39
    sweep(m,[[s*.612*H,Y+.36*H,Z-.22*H,H*.32,w*.56],[s*(H*.81+w*.28),Y+.72*H+E*.25,Z-.33*H,H*.22,w],[s*(H*.72+w*.53),Y+.64*H+E,Z-.47*H,H*.027,w*(.34 if broad else .041)]],2 if i==27 else 8,2,1)
   if i in (28,29):
    r=1 if i==28 else 1.28
    cord(m,[[s*x*H,Y+y1*H*r,Z+z*H] for x,y1,z in [(.41,.74,0),(.64,1.39,-.3),(1,1.91,-.48),(1.27,2.31,-.12),(1.33,2.52,.18)]],[H*.113,H*.087,H*.068,H*.046,H*.006],9,2)
    for x1,y1,z1 in [(.64,1.39,-.30),(.84,1.72,-.42),(1,1.91,-.48)]+([(1.13,2.08,-.32)] if i==29 else []):
     cord(m,[[s*x1*H,Y+y1*H*r,Z+z1*H],[s*(x1-.05)*H,Y+(y1+.26)*H*r,Z+(z1+.24)*H],[s*(x1-.18)*H,Y+(y1+.49)*H*r,Z+(z1+.38)*H]],[.058*H,.043*H,.003*H],9,2)
   if i==30:
    cord(m,[[s*.4*H,Y+.7*H,Z],[s*.46*H,Y+1.39*H,Z-.19*H]],[.166*H,.09*H],8,2)
    oval(m,[s*.46*H,Y+1.39*H,Z-.19*H],[.134*H]*3,7,2)
   if i in [9,10,11,12]:
    end=H*(1.42 if i in [9,10,11] else .92)
    cord(m,[[s*.53*H,Y+.61*H,Z],[s*end,Y+1.18*H,Z-.38*H],[s*end*1.17,Y+H*(1.47 if i<12 else 2.47),Z-1.14*H]],[H*.185,H*.112,H*.013],4 if i<12 else 7,2)
    if i in [28,29]:
     for a in [1.43,1.81,2.12]:cord(m,[[s*H,Y+a*H,Z-(a-1)*.69*H],[s*1.43*H,Y+(a+.49)*H,Z-(a-1)*.41*H]],[H*.068,H*.008],7,2)
   if i==19:cord(m,[[s*.41*H,Y-.31*H,Z+.8*H],[s*.48*H,Y-H,Z+H*1.53],[s*.62*H,Y-.75*H,Z+H*2.37]],[H*.14,H*.11,H*.003],4,2)
   if i in [8,20,21,22,23,38,39,40]:
    for u in [-1,0,1]:cord(m,[[s*.28*H,Y-.37*H,Z+.812*H+M],[s*1.37*H,Y+H*(.22*u-.34),Z+H+M]],[.015*H,.003*H],4,2)
  if i==19:cord(m,[[0,Y,Z+H*.8],[0,Y-1.1*H,Z+H*1.35],[0,.29*A,Z+H*1.67],[0,.22*A,Z+H*2.13],[0,.31*A,Z+H*2.57]],[H*.46,H*.33,H*.26,H*.13],0,2)
  if i==32:
   cord(m,[[0,Y+.33*H,Z+.84*H],[0,Y+.74*H,Z+1.02*H],[0,Y+.92*H,Z+1.04*H]],[.19*H,.096*H,.006*H],9,2)
   for side in (-1,1):
    oval(m,[side*R*.73,y+.02*R,L*.255],[.34*R,.91*R,.13*L],8,0)
  if i==33:
   oval(m,[0,Y-.35*H,Z+.57*H+M],[.91*H,.54*H,.47*H],8,2)
   for side in (-1,1):
    oval(m,[side*.44*H,Y+.039*H,Z+.83*H+M],[.137*H,.081*H,.104*H],2,2)
    oval(m,[side*.641*H,Y+.43*H,Z+.5*H],[.22*H,.24*H,.26*H],8,2)
  if i==32:cord(m,[[0,Y,Z+.64*H+M],[0,Y+1.07*H,Z+H+M]],[.3*H,.008*H],9,2)
  if i==18:oval(m,[0,y+R*.79,-.078*L],[R*.77,1.12*R,.219*L],0,0)
  if i==45:oval(m,[0,y+.24*R,0],[R*1.12,R*.88,.52*L],7,0)
  if i==20:
   for a in np.linspace(0,2*pi,22,endpoint=False):oval(m,[H*cos(a),Y+H*sin(a),Z-.39*H],[.46*H,.58*H,.51*H],7,1)
  if i==31:
   for s in (-1,1):
    for q in range(4):
     cord(m,[[s*.19*H,Y+(.92-.08*q)*H,Z+(.28+.18*q)*H],[s*.61*H,Y+(.68-.11*q)*H,Z+(.37+.13*q)*H],[s*.91*H,Y+.14*H,Z+(.18+.1*q)*H]],[.036*H,.052*H,.021*H],2,2)
  if i in [14,15,31]:cord(m,[[0,y+R,L*.26],[0,Y+.47*H,Z-.74*H],[0,Y+H,Z-.21*H]],[.243*H,.39*H,.12*H],2,1)
  if rept:
   for k in range(13):
    z=(k-6)*.056*L
    for side in (-1,1):
     r=R*(.95-.18*abs(k-6)/6)
     oval(m,[side*r*.27,y+r*.94,z],[.17*r,.154*r,.032*L],8,0)
   for side in (-1,1):
    if i!=44:
     for k in range(8):
      t=k/8;w=H*(.694-.165*t)
      cord(m,[[side*w,Y-H*(.28+.07*t),Z+.8*H+t*M],[side*w*.98,Y-H*(.54+.08*t),Z+.8*H+t*M]],[.052*H,.005*H],4,2)
     oval(m,[side*.36*H,Y-.088*H,Z+.61*H+M],[.096*H,.087*H,.163*H],2,2)
  if i==38:
   cord(m,[[0,y,-.38*L],[0,y+.1*T,-.58*L],[.04*R,y+.43*T,-.69*L],[.14*R,y+.72*T,-.6*L],[.24*R,y+.84*T,-.33*L],[.27*R,y+.71*T,-.18*L]],[R*x for x in [.24,.51,.91,.85,.55,.047]],8,3)
  elif i in (39,40):
   cord(m,[[0,y,-.39*L],[0,y*.72,-.55*L],[.55*R,.14*A,-.52*L-.31*T],[R,.055*A,-.51*L-.69*T],[.38*R,.061*A,-.5*L-.83*T]],[.147*R,.127*R,.09*R,.057*R,.011*R],5,3)
  elif rept:
   cord(m,[[0,y,-.33*L],[0,y,-.5*L],[.25*R,y*.77,-.5*L-.32*T],[.65*R,y*.51,-.5*L-.66*T],[.18*R,y*.27,-.5*L-.96*T]],[.71*R,.61*R,.38*R,.21*R,.012*R],8,3)
  elif T:
   tailend=max(.09*A,y-.76*T)
   if i in [8,17,38]:tailend=y+.84*T
   thick=R*(.77 if rept or i==37 else .57 if i in [24,25,38] else .105 if hoof else .18)
   cord(m,[[0,y+.17*R,-.39*L],[0,y+.12*R,-.51*L],[.23*R,(y+tailend)*.49,-.51*L-T*(.45 if not hoof else .19)],[.17*R,tailend,-.51*L-T*(.87 if rept else .39)]],[thick,thick*.9,thick*.73,thick*.04],2 if i in [14,31] else 0,3)
  for j,(p,q,e) in enumerate(legs):
   k=4+j*3;w=R*(.312 if hoof else .428 if i in (26,27) else .38)
   def skin(v):
    t=np.interp(v[:,1],[e[1],q[1]-.11*y,q[1]+.11*y,p[1]],[1,1,0,0])
    return np.tile([k,k+1,0,0],(len(v),1)),np.c_[1-t,t,t*0,t*0]
   rows=[]
   for a,width in [(0,.51),(.11,.43),(.36,.47),(.5,.56),(.74,.94),(.9,1.12),(1,.68)]:
    u=e+(q-e)*2*a if a<=.5 else q+(p-q)*2*(a-.5)
    rows.append([*u,width*w*1.32,width*w])
   sweep(m,rows,2 if i==27 else 0 if i==31 else 8,skin,1)
   oval(m,e+[0,-.21*d,.45*w],[.77*w,.79*d,1.13*w],2 if hoof or i in (27,28,29) else 8,k+2)
   if not hoof and i not in (28,29):
    for a in [-1,0,1]:oval(m,e+[a*w*.4,-.33*d,1.23*w],[.282*w,.47*d,.47*w],2 if i==27 else 8,k+2)
  t=np.linspace(0,1,61);a=2*pi*t
  m.clip('Look',3.6*t,{1:wave(t,3.2*sin(a)),2:wave(t,10*sin(a+.6)**3,1),3:wave(t,(22 if i==7 else 9)*sin(2*a),1)})
  # Two-link sagittal IK, linear stance segment and smooth toe clearance.
  tracks={1:wave(t,2*sin(2*a)),2:wave(t,-1.4*sin(2*a)),3:wave(t,7*sin(a-.52),1)}
  dur=np.clip(.94*np.sqrt(A),.36,2.1);stride=(.33 if rept else .425)*(y-d)
  for j,(p,q,e) in enumerate(legs):
   f=(t+[0,.5,.73,.23][j])%1;u=np.clip((f-.61)/.39,0,1)
   z=stride*(.305-f+u*u*(3-2*u));b=y-d-(.098 if rept else .069)*y*sin(pi*u)**2
   l1,l2=np.linalg.norm((q-p)[1:]),np.linalg.norm((e-q)[1:])
   length=np.hypot(z,b);alpha=np.arccos(np.clip((l1*l1+length**2-l2*l2)/(2*l1*length),-1,1))*(1 if j<2 else -1)
   upper=np.arctan2(z,b)+alpha;lower=np.arctan2(z-l1*sin(upper),b-l1*cos(upper))
   U=np.arctan2(q[2]-p[2],p[1]-q[1])-upper;V=np.arctan2(e[2]-q[2],q[1]-e[1])-lower
   k=4+3*j
   for l,angle in enumerate([U,V-U,-V]):tracks[k+l]=wave(t,np.degrees(angle))
  m.clip('Walk',t*dur,tracks);m.j['asset']['extras']['speed_m_s']=float(stride/dur)
 m.j['asset']['extras']['source']='Tools/v93_fauna.py'
 m.save(Path('out'+str(15+(i-26)//5))/target(key).name)
if __name__=='__main__':
 import sys
 for index in map(int,sys.argv[1:]):
  assert 26<=index<=50
  animal('ANM_%03d'%index)
