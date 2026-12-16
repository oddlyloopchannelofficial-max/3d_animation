"""Flight silhouettes, front +Z. Three linked bones drive each wing."""
from studio import *
import sys
from numpy import sin,cos,pi
from scipy.interpolate import PchipInterpolator
birds=[
# species span body length girth brow beak tail chord sweep beat colour palette
 ('Gull',1.21,.364,.088,.063,.084,.154,.211,.16,2.8,'e6e6e2 a5afb9 323540 edab31'),
 ('Swift',.436,.125,.023,.021,.012,.062,.048,.071,6,'413931 463c3b 231f21 221c18'),
 ('Raven',1.23,.432,.104,.081,.115,.195,.298,.094,3.4,'242631 292b33 15161c 151922'),
 ('Tern',.764,.215,.044,.041,.086,.185,.104,.121,4.5,'f4f4ed b2c0cb 404656 d95b2b'),
 ('Mallard',.913,.373,.091,.061,.115,.089,.173,.115,5.7,'98745a 746e65 234e47 dda733'),
 ('Pigeon',.662,.231,.063,.044,.037,.104,.136,.074,5,'888496 9096a3 353444 584644')]
def bird(i,spec):
 name,span,L,r,H,B,T,C,S,rate,palette=spec
 m=make("BRD_%03d"%(i+1));colors=palette.split()
 rng=np.random.default_rng(405+i)
 for j,c in enumerate(colors+['151315','ecc568','fefdf7']):
  y,x=np.mgrid[0:64,0:64];noise=1+.055*sin(x*.68+abs(y-32)*1.2)+rng.normal(0,.024,x.shape)
  m.mat(['Breast','Covert','Primary','Bill','Eye','Orbital','Glint'][j],'ffffff',.83 if j!=4 else .24,tex=noise[:,:,None]*rgb(c)*255)
 bones=[('Thorax',-1,np.zeros(3))]
 for side in [1,-1]:
  for k,ratio in enumerate([.09,.42,.69]):
   bones.append((('L' if side==1 else 'R')+str(k),0 if k==0 else len(bones)-1,np.array([side*span*.5*ratio,0.,0.])))
 m.rig(bones)
 def weights(v):
  x=abs(v[:,0])*2/span;t=np.interp(x,[0,.055,.17,.33,.51,.62,.77,1],[0,0,1,1,2,2,3,3]);a=np.floor(t).astype(int);b=np.minimum(a+1,3);d=t-a
  return np.c_[a+3*((a>0)&(v[:,0]<0)),b+3*((b>0)&(v[:,0]<0)),a,a],np.c_[1-d,d,d*0,d*0]
 def rigid(v):return np.zeros((len(v),4)),np.tile([1.,0,0,0],(len(v),1))
 def oval(loc,scale,mat):
  import studio;studio.oval(m,loc,scale,mat,0)
 t,u=np.meshgrid(np.linspace(0,2*pi,33),np.linspace(0,1,44))
 width=PchipInterpolator([0,.24,.53,.74,.96,1],[.07,.63,1,.88,.44,.12])(u)
 v,f=grid(np.stack([r*width*cos(t),r*width*sin(t)+r*.37*u**4,L*(u-.5)],2))
 m.part(v,f[:,::-1],0,v[:,[0,2]]/L,rigid)
 z=L*.452;h=r*.44
 oval([0,h,z],[H,H*1.04,H*1.2],2 if i in [4,5] else 0)
 for side in [-1,1]:
  for mat,radius,dx in [(5,.192,.935),(4,.145,1),(6,.042,1.13)]:
   oval([side*H*dx,h+H*(.19 if mat==6 else .14),z+H*.265],[H*radius]*3,mat)
 u,t=np.meshgrid(np.linspace(0,1,13),np.linspace(0,2*pi,17))
 v,f=grid(np.stack([H*(.68 if i==4 else .39)*(1-u*(.38 if i==4 else .92))*cos(t),h-H*(.063+(.39 if i==2 else .14)*u**4)+H*(.16 if i==4 else .24)*(1-.82*u)*sin(t),z+H*.78+B*u],2))
 m.part(v,f,3,skin=rigid)
 for side in (-1,1):
  oval([side*H*(.45 if i==4 else .253),h+.021*H,z+H*.78+B*.29],[.042*H,.048*H,.069*B],4)
  if i==3 and side==1:oval([0,h+.38*H,z],[.945*H,.719*H,1.14*H],2)
  if i==4 and side==1:oval([0,h-.42*H,z-.68*H],[.99*H,.77*H,.49*H],6)
  if i==1 and side==1:oval([0,h-.48*H,z+.27*H],[.73*H,.62*H,.84*H],6)
  if i==5:oval([side*.702*H,h-.32*H,z-.49*H],[.38*H,.53*H,.61*H],2)
  cord(m,[[side*.42*r,-.41*r,-.19*L],[side*.53*r,-.57*r,-.36*L],[side*.57*r,-.48*r,-.51*L]],[.082*r,.064*r,.045*r],3 if i in (0,3,4) else 4,0)
 def plume(start,tip,width,mat,moving):
  p=np.array(start);d=np.array(tip)-p;perp=unit(np.cross(d,[0,1,0]))
  a,b=np.meshgrid(np.linspace(-1,1,7),np.linspace(0,1,12))
  q=p+d*b[:,:,None]+width*(.02+sin(pi*b)**.54)[:,:,None]*a[:,:,None]*perp
  q[:,:,1]+=width*(.24*sin(pi*b)-.19*a*a+.032*cos(a*6))
  v,f=grid(q);uv=np.c_[b.ravel(),a.ravel()*.5+.5]
  for sign in [1,-1]:m.part(v+[0,sign*.00027,0],f if sign==1 else f[:,::-1],mat,uv,weights if moving else rigid)
 for j in range(11):
  q=j/5-1;fork=1-(.61 if i in (1,3) else -.17)*(1-abs(q))
  plume([r*.28*q,0,-L*.31],[r*1.17*q,.018*q*q,-L*.44-T*fork],r*.23,2 if i else 0,False)
 for side in [1,-1]:
  for k in range(19):
   a=k/18;w=span*.5;Z=C*.38-S*a**2
   start=[side*w*(.03+.56*a),r*.3*sin(a*pi),C*.25-.29*S*a]
   tip=[side*w*(.13+.87*a),r*.28*sin(pi*a)-.28*r*a,Z-C*(1-.81*a**4)]
   plume(start,tip,C*(.161 if k<12 else .117),2 if k>=13 else 1,True)
  for k in range(12):
   u=.13+.059*k
   plume([side*w*u,r*.29*sin(pi*u)-.24*r*u+.103*C,.37*C-S*u*u],[side*w*(u+.071),r*.29*sin(pi*u)-.24*r*u+.071*C,-.25*C-S*u*u],.085*C,2 if i==5 and k in (5,7) else 1,True)
  a,b=np.meshgrid(np.linspace(0,1,10),np.linspace(.025,1,25))
  v,f=grid(np.stack([side*w*b,r*.29*sin(pi*b)-.24*r*b+C*.13*sin(pi*a),C*.46-S*b*b-a*C*(.72-.68*b**3)],2))
  for sign in [1,-1]:m.part(v+[0,.00045*sign,0],f if sign==1 else f[:,::-1],1,v[:,::2]/C,weights)
 t=np.linspace(0,1/rate,49);q=t*rate*2*pi;tracks={}
 for base,side in [(1,1),(4,-1)]:
  for k,amp in enumerate([32,18,21]):
   wave=.94*sin(q-.52*k)+.06*sin(2*q-.77*k);tracks[base+k]=np.c_[wave*(3+2*k),side*cos(q)*4,side*(amp*wave+[7,-3,-9][k])]
 m.clip('Flight',t,tracks);save93(m,i+1,name)

