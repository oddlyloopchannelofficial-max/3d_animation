"""Village to workshop, a 45-second continuous integration test."""
from village import *
from geometry import mat_rot_x
from scipy.interpolate import CubicSpline
from PIL import ImageDraw,ImageFont
import json
# metres, Y up. Camera first, look-at second.
keys=[
(0, [24,29,49],[0,7,-24]),(3,[10,16,23],[0,2,-9]),(6,[2,4,4],[0,1,-3]),
(8,[1.46,1.7,1.18],[0,1,-2]),(10,[2.26,1.25,.88],[0,1,-.4]),(12,[2.95,1.54,.75],[0,1,1.22]),
(14,[2.46,1.79,1.74],[.4,2.76,3.48]),(16,[.4,2.47,3.18],[.1,3.49,6.8]),
(18,[-.84,3.29,6.86],[0,3.6,12.64]),(20,[-.4,2.95,10.84],[4.63,1.54,16.1]),
(22,[2.58,1.32,11.54],[.2,.84,16.45]),(24,[-2.18,1.85,12.34],[-7.17,1.03,16.53]),
(25,[-2.57,2.44,12.07],[-9.12,1.35,12.5]),(26,[-2.78,2.68,11.72],[-6.26,1.3,7.86]),(28,[-2.52,2.23,9.06],[-2.57,1.2,4.61]),
(30,[-1.29,1.48,6.84],[-2.95,1.15,4.21]),(32,[-1.13,1.39,5.83],[-2.62,1.15,3.81]),
(34,[-1.71,1.19,5.25],[-2.44,.89,4.73]),(36,[-1.76,1.12,5.47],[-2.28,.82,5.22]),
(37,[-1.71,1.19,5.62],[-2.33,.82,5.38]),(38,[-1.936,1.11,5.88],[-2.41,.807,5.61]),(39.5,[-2.35,1.32,6.37],[-2.46,.844,5.61]),
(41,[-1.35,1.96,8.6],[-2.47,1.15,4.35]),(43,[2.1,9,16],[0,1,-3]),(45,[10.5,24,29],[0,2,-9])]
def street():
 # Keep a full cross street clear at Z=16.5.
 items=[pavement(90,90,0,-.032,'7d884b','fleck'),pavement(1.59,60,0,-.003,'bc9163','pores')]
 road=pavement(3.41,85,0,0,'505660','fleck');road.matrix=mat_translate(0,0,16.5)@mat_rot_y(pi/2);items.append(road)
 for i,x,z in [(1,0,-14),(3,-11,-7),(7,12,-7),(17,-15,5),(5,15,4),(14,-14,31),(9,15,32)]:
  items+=place('HSE_MOD_%03d'%i,x,0,z,1,0 if not x else -np.sign(x)*pi/2)
 for i in range(4):items+=place('TER_00'+str(i+1),-130+87*i,-11,-104,.73)
 for i in range(12):
  side=1 if i%2 else -1;z=-10+1.83*i
  if not(side<0 and z>1):
   items+=place('PLT_%03d'%[1,3,12,6,14,7,4][i%7],side*(4.4+1.05*sin(i)),0,z,.82,i)
   items+=place('PLT_%03d'%[24,34,29,44][i%4],side*2.43,0,z,.85)
 for i in range(12):
  if i not in [8,9,10]:items+=place('PLT_029',(-1)**i*1.95,0,-7+i*1.42,.65,i)
 for i in range(9):
  x=(i-4)*13.7;items+=place('BLD_%03d'%[41,16,19,21,1,7,38,5,43][i],x,0,27.8,1,pi)
  items+=place('PLT_002',x+5,0,21.6,.93,i)
 for i in range(6):items+=place('PLT_012',-7.7,0,-1.5+i*2.4,.76,i)
 items+=place('FUR_009',-2.58,0,5.1,1,pi*.5)+place('FUR_015',-3.63,0,5.1,1,pi*.5)
 items+=place('FUR_024',-4.51,0,4.93,1,pi*.5)+place('FUR_033',-3.71,0,2.62)
 for k,x,z in [(33,-2.62,4.51),(2,-2.28,5.22),(24,-2.84,5.94),(18,-2.73,5.1)]:
  items+=place('OBJ_%03d'%k,x,.76,z)
 for i in range(4):items+=place('OBJ_%03d'%(22+i),-3.13-.36*i,.84,2.63)
 return items
def moving(key):
 p=str(next(Path('.').glob('*/'+key+'*.glb')))
 return SkinnedGLB(p),materials_from_glb(p)
def animate(pair,clip,t,mat):
 batch=pose(*pair,clip,t)
 for it in batch:
  it.matrix=mat
  if it.mesh.uv is not None:it.mesh.uv[:,1]=1-it.mesh.uv[:,1]
 return batch
def render(test=True):
 W,H=(216,384) if test else (1080,1920);r=Renderer(W,H,1);r.shadow_every=2
 e=Environment();e.shadow_radius=18;e.fog_density=.0068;e.exposure=.94;e.bloom_strength=.12
 e.sun_dir=np.array([.56,.79,.248]);e.sun_dir/=np.linalg.norm(e.sun_dir)
 scene=street();saved={id(it.mesh) for it in scene}
 actors=[loadhuman(i) for i in ['HUM_IND_002','HUM_IND_001','HUM_AME_002']]
 gull=moving('BRD_001');car=moving('VEH_001');gear=moving('MEC_003')
 poses=CubicSpline([t for t,c,a in keys],np.array([[c,a] for t,c,a in keys]),bc_type='clamped')
 if not test:
  pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','60','-i','-','-c:v','libx264','-threads','3','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-movflags','faststart','../Village_Tour_45s.mp4'],stdin=subprocess.PIPE)
 start=time.time()
 for frame in (range(0,2700,60) if test else range(2700)):
  t=frame/60;cam,aim=poses(t);items=list(scene)
  if t<31:items+=person(actors[0],.07,-8.5+t*SPEED,t)
  items+=person(actors[1],-2.58,3.64,t,-.11,'Observe')
  if t<23:items+=person(actors[2],-1.02,10.8-t*SPEED,t+.32,pi)
  if 11.9<t<23:
   for j in range(3):
    x=-.18+j*.79+sin(t*1.12+j)*.41;z=7.2+1.96*(t-16)-j*1.34
    items+=animate(gull,'Flight',t+.1*j,mat_translate(x,3.37+.21*j+.18*sin(t+j),z)@mat_rot_y(.13*cos(t+j)))
  if 11<t<32:
   dist=3.66*(t-22)
   items+=animate(car,'Roll',dist/(2*pi*.34),mat_translate(-dist,0,16.54)@mat_rot_y(-pi*.5))
  rotating=animate(gear,'Spin',t,mat_translate(-2.41,.76,5.61))
  for it in rotating:it.highlight=max(0,1-abs(t-38.3)/1.12)*.58
  items+=rotating
  frameimg=r.render(items,[],cam,aim,51,e,t,shadow_center=[0,1,6])
  r._vao_cache={k:v for k,v in r._vao_cache.items() if k[0] in saved}
  if test:Image.fromarray(frameimg).save('/tmp/frame%02d.jpg'%int(t),quality=94)
  else:pipe.stdin.write(frameimg.tobytes())
  if frame%60==0:print(frame,round(time.time()-start,2),flush=True)
 if not test:pipe.stdin.close();assert pipe.wait()==0;print('s/frame',(time.time()-start)/2700)
if __name__=='__main__':render('--render' not in sys.argv)
