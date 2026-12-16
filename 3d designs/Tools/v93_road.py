"""Road fleet. Metres, +Z forward. Rolling cycle covers one tyre circumference."""
from joinery import *
import sys
from scipy.interpolate import PchipInterpolator
class Vehicle(Shop):
 def __init__(self,i):
  self.style=i;self.m=Model();self.parts=defaultdict(list);self.group=0;self.bones=[('Chassis',-1,np.zeros(3))]
  for name,c,rough,metal in [('Paint',['ae4738','265667','d9dcd8','d69834','3b536c','488476'][i%6],.29,.37),('Tyre','22252a',.8,0),('Rim','b5b9bb',.31,.79),('Glass','284253',.19,.44),('Headlight','fcf2ce',.16,.15),('Taillight','b01c1c',.24,.11),('Trim','4a5057',.45,.45),('Cargo','b9babb',.66,.23)]:
   if name in ['Paint','Tyre','Glass','Trim','Rim']:
    y,x=np.mgrid[:128,:128]/128
    rng=np.random.default_rng(i+len(name))
    if name=='Tyre':gain=1+.12*sin(2*pi*32*x+8*abs(y-.5))+.067*rng.normal(size=x.shape)
    elif name=='Glass':gain=.98+.23*cos(2*pi*y)+.04*sin(2*pi*(x+y))
    elif name=='Paint':gain=.97+.024*rng.normal(size=x.shape)
    else:gain=.94+.038*cos(200*y)+.021*rng.normal(size=x.shape)
    self.m.mat(name,'ffffff',rough,metal,tex=255*rgb(c)*gain[:,:,None])
   else:self.m.mat(name,c,rough,metal)
  self.m.mat('Amber','e58522',.22,.04)
  self.m.mat('Daylight','e2f7ff',.17,.08)
  self.m.mat('Inset','10161d',.42,.21)
 def put(self,m,v,f,uv):self.parts[self.group,m].append((v,f,uv))
 def roller(self,side,x,z,r):
  self.group=len(self.bones);c=np.array([x*side,r,z]);self.bones.append(('Wheel_%d'%self.group,0,c))
  for mat,out,inner,start,end in [(1,1,.585,-.36,.35),(2,.61,.50,.24,.38),(6,.55,.01,.175,.24),(2,.23,.005,.26,.41)]:
   t=np.linspace(0,2*pi,65)[None];a=np.array([start,start+.04,end-.04,end,end,end-.02,start,start])[:,None]
   R=np.array([out-.047,out,out,out-.047,inner+.017,inner,inner,out-.047])[:,None]
   a[-1]=start
   v,f=grid(np.stack([a*side+t*0,R*cos(t),R*sin(t)],2))
   # Profile closes at its first ring.
   self.put(mat,c+v*r,f if side<0 else f[:,::-1],v[:,1:])
  for t in np.arange(5)*2*pi/5:
   self.box(10,c+r*np.array([.414*side,.154*cos(t),.154*sin(t)]),r*np.array([.038,.063,.063]),r*.017,t)
  for t in np.arange(3)*2*pi/3:
   self.box(10,c+r*np.array([.407*side,.054*cos(t),.054*sin(t)]),r*np.array([.027,.073,.052]),r*.009,t)
  count=5+self.style%4
  for a in np.arange(count)*2*pi/count:
   self.box(2,c+r*np.array([.31*side,.35*cos(a),.35*sin(a)]),r*np.array([.14,.39,.113]),.006,a)
  self.group=0
 def body(self,mat,rows):
  # Loft around the longitudinal axis with separate cap fans.
  rows=np.array(rows);p=[]
  for z,w,y,h in rows:
   section=[(-.88,0),(-1,.18),(-1,.7),(-.94,.91),(-.78,.991),(0,1),(.78,.991),(.94,.91),(1,.7),(1,.18),(.88,0)]
   p.append([(x*w,y+t*(h-y),z) for x,t in section+[section[0]]])
  v,f=grid(np.array(p));n=len(p[0]);caps=[]
  for k in range(1,n-2):caps.extend([[0,k+1,k],[len(v)-n,len(v)-n+k,len(v)-n+k+1]])
  self.put(mat,v,np.vstack([f,caps]),v[:,1:])
 def finish(self,name,i,r):
  self.m.rig(self.bones)
  for (joint,mat),parts in self.parts.items():
   v,f,uv=zip(*parts);offset=np.cumsum([0]+list(map(len,v)))
   def skin(p):return np.tile([joint,0,0,0],(len(p),1)),np.tile([1.,0,0,0],(len(p),1))
   self.m.part(np.vstack(v),np.vstack([a+b for a,b in zip(f,offset)]),mat,np.vstack(uv),skin)
  t=np.linspace(0,1,73);self.m.clip('Roll',t,{j:np.c_[360*t,t*0,t*0] for j in range(1,len(self.bones))})
  self.m.j['extras']={'roll_metres':float(2*pi*r)}
  self.m.j['asset']['extras']={'source':'Tools/v93_road.py','license':'original','metres_per_roll':float(2*pi*r)}
  self.m.save('out%s/VEH_%03d_%s.glb'%(sys.argv[1],i+1,name))
