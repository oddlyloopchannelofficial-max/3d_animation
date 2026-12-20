from pathlib import Path
import numpy as np,subprocess as sp,json
from PIL import Image
def analyze(path,w,h,n):
 meta=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,nb_frames,duration','-of','json',path]))['streams'][0]
 assert (meta['width'],meta['height'],meta['r_frame_rate'],int(meta['nb_frames']))==(w,h,'60/1',n)
 pipe=sp.Popen(['ffmpeg','-loglevel','error','-i',path,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE)
 rows=[];prev=None;sheet=Image.new('RGB',(90*15,160*((n+14)//15)))
 for k in range(n):
  im=Image.frombytes('RGB',(w,h),pipe.stdout.read(w*h*3))
  sheet.paste(im.resize((90,160)),((k%15)*90,(k//15)*160))
  if k in [0,n//2,n-1]:compare.paste(im.resize((270,480)),([0,n//2,n-1].index(k)*270,480*(n==300)))
  a=np.asarray(im.convert('L'),dtype=np.float32)
  hp=abs(a[:-1,:-1]+a[1:,1:]-a[:-1,1:]-a[1:,:-1])
  rows.append([k+1,round(float(a.mean()),3),round(float(hp.mean()),3),None if prev is None else round(float(abs(a-prev).mean()),3)])
  prev=a
 assert pipe.wait()==0
 sheet.save(str(n)+'.jpg',quality=92)
 return dict(video=meta,mean_high_frequency_response=np.mean([x[2] for x in rows]),exact_repeats=sum(x[3]==0 for x in rows),rows=rows)
compare=Image.new('RGB',(810,960))
r={'columns':['frame','mean luma','mean absolute mixed spatial difference','mean absolute frame delta'],'baseline':analyze('walk167.mp4',270,480,144),'trial':analyze('StageA172.mp4',540,960,300)}
compare.save('compare172.jpg',quality=94)
Path('compare172.json').write_text(json.dumps(r))
for n in ['baseline','trial']:print(n,r[n]['video'],r[n]['mean_high_frequency_response'],r[n]['exact_repeats'])
