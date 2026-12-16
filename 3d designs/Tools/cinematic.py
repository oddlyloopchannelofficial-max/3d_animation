"""Cedar Lane. Run from 3d designs. Default checks scene dependencies without rendering."""
from pathlib import Path
import json,hashlib,math,struct,sys,subprocess,ast,os
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
from functools import lru_cache
from math import pi,sin,cos
INDEX=json.loads(Path('asset_index.json').read_text())
def find(key):
 r=[r for r in INDEX if r['id']==key or r['id'].startswith(key+'_')]
 assert len(r)==1,key
 return Path(r[0]['path'])
@lru_cache(None)
def glb(key):
 b=find(key).read_bytes()
 return json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
keys=ast.literal_eval(next(n.value for n in ast.parse(Path('Tools/tour.py').read_text()).body if isinstance(n,ast.Assign) and n.targets[0].id=='keys'))
# Lower the boom to dog level, then follow the small flock toward the road.
keys=[(t,c,a) for t,c,a in keys if t not in (12,14,16)]+[(11.8,[2.15,1.05,1.83],[.44,.74,1.01]),(13.5,[2.39,.72,3.66],[.88,.39,1.94]),(15,[2.5,1.16,3.61],[.46,1.23,3.68]),(16.8,[.65,2.65,4.04],[.21,3.52,8.65])]
keys.sort()
for t,c,a in keys:
 if t==22:c[:]=[3.65,1.64,8.35];a[:]=[.19,.84,15.3]
 if t==24:c[:]=[-.51,2.14,10.4];a[:]=[-6.5,1,15.24]
 if t==25:a[:]=[-8.1,2.21,14.5]
 if t==26:a[:]=[-3.77,1.74,5.15]
 if t==34:a[:]=[-2.62,1.21,3.91]
 if t==38:c[:]=[-1.816,1.21,6.04];a[:]=[-2.42,.789,5.60]

spline=CubicSpline([t for t,c,a in keys],np.array([[c,a] for t,c,a in keys]),bc_type='clamped')
from scipy.ndimage import gaussian_filter1d
_times=np.arange(2701)/60
_raw=spline(_times)
_ray=_raw[:,1]-_raw[:,0]
_range=np.linalg.norm(_ray,axis=1)[:,None]
_look=gaussian_filter1d(_ray/_range,36,axis=0,mode='nearest')
_raw[:,1]=_raw[:,0]+_look/np.linalg.norm(_look,axis=1)[:,None]*_range
camera=CubicSpline(_times,_raw)
def actors(t):
 # (asset ID, clip, local seconds, position, yaw)
 yield 'HUM_IND_002','Walk' if t<27 else 'Observe',t,(.07,0,-8.5+min(t,27)*.81),0
 yield 'HUM_IND_001','Observe',t,(-2.58,0,3.64),-.11
 yield 'HUM_AME_002','Walk',t+.32,(-1.02,0,10.8-t*.81),pi
 for key,x,at,rate in [('ANM_007',.85,1.82,1.68),('ANM_008',-1.31,2.43,1.17)]:
  speed=glb(key)['asset']['extras']['speed_m_s']
  yield key,'Walk',t*rate,(x,0,at+speed*rate*(t-13.5)),0
 for j in range(3):
  x=-.18+j*.79+sin(t*1.12+j)*.41;z=7.2+1.96*(t-16)-j*1.34
  yield 'BRD_001','Flight',t+.1*j,(x,3.37+.21*j+.18*sin(t+j),z),.13*cos(t+j)
 for key,dt,vel,lane in [('VEH_001',22,3.66,15.23),('VEH_002',26,-3.26,17.77)]:
  d=vel*(t-dt)
  yield key,'Roll',abs(vel)*t/(2*pi*.34),(-d,0,lane),-np.sign(vel)*pi*.5
 yield 'MEC_003','Spin',t,(-2.41,.76,5.61),0
def check():
 frames=np.arange(2700)/60;path=camera(frames)
 assert np.isfinite(path).all() and path[:,0,1].min()>.35
 dist=np.linalg.norm(path[:,0]-path[:,1],axis=1)
 assert min(dist)>.3
 dirs=(path[:,1]-path[:,0])/dist[:,None]
 assert np.max(np.abs(dirs[:,1]))<.999
 for t in frames:
  for key,clip,clock,xyz,yaw in actors(t):
   assert clip in [a['name'] for a in glb(key)['animations']],(key,clip)
   assert np.isfinite([clock,*xyz,yaw]).all()
 for row in INDEX:
  assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
 print('Asset hashes',len(INDEX),'frames',len(frames),'near focus',min(dist),'minimum camera Y',path[:,0,1].min(),'peak degrees/frame',np.degrees(np.arccos(np.clip((dirs[1:]*dirs[:-1]).sum(1),-1,1))).max())
