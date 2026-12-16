"""Two-link IK in bind space, +Z travel. Walk is in-place. Add SPEED*t in world space."""
from mesh import *
from numpy import pi,sin,cos
SPEED=.81
DURATION=1.2
def align(a,b):
 a=unit(a);b=unit(b);cross=np.cross(a,b)
 return Rotation.from_rotvec(unit(cross)*np.arctan2(np.linalg.norm(cross),a@b))
def walk(m,bones):
 b=np.array([x[-1] for x in bones]);t=np.linspace(0,DURATION,73)
 tracks={k:[] for k in range(1,len(b))}
 shift=[]
 for sec in t:
  p=sec/DURATION;ang=p*2*pi
  rot=lambda x,y,z: Rotation.from_euler('xyz',[x,y,z],degrees=True)
  pose={k:Rotation.identity() for k in tracks}
  pelvis=rot(0,-4*cos(ang),-1.6*sin(ang))
  pose[1]=pelvis;pose[2]=pelvis.inv()*rot(2,4*cos(ang),1.5*sin(ang));pose[4]=rot(-2,-3*cos(ang),-1.5*sin(ang))
  offset=np.array([.026*sin(ang),-.047-.012*cos(2*ang),0])
  shift.append(offset)
  for start,side in [(9,1),(16,-1)]:
   f=(p+(0 if side==1 else .5))%1
   u=max(0,(f-.56)/.44);lift=sin(pi*u)**2
   travel=SPEED*DURATION*(.28-f+u*u*(3-2*u))
   ankle=b[start+2].copy();ankle[0]=side*.093;ankle+=np.array([0,.084*lift,travel])
   hip=b[1]+offset+pelvis.apply(b[start]-b[1])
   a,c=b[start+1]-b[start],b[start+2]-b[start+1]
   l=np.linalg.norm(ankle-hip);axis=unit(ankle-hip);along=(a@a-c@c+l*l)/(2*l)
   knee=hip+along*axis+unit([0,0,1]-axis*axis[2])*np.sqrt(max(0,a@a-along**2))
   upper=align(a,knee-hip);lower=align(c,ankle-knee)
   pose[start]=pelvis.inv()*upper;pose[start+1]=upper.inv()*lower;pose[start+2]=lower.inv()*rot(11*lift,0,0)
   pose[start-3]=rot(14*side*cos(ang),0,-side*28)
   pose[start-2]=rot(16+3*side*cos(ang),0,side*6)
  for k in tracks:tracks[k].append(pose[k].as_euler('xyz',degrees=True))
 m.clip('Walk',t,tracks)
 a=m.j['animations'][-1];a['channels'].append(dict(sampler=len(a['samplers']),target=dict(node=1,path='translation')))
 a['samplers'].append(dict(input=a['samplers'][0]['input'],output=m.acc(shift),interpolation='LINEAR'))
