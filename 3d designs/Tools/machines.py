"""Illustrative rotating assemblies. Local Y is the rotational axis."""
from mesh import *
from numpy import pi,cos,sin
from materials import tile
from joinery import Shop
from collections import defaultdict
class Machine(Shop):
 def __init__(self,i):
  self.parts=defaultdict(list);self.m=Model()
  for name,col,r,metal in [('Steel','969eaa',.37,1),('Brass','d49851',.32,1),('Iron','4f5a65',.48,1),('Enamel','2e7787',.32,0),('Seal','242931',.79,0),('Copper','b96739',.35,1)]:
   self.m.mat(name,'ffffff',r,metal,tile(i,name,col,round(r*100),'brushed',64)['BaseColor'])
 def ring(self,m,profile,segments=64,mod=None):
  ang=np.linspace(0,2*pi,segments+1)[None,:]
  r,y=np.array(profile+[profile[0]]).T
  rad=r[:,None]+ang*0
  if mod:rad=mod(ang,rad,y[:,None])
  p,f=grid(np.stack([rad*sin(ang),y[:,None]+ang*0,rad*cos(ang)],2))
  uv=np.stack([ang/(2*pi)+rad*0,y[:,None]*4+ang*0],2).reshape(-1,2)
  self.put(m,p,f,uv)
 def race(self,m,outer,inner,y,h):
  edge=min((outer-inner)*.16,h*.14)
  self.ring(m,[(inner+edge,y),(inner,y+edge),(inner,y+h-edge),(inner+edge,y+h),(outer-edge,y+h),(outer,y+h-edge),(outer,y+edge),(outer-edge,y)])
 def studs(self,n,r,y,d,thickness,m=0):
  for a in np.arange(n)*2*pi/n:
   pos=[r*sin(a),y+thickness/2,r*cos(a)]
   o=tm.creation.cylinder(radius=d,height=thickness,sections=6)
   v=o.vertices[:,[0,2,1]]+pos;self.put(m,v,o.faces[:,::-1],v[:,::2]*6)
 def export(self,i,name,spin=True):
  if spin:
   self.m.rig([('Rotor',-1,np.zeros(3))])
   t=np.linspace(0,3,37);self.m.clip('Spin',t,{0:np.c_[t*0,t*120,t*0]})
  for mat,parts in self.parts.items():
   v,f,uv=zip(*parts);shift=np.cumsum([0]+list(map(len,v)))
   def weights(p):return np.zeros((len(p),4),int),np.tile([1.,0,0,0],(len(p),1))
   self.m.part(np.vstack(v),np.vstack([a+b for a,b in zip(f,shift)]),mat,np.vstack(uv),weights if spin else None)
  self.m.save('Mechanical Components/MEC_%03d_%s.glb'%(i+1,name))
def build(i):
 k,j=divmod(i,5);s=Machine(i);h=.024+.004*j;n=4+j
 if k==0:
  teeth=[12,18,24,32,40][j];r=.004*teeth
  def teethform(t,R,y):
   phase=t*teeth+y*[0,0,35,-54,65][j]
   return R+np.clip(.5+cos(phase),0,1)*.008*(R>r*.92)
  s.ring(0,[(.019,0),(.019,h),(r-.002,h),(r,h-.002),(r,.002),(r-.002,0)],teeth*12,teethform)
  s.race(1,.024,.012,0,h+.009);s.race(2,r*.84,r*.78,h,.002)
 elif k==1:
  radius=.063+.012*j;s.race(0,radius+.022,radius+.012,0,.027);s.race(0,radius-.012,radius-.027,0,.027)
  for a in np.arange(n*3)*2*pi/(n*3):
   o=tm.creation.icosphere(2);v=o.vertices*.01198+[radius*sin(a),.0135,radius*cos(a)]
   s.put(0,v,o.faces,v[:,::2])
  s.race(1,radius+.009,radius-.009,.021,.002)
  s.race(1,radius+.009,radius-.009,.004,.002)
 elif k==2:
  # Belt pulleys. Each groove has distinct shoulders and a tapered root.
  profile=[(.015,0),(.015,.02*(j+1)),(.086,.02*(j+1))]
  for idx in reversed(range(j+1)):
   y=idx*.02;profile.extend([(.086,y+.017),(.069,y+.012),(.069,y+.008),(.086,y+.003),(.086,y)])
  s.ring(2,profile);s.race(1,.032,.012,0,.02*(j+1)+.013)
 elif k==3:
  s.race(2,.07,.026,0,.025);s.race(0,.12,.068,.011,.014)
  s.race(1,.045,.026,.024,.016);s.studs(n,.055,.025,.006,.008)
  s.race(2,.118,.071,.002,.004)
  for a in np.arange(n*4)*pi/(2*n):
   s.box(2,[.091*sin(a),.008,.091*cos(a)],[.009,.006,.009],.001)
 elif k==4:
  t=np.linspace(0,2*pi*(4+2*j),28*(4+2*j)+1);a=np.linspace(0,2*pi,13)[:,None]
  rr=.043+.006*cos(a)+[0,.022,-.016,.018,-.018][j]*(t/t.max() if j<3 else sin(t/t.max()*pi))
  v,f=grid(np.stack([rr*cos(t),.006+.006*sin(a)+.022*t/(2*pi),rr*sin(t)],2))
  s.put(5 if j%2 else 0,v,f,v[:,:2])
 elif k==5:
  s.race(0,.084,.041,0,.02);s.race(2,.055,.041,.02,.038+.015*j)
  s.race(0,.066,.041,.058+.015*j,.017);s.studs(n,.071,.02,.008,.011,1)
  s.race(4,.054,.044,.075+.015*j,.003)
 elif k==6:
  s.race(0,.024,.006,0,.224+.024*j);s.race(1,.041,.024,.024,.034)
  for l in range(j+1):s.race(2,.058-l*.004,.023,.079+.024*l,.014)
  s.race(0,.035,.022,.181+.024*j,.022)
 elif k==7:
  s.race(2,.106,.014,0,.013);s.race(1,.033,.014,.013,.044)
  for a in np.arange(n)*2*pi/n:
   t,u=np.meshgrid(np.linspace(0,1,19),np.linspace(0,1,7))
   theta=a+t*(.48+.08*j);R=.031+t*.073
   P=np.stack([R*cos(theta),.012+u*(.044-.018*t),R*sin(theta)],2)
   v,f=grid(P);s.put(3,v,f,v[:,:2]);s.put(3,v+np.array([.001,0,.001]),f[:,::-1],v[:,:2])
 elif k==8:
  s.race(2,.057,.016,0,.16);s.race(0,.071,.016,0,.015);s.race(0,.071,.016,.145,.015)
  for l in range(n+2):s.race(0,.083,.056,.018+l*.12/(n+2),.005)
  s.studs(n,.053,.16,.006,.009);s.race(1,.032,.016,.16,.03)
 else:
  s.race(3,.086,.054,0,.022);s.race(0,.066,.054,.022,.128+.012*j)
  s.race(3,.086,.054,.15+.012*j,.022);s.studs(n,.075,.172+.012*j,.008,.011)
  for l in range(j+1):s.race(1,.071,.064,.048+l*.026,.009)
 s.export(i,['Gear','Bearing','Pulley','Vented_disc','Spring','Flange','Shaft','Impeller','Cooling_sleeve','Coupling'][k],k in [0,2,3,6,7])
if __name__=='__main__':
 for i in range(50):build(i)