def road(i,name,L,W,H,r,rear,roof,front,panes,kind):
 if i+1 not in map(int,sys.argv[2:]):return
 s=Vehicle(i);z=L/2;x=W/2;belt=H*(.61 if kind!='bus' else .49)
 spans=[-.64*z,.64*z]
 if kind=='bus':spans=[-.57*z,.62*z]
 if kind in ('freight','pickup'):spans=[-.59*z,.695*z]
 if kind=='freight' and L>=7.4:spans.insert(1,spans[0]+r*2.28)
 s.body(0,[(-z,x*.86,.27,belt*.88),(-z*.94,x*.978,.196,belt),(-z*.72,x,.17,belt),(.61*z,x,.17,belt*.98),(.92*z,x*.99,.201,belt*.89),(z,x*.88,.26,belt*.76)])
 s.box(1,[0,.255,0],[1.58*x,.18,L*.89],.046)
 # cabin with individual glazing pillars
 lo,hi=rear*z,front*z;a,b=roof[0]*z,roof[1]*z
 s.body(3,[(lo,x*.916,belt*.88,belt+.025),(a,x*.851,belt*.91,H-.055),(b,x*.845,belt*.9,H-.056),(hi,x*.9,belt*.88,belt+.006)])
 s.box(0,[0,H-.056,(a+b)/2],[x*1.62,.112,b-a+.102],.054)
 for side in [-1,1]:
  for j in range(panes+1):
   y0=lo+(hi-lo)*j/panes;y1=a+(b-a)*j/panes
   length=np.hypot(H-belt-.06,y1-y0)
   s.box(0,[side*x*.853,(H+belt)/2-.035,(y0+y1)/2],[.095,length+.018,.087],.016,np.arctan2(y1-y0,H-belt-.06))
   if j<panes:
    if kind!='bus':s.box(2,[side*x,belt*.823,y0+.172],[.047,.041,.208],.016)
    if 0<j<panes and kind!='bus':s.box(6,[side*x,.58*belt,y0],[.009,.55*belt,.012],.002)
  s.box(6,[side*x*.914,belt*.989,(hi+lo)/2],[.056,.034,hi-lo],.008)
  s.box(6,[side*x*.97,belt*.943,0],[.064,.046,L*.73])
  s.box(0,[side*x*1.052,belt+.103,hi-.22],[.25,.129,.17],.058)
  s.box(10,[side*x*.669,belt*.614,z],[.408*x,.16,.071],.032)
  s.box(3,[side*x*.669,belt*.614,z+.034],[.371*x,.124,.036],.016)
  s.box(9,[side*x*.664,belt*.642,z+.053],[.337*x,.025,.018],.007)
  s.box(4,[side*x*.597,belt*.593,z+.054],[.137*x,.039,.021],.009)
  s.box(8,[side*x*.816,belt*.593,z+.052],[.043*x,.044,.023],.006)
  s.box(6,[side*x*.937,belt+.061,hi-.223],[.261,.044,.066],.017)
  s.box(3,[side*x*1.052,belt+.104,hi-.301],[.192,.089,.026],.011)
  s.box(8,[side*x*1.063,belt+.088,hi-.137],[.153,.014,.017],.005)
  s.box(10,[side*x*.671,.328,z+.065],[.29*x,.087,.031],.013)
  s.box(4,[side*x*.714,.329,z+.081],[.108*x,.039,.021],.008)
  s.box(5,[side*x*.572,belt*.692,-z-.014],[.302*x,.059,.04],.014)
  s.box(5,[side*x*.724,belt*.69,-z],[.25*x,.174,.072],.023)
  for axle in spans:s.roller(side,x*.96,axle,r)
 for sign in [-1,1]:
  s.box(6,[0,.333,z*sign],[1.89*x,.142,.122],.055)
  s.box(7,[0,.337,(z+.067)*sign],[.44,.099,.013])
 s.box(10,[0,.238,z+.015],[1.72*x,.048,.12],.018)
 for u in np.linspace(-.34,.34,8):s.box(6,[u*x,belt*.592,z+.048],[.016,.182,.011],.003)
 if i in (3,5,7):
  for side in (-1,1):s.box(6,[side*.715*x,H+.024,(a+b)/2],[.062,.058,.86*(b-a)],.021)
 if i in (2,11):s.box(6,[0,belt*.93,-.946*z],[1.65*x,.048,.132],.016)
 s.box(1,[0,belt*.592,z+.013],[.824*x,.212,.074],.021)
 for y in [-.06,0,.06]:s.box(2,[0,belt*.592+y,z+.054],[.79*x,.012,.012])
 if kind=='pickup':
  for side in [-1,1]:s.box(2,[side*x*.82,belt+.044,(-z+lo)/2],[.079,.125,z+lo])
  s.box(1,[0,belt,(-z+lo)/2],[1.53*x,.058,(z+lo)*.88])
 if kind=='bus':
  s.box(2,[0,H+.087,-.14*L],[1.34,.22,L*.37],.085)
  for side in [-1,1]:
   for p in np.linspace(-z*.77,z*.71,panes):
    s.box(6,[side*x,.96,p],[.024,.37,.55],.01)
 if kind=='freight':
  dz=z+lo-.21;zc=-z+dz/2+.074
  if 'Flat' in name:
   s.box(1,[0,belt,zc],[W,.163,dz])
   for side in [-1,1]:
    for k in np.linspace(-dz*.48,dz*.48,6):s.box(6,[side*x,belt+.39,zc+k],[.092,.79,.093])
  else:
   s.box(7,[0,(belt+H)/2+.09,zc],[W,H-belt+.27,dz],.048)
   for side in [-1,1]:
    for k in np.arange(-dz*.46,dz*.47,.24):s.box(2,[side*x,(belt+H)/2+.09,zc+k],[.044,H-belt+.158,.041])
   for k in [-.51,.51]:s.box(6,[x*k,(belt+H)/2,zc-dz/2-.029],[.052,H-belt,.054])
 s.finish(name,i,r)
