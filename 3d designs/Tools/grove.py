"""Curved leaf surfaces and branching plants. Stylized growth forms, not taxonomic specimens."""
from joinery import *
from numpy import pi,cos,sin
up=np.array([0.,1.,0.])
def direction(a):return np.array([cos(a),0,sin(a)])
class Plant(Shop):
 def __init__(self,i):
  self.m=Model();self.parts=defaultdict(list);self.rng=np.random.default_rng(901+i)
  for j,c in enumerate(['664733','42652c','789939','315936','aec250','c78f49','e8c75c']):
   t=tile(i,'Bark' if j==0 else 'Leaf',c,'74','bark' if not j else 'plume',64)['BaseColor']
   self.m.mat('Cambium' if j==0 else 'Foliage '+str(j),'ffffff',.79,tex=t)
 def stem(self,a,b,r1,r2,mat=0,n=8):
  k=unit(b-a);side=unit(np.cross(k,[.31,.11,1]));front=np.cross(k,side)
  t=np.linspace(0,2*pi,n+1)[:,None]
  loop=cos(t)*side+sin(t)*front
  v,f=grid(np.stack([a+r1*loop,b+r2*loop]))
  self.put(mat,v,f[:,::-1],np.c_[np.tile(t[:,0]/(pi*2),2),np.repeat([0,1],n+1)])
 def leaf(self,start,delta,side,width,bow,mat,seg=5):
  t=np.linspace(0,1,seg+1)[:,None,None];s=np.array([-1,0,1])[None,:,None]
  curve=sin(t*pi);shape=.013+curve**.77*(1.19-.42*t)
  p=start+delta*t+curve*bow*up+width*shape*(side*s-.32*abs(s)*up)
  v,f=grid(p);uv=np.stack(np.meshgrid([0,.5,1],np.linspace(0,1,seg+1)),2).reshape(-1,2)
  # Independent reverse faces for engines forcing back-face culling.
  self.put(mat,v,f,uv);self.put(mat,v-up*.00014,f[:,::-1],uv)
 def palm(self,j,kind):
  H=[4.2,6.1,8,5.5,9.2][j]*(.46 if kind==1 else 1)
  scale=H**.56;prev=up*0;r=.065*scale
  for step in range(1,18):
   t=step/17;point=up*H*t+direction(j)*H*(.11*sin(t*pi*.73)+.025*(j-2)*t*t)
   radius=.054*scale*(1+.74*np.exp(-t*12)+.18*sin(t*8))
   self.stem(prev,point,r,radius,0 if kind==0 else 2,12)
   self.stem(.93*point+.07*prev,point,radius*1.07,radius*1.1,5 if kind==0 else 1)
   prev=point;r=radius
  count=11+j
  for i in range(count):
   a=i*2.4+j;D=direction(a);S=direction(a+pi/2);pitch=i/count
   L=scale*(.86+.27*self.rng.random());delta=L*(D*(1-.49*pitch)+up*(pitch*1.33-.53))
   if kind==1:self.leaf(point,delta,S,L*.151,L*.32,1+i%4,16);continue
   q=point
   for k in range(1,13):
    t=k/12;tip=point+t*delta+up*L*.27*sin(pi*t)
    self.stem(q,tip,.015*L*(1.1-t),.014*L*(1.08-t),2,5)
    if k>=2:
     for side in [-1,1]:
      self.leaf(q,(S*side*.174+D*.106-up*(.103+.06*t))*L*sin(t*2.71),D,L*.026,.03*L,1+(i+k)%3,3)
    q=tip
 def canopy(self,j,kind):
  H=[3.8,5.1,6.8,4.7,7.7][j];rng=self.rng
  trunk=up*H*(.45 if kind==0 else .33)+direction(j)*H*.032
  self.stem(up*0,trunk,H*.048,H*.026,0,11)
  for a in np.arange(6)*pi/3:self.stem(trunk*.39,direction(a)*H*.114+up*.018,H*.033,H*.009)
  for b in range(8+j):
   a=2.4*b;D=direction(a);s=trunk*(.69+.31*b/(7+j));end=s+H*(D*rng.uniform(.12,.28)+up*rng.uniform(.21,.43))
   self.stem(s,end,.021*H,.008*H)
   for k in range(4):
    o=end+(s-end)*rng.uniform(0,.43);angle=a+rng.uniform(-1.96,1.96)
    p=o+H*(direction(angle)*.135+up*rng.uniform(.055,.24));self.stem(o,p,H*.008,H*.002)
    for l in range(17):
     theta=2.4*l+a;u=p+(o-p)*rng.uniform(0,.57)
     vec=direction(theta)*rng.uniform(.052,.158)+up*rng.uniform(-.095,.08)
     if kind==1:vec=vec*.62-up*.16
     self.leaf(u,H*vec,direction(theta+pi/2),H*(.035 if not kind else .019),.038*H,int(rng.choice([1,2,3,4],p=[.36,.31,.25,.08])),3)
 def tuft(self,j,kind):
  rng=self.rng
  for b in range([1,3,4,6,8][j]):
   p=direction(b*2.4)*(.06*b if kind!=2 else .11*b);h=rng.uniform(.48,1.12)
   if kind==2:
    self.stem(p,p+up*h,.015,.009,1)
    for k in range(9):
     a=2.4*k;self.leaf(p+up*h*(.15+.08*k),direction(a)*.28+up*.1,direction(a+pi/2),.047,.105,k%3+1)
    for k in range(13):
     a=2*pi*k/13;self.leaf(p+up*h,direction(a)*.132+up*.03,direction(a+pi/2),.038,.036,6)
    ob=tm.creation.icosphere(2);v=ob.vertices*[.065,.036,.065]+p+up*(h+.023);self.put(0,v,ob.faces,v[:,::2])
   else:
    for k in range(27):
     a=2.4*k+j;D=direction(a);S=direction(a+pi/2);q=k/27
     width,spread,high,bow=[(.065,.41,.54,.044),(.012,.34,.89,.17),(),(.087,.38,.39,.16),(.023,.67,.54,.2),(.036,.26,1.11,.06)][kind]
     self.leaf(p,h*(D*spread*(1-q)+up*high*(q+.14)*rng.uniform(.7,1.2)),S,width*h,bow*h,k%3+1,8)
names=['Palm','Banana','Broadleaf','Willow','Agave','Meadow','Sunflower','Hosta','Sedge','Rush']
if __name__=='__main__':
 for i in range(50):
  k,j=divmod(i,5);s=Plant(i)
  if k<2:s.palm(j,k)
  elif k<4:s.canopy(j,k-2)
  else:s.tuft(j,k-4)
  s.finish('Trees and Plants/PLT_%03d_%s.glb'%(i+1,names[k]))
