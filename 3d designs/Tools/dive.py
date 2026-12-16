"""Six-second native 60 Hz underwater camera and skinning benchmark."""
from aquarium import *
from math import sin,cos,pi
import subprocess,time
from PIL import ImageFont
def dive(W=1080,H=1920,frames=360):
 r=Renderer(W,H,1);r.dynamic=True;r.shadow_every=2
 rows=list(fish());e=studio(5)
 e.sky_top=(.04,.35,.49);e.sky_horizon=(.017,.135,.19);e.fog_color=(.022,.18,.24);e.fog_density=.13
 e.sky_ambient=(.29,.41,.48);e.ground_ambient=(.12,.26,.27);e.sun_color=(2.3,2.7,2.85)
 floor=build_items(str(next(Path('Mountains and Terrain').glob('TER_048*'))))
 for it in floor:
  it.mesh.uv[:,1]=1-it.mesh.uv[:,1];it.matrix=mat_translate(0,-2.65,0)@mat_scale(.15)
 start=time.time()
 if frames==360:
  pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','60','-i','-','-c:v','libx264','-threads','3','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-movflags','faststart','../Reef_Study_60fps.mp4'],stdin=subprocess.PIPE)
 for f in (range(frames) if frames==360 else [0,90,180,270,359]):
  t=f/60;x=2.1-.7*t;blink=sin(pi*t/6)**2
  items=list(floor)
  for j,(index,dx,y,z,scale) in enumerate([(1,0,0,0,1),(0,-.9,.87,-.64,.54),(2,.74,-1.06,-.82,.72),(4,-1.23,-.72,-1.46,.81),(1,.63,.65,-1.94,.91)]):
   batch=swimmer(rows[index],t+.21*j)
   for it in batch:
    it.matrix=mat_translate(x+dx+.31*sin(t*1.17+j)*min(j,1),y+.085*sin(t*1.5+j),z+.15*cos(t+j))@mat_rot_y(.18*sin(t+j))@mat_scale(scale)@it.matrix
   items.extend(batch)
  target=[x,.07*sin(t*1.5),0];cam=[x-1.5*cos(pi*t/6),1.3-.77*blink,3.52-.91*blink]
  img=Image.fromarray(r.render(items,[],cam,target,52,e,t,shadow_center=target))
  if frames==360:pipe.stdin.write(img.tobytes())
  else:img.save('/tmp/dive%d.jpg'%f)
  if f%60==0:print(f,time.time()-start,flush=True)
 if frames==360:pipe.stdin.close();assert pipe.wait()==0;print('seconds/frame',(time.time()-start)/frames)
if __name__=='__main__':dive()