def verify(path,count):
 v=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(path)]))['streams'][0]
 assert (int(v['nb_read_frames']),v['width'],v['height'],v['avg_frame_rate'])==(count,1080,1920,'60/1')
def run(proof):
 import tour as scene
 from geometry import mat_translate,mat_rot_y
 from engine2 import Renderer,Environment
 from skinning import SkinnedGLB
 from hybrid_render import materials_from_glb
 out=Path('../Cedar_Lane');out.mkdir(exist_ok=True)
 w,h=(360,640) if proof else (1080,1920)
 r=Renderer(w,h,1.0);r.shadow_every=1
 e=Environment();e.shadow_radius=19;e.fog_density=.0064;e.exposure=1.04;e.bloom_strength=.115
 e.sun_dir=np.array([.63,.68,.28]);e.sun_dir/=np.linalg.norm(e.sun_dir)
 e.sun_color=(3.26,2.64,2.1);e.fill_color=(.29,.359,.48);e.sky_top=(.075,.245,.55);e.sky_horizon=(.91,.87,.795)
 from stage import layout
 static=[scene.pavement(115,115,0,-.032,'7d884b','fleck'),scene.pavement(1.59,60,0,-.003,'bc9163','pores')]
 road=scene.pavement(3.41,85,0,0,'505660','fleck');road.matrix=mat_translate(0,0,16.5)@mat_rot_y(pi/2)
 static.append(road)
 for fields in layout():static+=scene.place(*fields)
 keep={id(o.mesh) for o in static}
 @lru_cache(None)
 def load(key):
  p=str(find(key));return SkinnedGLB(p),materials_from_glb(p)
 def frame(f):
  t=f/60;cam,aim=camera(t);items=list(static)
  for key,clip,clock,xyz,yaw in actors(t):
   pair=load(key)
   if key=='HUM_IND_001':
    # Add a greeting over the existing eye-line and shoulder motion. Fixed planted root.
    s=pair[0];u=np.clip((t-29.1)/1.3,0,1)*np.clip((34.1-t)/1.3,0,1)
    u=u*u*(3-2*u)
    for node,angles in [(8,[-65*u,2*u,52*u]),(9,[0,13*u*sin(9*t),14*u*sin(9*t)])]:
     tr,_,sc=s.base_trs[node];s.base_trs[node]=(tr,Rotation.from_euler('xyz',angles,degrees=True).as_quat(),sc)
   if key.startswith('HUM'):items+=scene.person(pair,xyz[0],xyz[2],clock,yaw,clip)
   else:
    moving=scene.animate(pair,clip,clock,mat_translate(*xyz)@mat_rot_y(yaw))
    if key=='MEC_003':
     for it in moving:it.highlight=.58*max(0,1-abs(t-38.3)/1.12)
    items+=moving
  img=r.render(items,[],cam,aim,51,e,t,shadow_center=[aim[0],1,aim[2]])
  r._vao_cache={k:v for k,v in r._vao_cache.items() if k[0] in keep}
  return np.ascontiguousarray(img,dtype=np.uint8)
 if proof:
  from PIL import Image
  for f in [0,360,510,810,1010,1320,1560,1850,2150,2298,2470,2699]:
   Image.fromarray(frame(f)).save(out/f'proof{f:04}.jpg',quality=94)
  return
 segments=[]
 for start in range(0,2700,300):
  dest=out/f'take_{start:04}.mp4';segments.append(dest)
  if dest.exists():verify(dest,300);continue
  tmp=dest.with_suffix('.partial.mp4')
  pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1080x1920','-framerate','60','-i','-','-c:v','libx264','-threads','4','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-video_track_timescale','60000',str(tmp)],stdin=subprocess.PIPE)
  try:
   for f in range(start,start+300):pipe.stdin.write(frame(f).tobytes())
  finally:pipe.stdin.close();rc=pipe.wait()
  assert rc==0;verify(tmp,300);tmp.replace(dest)
 (out/'takes.txt').write_text(''.join("file '"+p.name+"'\n" for p in segments))
 dest=out/'Cedar_Lane_45s.mp4'
 if not dest.exists():
  tmp=out/'joined.partial.mp4'
  subprocess.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','1','-i',str(out/'takes.txt'),'-c','copy','-movflags','+faststart',str(tmp)],check=True)
  verify(tmp,2700);tmp.replace(dest)
 verify(dest,2700)
if __name__=='__main__':
 check()
 if '--proof' in sys.argv or '--render' in sys.argv:run('--proof' in sys.argv)