cars=[
('Sedan',4.68,1.84,1.46,.34,-.73,(-.41,.19),.55,2),
('Hatch',3.79,1.71,1.53,.307,-.92,(-.75,.24),.66,3),
('Sport',4.39,1.94,1.25,.351,-.78,(-.32,.023),.495,1),
('Estate',4.91,1.88,1.54,.354,-.94,(-.801,.185),.55,3),
('City',3.08,1.59,1.52,.29,-.873,(-.691,.25),.78,1),
('Crossover',4.38,1.84,1.71,.368,-.91,(-.617,.25),.69,3),
('Tourer',5.04,1.96,1.45,.364,-.66,(-.41,.04),.48,2),
('Utility',5.08,2.02,1.93,.428,-.972,(-.875,.25),.59,3),
('Pickup',5.42,1.98,1.82,.393,-.28,(-.24,.19),.54,2),
('Single_cab',5.12,1.88,1.73,.382,.022,(.084,.28),.58,1),
('People_carrier',4.83,1.92,1.92,.351,-.96,(-.83,.372),.792,4),
('Fastback',4.8,1.9,1.43,.346,-.87,(-.293,.157),.62,2)]
if __name__=='__main__':
 for i,c in enumerate(cars):road(i,*c,'pickup' if i in [8,9] else 'passenger')
 for i,L in enumerate([5.53,6.93,8.1,9.42,10.38,11.75,12.6,13.25]):
  road(12+i,'Bus_%02d'%(i+1),L,2.16+.05*i,2.72+.081*i,.396+.013*i,-.966,(-.92,.81+.013*i),.972,4+i,'bus')
 for i,L in enumerate([4.93,6.27,7.49,8.24,10.31,5.44,6.95,7.68,9.23,11.31]):
  road(20+i,('Cargo_' if i<5 else 'Flat_')+str(i+1),L,2.03+.086*(i%5),2.57+.139*(i%5),.38+.023*(i%5),1-4.2/L,(1-3.97/L,.73+.031*(i%5)),.958,1+i%2,'freight')
