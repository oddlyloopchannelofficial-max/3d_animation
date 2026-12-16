"""Local skeletal layers. Original Walk/Observe clips remain separately addressable."""
import numpy as np
from numpy import sin,cos,pi
from scipy.spatial.transform import Rotation
from gait import walk
def bones(g):
 result=[]
 for j in g['skins'][0]['joints']:
  node=g['nodes'][j];p=next((k-1 for k,x in enumerate(g['nodes']) if j in x.get('children',[])),-1)
  result.append((node['name'],p,np.array(node['translation'])+(result[p][2] if p>=0 else 0)))
 return result
def channel(m,clip,j,t,v):
 a=clip['samplers'];clip['channels'].append(dict(sampler=len(a),target=dict(node=j+1,path='translation')))
 a.append(dict(input=m.acc(t),output=m.acc(v),interpolation='LINEAR'))
def human(m):
 g=m.j;b=bones(g)
 if not any(a['name']=='Walk' for a in g.get('animations',[])):walk(m,b)
 # Smooth reach, elbows fold before the shoulder settles. Avoid discontinuities at the loop.
 t=np.linspace(0,4.2,127);u=t/t[-1];a=u*2*pi;o=0*t
 def curve(x):
  x=np.clip(x,0,1);return x**3*(10-15*x+6*x*x)
 def window(l,r,w):return curve((t-l)/w)*curve((r-t)/w)
 r=window(.25,3.79,1.03);head=window(.03,3.57,.87);pulse=window(1,3.1,.49)*sin((t-1)*2*pi*1.62)
 m.clip('Greet',t,{2:np.c_[-1.5*sin(a),3*head,o],3:np.c_[1.6*sin(a),3*r,-1.3*r],4:np.c_[-3*head,5*head,o],5:np.c_[3*head+3*pulse,7*head,-4*head],6:np.c_[-22*r,8*r,-25+61*r],7:np.c_[-64*r,-7*r,56*r],8:np.c_[-6*r,8*pulse,16*pulse],13:np.c_[2*sin(a),o,26+1.5*sin(a)]})
 m.clip('Inspect',t,{1:np.c_[7*r,o,o],2:np.c_[13*r,5*head,o],3:np.c_[9*r,-3*r,2*r],4:np.c_[6*head,o,o],5:np.c_[8*head,-7*head+3*sin(a),-3*r],6:np.c_[-31*r,6*r,-24+7*r],7:np.c_[-26*r,9*r,3*r],13:np.c_[-19*r,o,24-5*r],14:np.c_[-23*r,-11*r,o]})
 # Three-part bend with hip hinge and compensating shin rotations.
 r=window(.27,4,1.46);q={1:np.c_[19*r,o,o],2:np.c_[17*r,o,o],3:np.c_[11*r,o,o],5:np.c_[-12*r,o,o]}
 for leg in [9,16]:
  q[leg]=np.c_[-42*r,o,o];q[leg+1]=np.c_[47*r,o,o];q[leg+2]=np.c_[-24*r,o,o]
 for j,s in [(6,1),(13,-1)]:q[j]=np.c_[-46*r,o,-23*s+6*r*s]
 m.clip('Bend',t,q)
 shifts=[]
 for leg in [9,16]:
  vec=np.diff([b[j][2] for j in [1,leg,leg+1,leg+2]],axis=0)
  shifts.append(sum(v-Rotation.from_euler('x',r[:,None]*ang,degrees=True).apply(v) for ang,v in zip([19,-23,24],vec)))
 channel(m,g['animations'][-1],0,t,np.mean(shifts,axis=0))
def steering(m):
 b=bones(m.j);t=np.linspace(0,4,121);o=t*0;phi=sin(pi*t/2)*.278
 L=max(x[2][2] for x in b)-min(x[2][2] for x in b)
 if L<.1:return
 q={}
 for i,(_,_,p) in enumerate(b[1:],1):
  turn=np.arctan2(L*sin(phi),L*cos(phi)-p[0]*sin(phi)) if p[2]>.01 else o
  q[i]=np.c_[o,np.rad2deg(turn),o]
 m.clip('Steer',t,q)
def animal(m,i):
 t=np.linspace(0,1,61);q=t*2*pi;o=q*0
 if i in (7,8,24,25):
  m.clip('Scent',3.8*t,{1:np.c_[21*(1-cos(q)),7*sin(q),o],2:np.c_[-5*(1-cos(q))+1.7*sin(8*q),13*sin(2*q),o],3:np.c_[o,(23 if i==7 else 9)*sin(3*q),o]})
 elif i in [14,15,31]:
  m.clip('Nod',3.3*t,{1:np.c_[6*(1-cos(q)),2*sin(q),o],2:np.c_[9*(1-cos(2*q)),3*sin(q),o],3:np.c_[o,9*sin(q)**5,o]})
 elif i in [34,35,36]:
  m.clip('CheckHand',t*4.7,{2:np.c_[8*(1-cos(q)),-12*(1-cos(q)),o],3:np.c_[-11*(1-cos(q)),o,o],4:np.c_[-22*(1-cos(q)),o,o],5:np.c_[o,19*sin(q),o]})
 elif i==37:
  # Crouch, lift and settle the head and short forelimbs over the ballistic flight.
  clip=next(a for a in m.j['animations'] if a['name']=='Hop')
  t=np.linspace(0,.84,51);r=t/.84;o=r*0
  for j in [3,6]:
   clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=j+1,path='rotation')))
   clip['samplers'].append(dict(input=m.acc(t),output=m.acc(Rotation.from_euler('x',13*sin(2*pi*r[:,None]),degrees=True).as_quat()),interpolation='LINEAR'))
 elif i==45:
  m.clip('Paddle',t*3.1,{1:np.c_[o,7*sin(q),o],**{j:np.c_[o,(27 if j<4 else 18)*sin(q+(j in [3,4])*pi),8*cos(q)] for j in range(2,6)}})
def bird(m,i):
 t=np.linspace(0,1,57);u=2*pi*t;o=t*0
 if i in [13,14,18,19,44,45,46]:
  a=sin(pi*t)**4
  m.clip('Forage',t*(2.1 if i==14 else 3.3),{1:np.c_[34*a,8*sin(u),o],2:np.c_[19*a-5*sin(3*u),o,o]})
 else:
  m.clip('Bank',t*2.9,{0:np.c_[2*sin(u),o,17*sin(u)**3],2:np.c_[o,8*sin(u),-11*sin(u)**3],**{j:np.c_[o,o,(-1 if j==6 else 1)*(7+6*sin(u))] for j in (3,6)}})