def save93(m,i,name):
 m.j['asset']['extras']['source']='Tools/v93_birds.py'
 m.save(Path('out'+sys.argv[1])/('BRD_%03d_%s.glb'%(i,name)))
"""Bird studies. Positive Z is forward. Width, chord, neck and display plumage are independent."""
from studio import *
# span, trunk, half girth, head, bill, tail, chord cm, wing beats/s, plumage
specs="""93 28 7 5 6 16 18 4 252634 252936 171921 23222a
22 9 2.6 2 1.1 5 4 12 d7ccc0 8d6649 483a34 48352b
208 58 14 10 10 29 45 2.1 594337 453629 f6f0de db9d25
113 31 8 6 4 18 25 3.9 d5b48c 744738 5c433a a67b33
105 32 11 10 3 12 27 3 c9ac78 845839 b29776 9c7837
49 19 5 4 3 22 10 5 75ba4f 35944c 71b755 db493d
148 49 12 6 5 119 36 3 136795 2b8270 174689 b5a274
71 30 11 5 3 15 19 5 ad5332 813922 b64528 e9b035
157 52 14 7 8 17 32 3.7 e8e1d8 877568 5c493d db7728
221 72 18 8 10 21 46 2.8 f5f2ec eee8dd fcf9ed e48835
149 48 10 6 13 16 27 3.4 f4adab e97c83 f2b7b2 39292a
186 102 32 10 10 25 53 1.7 393336 f7f0df c1a591 a7795e
72 53 17 10 8 12 14 2 e7e9e5 202935 1a2732 df8428
48 17 4.2 3.6 4 10 10 7 f1e7da 28272e c13b38 444144
28 11 3.1 2.8 5 3.5 6.5 9 e37f2d 057ca3 136e91 252530
273 82 21 12 35 24 56 2 f7f2e6 c7c5bf f3e8d6 e5a147
12 5 1.2 1 2.8 3 2.1 41 358074 426c50 b12758 292634
32 13 3.6 2.6 1.7 6 7 9 d56835 735646 6f6459 443332
40 16 4 3 2.3 12 8 6 edeaf0 3469ae 5576b0 262430
101 36 9 7 7 49 22 4 d43c2b 2c69bb d93e27 dad0b8
73 24 7 5 4 16 17 5 f0eee2 ece9dc f7f0dd 373338
58 22 7 5 5 7 14 7 f5efe4 252b34 30323a e18331
304 78 18 10 17 22 48 1.9 eceae2 38373a efece4 c09275
64 24 6 5 18 17 14 5 f3e6b3 282738 242638 f19923
60 19 5 4 4 30 12 5 f2f0ed 1a474a 171925 272329
218 70 16 8 15 18 43 2.5 c9c9bf 858d8b 393b3d 99905c
185 58 14 7 17 16 36 3 f1eee3 393635 eceadf d14c37
173 54 12 6 15 17 32 3 b2c1cc 607789 e4e0d9 d89b3c
96 35 8 4 15 9 22 4 eae7de 373638 372932 594a43
248 66 17 9 8 27 57 2.3 725544 584437 b36b5b cfb68c
97 27 7 5 3.6 16 19 4 e9d9c1 576676 344653 d7a033
156 38 9 6 4 28 27 3.4 a1613d 72402b a69880 db9b34
69 18 4.8 3.5 2 13 13 6 e1c8a2 9d5e3a 67727f c69743
38 14 3.8 3.2 2.6 7 8 8 2a3c45 263945 344b44 e6ae45
45 17 4.1 3.5 2.8 8 9 7 875338 574036 282527 f7bf43
41 15 3.9 3 2.1 9 8 7 f6b32e 282329 28242c a37958
36 14 3.6 3 1.5 6 7 8 c7aa8a 776f70 bc8763 29222a
34 14 4.8 2.9 1.5 4 8 9 c9a57a 846448 6e4930 675338
81 31 8 4.5 4 47 19 5 984c29 875830 175244 b69a54
137 56 18 6 5 32 35 3 463531 665142 9a4545 bf916a
52 17 4.7 3.4 2.1 11 11 6 cbb5a6 a29a96 a68f88 51403c
29 12 3.5 2.6 1.4 9 6 9 c83a32 a83034 d04336 f39048
33 10 2.7 2.1 1.2 10 5 9 e7e3dd 283954 263856 373334
46 15 3.5 3 5 9 10 7 d59760 312f32 c4875b 42312c""".splitlines()
def fly(key):
 i=int(key[-3:]);name=CAT[key];row=specs[i-7].split();span,L,r,H,B,T,C=np.array(row[:7],float)/100;rate=float(row[7])
 m=make(key);colors=row[8:];big=name in 'Crane Heron Flamingo Stork Ibis Ostrich Swan Goose Peacock Turkey Pelican'.split()
 ground=name in ['Chicken','Ostrich','Penguin','Peacock','Turkey','Quail','Pheasant']
 peng=name=='Penguin';hook=name in 'Eagle Hawk Owl Parrot Macaw Cockatoo Flamingo Falcon Kite Kestrel Vulture'.split()
 for a,c in enumerate(colors):
  if i<25 or a!=1:
   fabric(m,['Breast','Coverts','Crown','Bill'][a],c,i+a,'spots' if name in ('Quail','Owl','Starling') and a==0 else 'weave')
   continue
  y,x=np.mgrid[:192,:192]/192
  f=1+.053*sin(420*y+72*abs(x-.5))+.035*np.random.default_rng(i).normal(size=y.shape)
  if name in ('Macaw','BlueJay','Puffin','Hoopoe','Waxwing','Magpie','Cardinal','Kestrel','Hawk','Kingfisher','Swallow'):f*=1-.42*np.exp(-((y-.77)/.045)**2)
  f*=1-.24*y**5
  m.mat('Coverts','ffffff',.79,tex=255*f[:,:,None]*rgb(c))

 for c in ['11131b','ffda7f','fff6da','c33832','1d9a86','255795']:m.mat('Accent '+c,c,.39)
 h=r*(2.9 if big else 1.33) if ground else 0
 if peng:h=L*.55
 up=.74 if big else .29
 Z=L*(.23 if ground else .44);Y=h+(L*(1.11 if name in ['Ostrich','Flamingo','Swan'] else up) if big else r*.66)
 if peng:Y=h+L*.49;Z=.035
 W=span/2
 bones=[('Body',-1,np.zeros(3)),('Neck',0,np.array([0,h,L*.21])),('Skull',1,np.array([0,Y,Z]))]
 for s in (1,-1):
  for k,q in enumerate([.08,.42,.68]):bones.append((('Left' if s==1 else 'Right')+str(k),0 if k==0 else len(bones)-1,np.array([s*W*q,h,0.])))
 m.rig(bones)
 sweep(m,[[0,h,-.53*L,r*.04,r*.03],[0,h,-.35*L,r*.64,r*.61],[0,h,-.07*L,r,r],[0,h,.2*L,.94*r,r],[0,h+.16*r,L*.39,.54*r,.65*r],[0,h+.24*r,L*.47,.03*r,.03*r]],0,0)
 if peng:oval(m,[0,h,0],[r,.53*L,r],0,0)
 if big or ground:
  sweep(m,[[0,h,.22*L,.61*r,.64*r],[0,h+.34*(Y-h),Z+.12*L,.86*H,.81*H],[0,h+.72*(Y-h),Z-.04*L,.62*H,.66*H],[0,Y,Z,.93*H,.91*H]],2,1,1)
 if name in ('Owl','Sparrow','Parrot'):H*=1.1
 oval(m,[0,Y,Z],[H,H,H*1.09],2,2)
 if name in ['Woodpecker','Kingfisher','Hummingbird','Robin','BlueJay','Magpie','Starling','Oriole','Dove','Swallow','Hoopoe','Waxwing','Cardinal','Myna']:
  for side in (-1,1):
   cord(m,[[side*.97*H,Y+.21*H,Z+.04*H],[side*.87*H,Y+.13*H,Z-.36*H],[side*.59*H,Y+.04*H,Z-.79*H]],[.094*H,.132*H,.033*H],6 if name in ('Kingfisher','Robin','Dove') else 4,2)
 if name in ['Macaw','Cockatoo','Puffin','Toucan','Pelican']:
  for side in (-1,1):
   oval(m,[side*.812*H,Y+.06*H,Z+.25*H],[.217*H,.389*H,.47*H],6,2)
 if name in ('Puffin','Toucan'):
  for j in [.34,.72]:
   w=H*.41*(1-j**1.7+.05);z0=Z+.77*H+B*j*(1.32 if name=='Puffin' else 1)
   oval(m,[0,Y-.091*H,z0],[w,.62*H*(1-j*j+.046),.028*B],7 if j<.5 else 5,2)
 if name=='Pelican':
  oval(m,[0,Y-.328*H,Z+.72*H+.434*B],[.491*H,.472*H,.479*B],5,2)
 if name in ('Ibis','Crane','Heron','Stork','Albatross','Hoopoe'):B*=1.23
 if name=='Robin':
  oval(m,[0,Y-.57*H,Z+.26*H],[.89*H,.797*H,.69*H],0,2)
 if name=='Owl':
  for side in (-1,1):
   oval(m,[side*.47*H,Y,Z+.73*H],[.49*H,.61*H,.209*H],0,2)
   for a,d,material in [(.287,.91,5),(.194,1.06,4),(.037,1.24,6)]:oval(m,[side*.429*H,Y+.12*H,Z+d*H],[a*H]*3,material,2)
 if name in ('Eagle','Hawk','Falcon','Kestrel','Kite'):
  for side in (-1,1):
   cord(m,[[side*.64*H,Y+.41*H,Z+.71*H],[side*.92*H,Y+.42*H,Z+.29*H],[side*.82*H,Y+.43*H,Z-.3*H]],[.088*H,.128*H,.04*H],2,2)
 if name=='Sparrow':
  oval(m,[0,Y-.58*H,Z+.44*H],[.7*H,.66*H,.52*H],4,2)
 if name=='Parrot':
  oval(m,[0,Y-.32*H,Z+H],[.23*H,.155*H,.28*H],3,2)

 thick=.37 if name in ("Goose","Swan") else .65 if name in ['Toucan','Puffin','Pelican'] else .4 if hook else .22
 sweep(m,[[0,Y-H*(.08+(.59 if hook else .23 if name in ['Ibis','Hoopoe'] else .04)*q**3),Z+H*.77+B*q*(1.32 if name=='Puffin' else 1),H*(.409 if name in ('Puffin','Toucan') else thick)*(1-(.51 if name in ("Goose","Swan") else 1)*q**1.7+.03),H*thick*(1-q**2+.03)] for q in np.linspace(0,1,9)],3,2)
 for s in [-1,1]:
  for rad,dx,dy,col in [] if name=="Owl" else [(.211,.918,.14,5),(.177,1.012,.15,4),(.044,1.171,.20,6)]:oval(m,[s*H*dx,Y+H*dy,Z+.283*H],[rad*H]*3,col,2)
  if not ground and not big:
   cord(m,[[s*r*.36,h-.61*r,-.12*L],[s*r*.46,h-.72*r,-.29*L],[s*r*.53,h-.59*r,-.45*L]],[r*.107,r*.068,r*.031],3,0)
  if name in ['Swan','Goose','Flamingo','Stork','Heron','Crane','Pelican','Ibis']:
   oval(m,[s*.158*H,Y+.053*H,Z+.975*H],[.059*H,.071*H,.112*H],4,2)
  if name in ['Heron','Crane','Stork','Ibis','Vulture']:
   cord(m,[[s*.47*H,Y+.72*H,Z-.11*H],[s*.41*H,Y+.68*H,Z-.94*H],[s*.18*H,Y+.37*H,Z-1.57*H]],[.068*H,.107*H,.011*H],4,2)
  if ground:
   leg=.16*L if not peng else .05
   cord(m,[[s*r*.48,h,0],[s*r*.62,.62*h,leg*.38],[s*r*.72,.31*h,-leg*.36],[s*r*.75,.035*r,leg*.16]], [r*.29,r*.17,r*.059,r*.066],3,0)
   for d in [-1,0,1]:cord(m,[[s*r*.75,.04*r,leg*.16],[s*r*.75+d*r*.25,.028*r,.72*leg]],[r*.046,r*.009],3,0)
  elif big:
   cord(m,[[s*r*.46,h,-.17*L],[s*r*.49,h-.49*r,-.64*L],[s*r*.52,h-.31*r,-1.14*L]],[r*.12,r*.044,r*.03],3,0)
  base=3 if s==1 else 6
  def skin(v):
   u=np.interp(abs(v[:,0])/W,[0,.08,.39,.67,1],[0,0,1,2,2]);a=np.floor(u);d=u-a
   return np.c_[base+a,base+np.minimum(a+1,2),0*a,0*a],np.c_[1-d,d,0*d,0*d]
  u,v=np.meshgrid(np.linspace(.002,1,31),np.linspace(-1,1,15))
  def wing(u,v):
   if ground:return np.stack([s*(r*.77+r*.41*sin(u*pi*.87)),h+r*(.46-u*.91+v*.54*sin(u*pi)**.5),L*(.21-u*.69)],2)
   return np.stack([s*W*u,h+r*.47*sin(u*pi)+.065*C*(1-v*v),C*(.14-(.93 if name in ['Swift','Swallow','Kite','Falcon'] else .48)*u**2+v*.42*(1.01-u**3)**.48)],2)
  surface(m,wing(u,v),1,skin,reverse=s==1)
  a,b=np.meshgrid(np.linspace(-1,1,7),np.linspace(0,1,16))
  for k in range(14):
   t=(k+1)/15
   q=np.clip(.12+.71*t+.058*a*(.045+sin(pi*b)**.54)+.063*b,.004,.995)
   p=wing(q,.36-b*1.12);p[:,:,1]+=(.023+.012*(1-a*a)+.001*k)*C
   surface(m,p,4 if k>10 else 1,skin,reverse=s==1)
  for k in range(18):
   t=(k+1)/19;q=(.06+t*.72+b*(.03+.196*t)+.043*a*(.01+sin(pi*b)**.46))
   q=np.clip(q,.002,.999)
   p=wing(q,-b*(1.6+.19*t));p[:,:,1]+=.015*C*(1-a*a)+.002*C*k
   if ground:p[:,:,0]+=s*r*(.05+.09*b)
   surface(m,p,4 if k>12 else 6 if k in [8,9] and i%3==0 else 1,skin,reverse=s==1)
 for j in range(15):
  q=(j-7)/7;a,b=np.meshgrid(np.linspace(-1,1,7),np.linspace(0,1,18))
  fan=name in ['Peacock','Turkey']
  length=T*(1-(.57 if name in ['Swallow','Kite'] else -.13)*(1-abs(q)))
  x=r*.4*q+b*q*(.65*length if fan else .89*r)+r*.23*a*(.02+sin(pi*b)**.44)
  y=h+.09*r*q*q+b*(.69*length if fan else -.09*r)
  z=-.33*L-b*length*(.34 if fan else 1)
  surface(m,np.stack([x,y,z],2),8 if name=='Peacock' else 1,0)
  if name=='Peacock':
   for d,mat in [(.045,5),(.029,9),(.016,4)]:oval(m,[x[-2,3],y[-2,3],z[-2,3]+(.045-d)],[d,d,.012],mat,0)

 if name in ['Hoopoe','Cockatoo','Chicken','BlueJay','Cardinal','Waxwing','Peacock']:
  for k in range(6):cord(m,[[0,Y+.68*H,Z],[0,Y+H*(1.23+.33*sin(k*.6)),Z-H*k*.27]],[H*.137,H*.064],7 if name=='Chicken' else 5 if name=='Cockatoo' else 2,2)
 t=np.linspace(0,3,61);q=2*pi*t/3;o=q*0
 m.clip('Look',t,{1:np.c_[3*sin(q),8*sin(q),o],2:np.c_[6*sin(2*q),13*sin(q+.2)**3,4*cos(q)]})
 if not ground:
  t=np.linspace(0,1/rate,57);q=t*rate*2*pi
  for label,amp in [('Flight',1.),('Glide',.09)]:
   tracks={}
   for base,s in [(3,1),(6,-1)]:
    for k,A in enumerate([31,15,17]):tracks[base+k]=np.c_[(2+2*k)*sin(q)*amp,s*5*cos(q)*amp,s*(A*(.93*sin(q-.53*k)+.07*sin(2*q-.79*k))*amp+[6,-3,-6][k])]
   m.clip(label,t if label=='Flight' else t*rate*2.4,tracks)
 save93(m,i,name)

for num in map(int,sys.argv[2:]):
 if num<=6:bird(num-1,birds[num-1])
 else:fly('BRD_%03d'%num)
