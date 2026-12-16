"""Opt-in continuity test. Render from 3d designs, with repository renderer on path."""
from show import *
from geometry import mat_scale,mat_translate,mat_rot_y
from scipy.interpolate import PchipInterpolator
from gait import SPEED
from materials import tile
from functools import lru_cache
from math import pi,sin,cos
import subprocess,time
@lru_cache(None)
def asset(key):
 path=next(Path('.').glob('*/'+key+'*.glb'))
 items=build_items(str(path))
 for it in items:it.mesh.uv[:,1]=1-it.mesh.uv[:,1]
 return items
def place(key,x,y,z,scale=1,angle=0):
 M=mat_translate(x,y,z)@mat_rot_y(angle)@mat_scale(scale)
 return [Item(it.mesh,it.material,M@it.matrix) for it in asset(key)]
def pavement(width,z,x,y,col,style):
 p=np.array([[-width,0,-z],[width,0,-z],[width,0,z],[-width,0,z]])
 tex=tile(1,'Soil',col,85,style,192)['BaseColor']
 return Item(Mesh(p,np.tile([0,1,0],(4,1)),p[:,::2]/3,[0,2,1,0,3,2],style),Material('#ffffff',texture=(col,tex),roughness=.9),mat_translate(x,y,0),cast_shadow=False)
def setpieces():
 scene=[pavement(90,90,0,-.032,'848e47','fleck'),pavement(1.59,65,0,-.001,'c8a072','pores')]
 for i,x,z in [(1,0,-14),(3,-11,-7),(7,12,-7),(17,-15,6),(5,13,7),(14,-14,19),(9,14,20)]:
  scene+=place('HSE_MOD_%03d'%i,x,0,z,1,0 if not x else -np.sign(x)*pi/2)
 for i in range(4):scene+=place('TER_00'+str(i+1),-130+87*i,-11,-104,.73)
 for i in range(14):
  side=1 if i%2 else -1;z=-10+1.83*i
  scene+=place('PLT_%03d'%[1,3,12,6,14,7,4][i%7],side*(4.4+1.05*sin(i)),0,z,.82,i)
  if not (side<0 and 3<z<7):scene+=place('PLT_%03d'%[24,34,29,44][i%4],side*2.43,0,z,.85)
 for i in range(13):
  if i!=9:scene+=place('PLT_029',(-1)**i*1.95,0,-7+i*1.42,.65,i)
 scene+=place('FUR_009',-2.58,0,5.1,1,pi*.5)
 scene+=place('FUR_015',-3.63,0,5.1,1,pi*.5)
 for k,x,z in [(33,-2.62,4.51),(2,-2.28,5.22),(10,-2.49,5.63),(24,-2.84,5.94),(18,-2.73,5.1)]:
  scene+=place('OBJ_%03d'%k,x,.76,z)
 return scene
def loadhuman(key):
 p=str(next(Path('Humans').glob('*/'+key+'.glb')));return SkinnedGLB(p),materials_from_glb(p)
def person(pair,x,z,t,angle=0,clip='Walk'):
 items=pose(*pair,clip,t);M=mat_translate(x,0,z)@mat_rot_y(angle)
 for it in items:it.matrix=M
 return items
def demo(test=True):
 w,h=(288,512) if test else (1080,1920)
 r=Renderer(w,h,1.0);r.shadow_every=2
 env=Environment();env.shadow_radius=15;env.fog_density=.009;env.exposure=.93;env.bloom_strength=.14
 env.sun_dir=np.array([.48,.78,.398]);env.sun_dir/=np.linalg.norm(env.sun_dir)
 scene=setpieces();actors=[loadhuman(i) for i in ['HUM_IND_002','HUM_IND_001','HUM_AME_002']]
 # continuous travelling camera, followed by a table detail and crane out
 T=[0,2,4,6,8,9,10,11,12.5,15]
 camera=PchipInterpolator(T,[[7,18,26],[4,8,13],[1.25,2.5,4.8],[1.41,1.36,2.2],[2.07,1.48,4.61],[1.48,1.61,5.81],[.28,1.67,6.36],[-1.41,1.31,5.86],[.15,3.12,9.34],[-3,15,23]])
 target=PchipInterpolator(T,[[0,4,-14],[0,1.6,-6],[0,1,-2.76],[.06,1,-1.14],[.08,1,.48],[-.17,1.02,1.43],[-2.38,1.12,3.99],[-2.53,.89,4.96],[-1.56,1,4.18],[0,1,-5]])
 if not test:
  pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate','60','-i','-','-c:v','libx264','-threads','3','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-movflags','faststart','../Village_Study_60fps.mp4'],stdin=subprocess.PIPE)
 start=time.time();saved=set()
 for frame in (range(0,900,60) if test else range(900)):
  t=frame/60;cam=camera(t);aim=target(t)
  items=list(scene)
  items+=person(actors[0],.07,-6+t*SPEED,t)
  items+=person(actors[1],-2.58,3.64,t,-.11,'Observe')
  items+=person(actors[2],-1.03,5.4-t*SPEED,t+.31,pi)
  # Keep GPU resources for persistent geometry only.
  img=r.render(items,[],cam,aim,51,env,t,shadow_center=[0,1,0])
  if not saved:saved={id(it.mesh) for it in scene}
  r._vao_cache={k:v for k,v in r._vao_cache.items() if k[0] in saved}
  if test:Image.fromarray(img).save('/tmp/yard%02d.jpg'%(frame//60),quality=94)
  else:pipe.stdin.write(img.tobytes())
  if frame%60==0:print(frame,time.time()-start,flush=True)
 if not test:pipe.stdin.close();assert pipe.wait()==0;print('seconds/frame',(time.time()-start)/900)
if __name__=='__main__':demo('--render' not in sys.argv)
