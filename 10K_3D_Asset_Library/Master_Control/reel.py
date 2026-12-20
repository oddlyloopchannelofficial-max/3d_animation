"""V24 vertical review reel. Uses Studio V12 loader with an independent EGL shader."""
import numpy as np,moderngl as gl,json,sys,math,subprocess,time
from glb_loader_v3 import load_glb_v3
from renderer_v3 import mat_look_at,mat_perspective
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
D=Path(__file__).resolve().parent
W=Path(sys.argv[1]);preview='--test' in sys.argv
index={a['id']:a for a in json.loads((D/'MASTER_ASSET_INDEX.json').read_text())}
scenes=[
 ('V20-MINT-INDIAN-VILLAGE-HOUSE','Village house','ARCHITECTURE'),
 ('V20-MINT-INDIAN-FARMER-CHARACTER','In the fields','PORTRAIT   /   MOTION STUDY'),
 ('V24-MINT-RICE-PLANT','Rice plant','CULTIVATION'),
 ('V24-MINT-ASIATIC-LION','Asiatic lion','LAND'),
 ('V24-MINT-GREAT-HORNBILL','Great hornbill','CANOPY'),
 ('V24-MINT-SPINNER-DOLPHIN','Spinner dolphin','OCEAN'),
 ('V20-MINT-AC-GENERATOR-MODEL','AC generator','MECHANICS'),
 ('V20-MINT-RED-SILK-SAREE','Silk sari','TEXTILES'),
 ('V21-MINT-INDIAN-MAHARAJA-KING','Maharaja','PORTRAIT   /   ARTISTIC STUDY'),
 ('V21-MINT-INDIAN-MAHARANI-QUEEN','Maharani','PORTRAIT   /   ARTISTIC STUDY')]
width,height=1080,1920
ctx=gl.create_standalone_context(backend='egl')
fb=ctx.simple_framebuffer((width,height),components=4);fb.use()
prog=ctx.program(vertex_shader="""#version 330
in vec3 p,n;in vec2 uv;uniform mat4 mvp;out vec2 st;out vec3 N;
void main(){gl_Position=mvp*vec4(p,1);N=n;st=uv;}""",fragment_shader="""#version 330
in vec2 st;in vec3 N;uniform sampler2D tex;out vec4 C;
void main(){vec4 t=texture(tex,st);if(t.a<0.4)discard;vec3 n=normalize(N);
float key=max(dot(n,vec3(-.56,.57,.60)),0.);
float edge=pow(max(dot(n,vec3(.79,.42,-.44)),0.),3.);
vec3 base=t.rgb*(vec3(.64,.69,.75)+vec3(.60,.53,.43)*key)+edge*vec3(.34,.29,.18);
C=vec4(base,1);}""")
bg=ctx.framebuffer(ctx.texture((width,height),4),ctx.depth_renderbuffer((width,height)));bg.clear()
def background(j,title,topic):
 y,x=np.ogrid[-1:1:1920j,-1:1:1080j]
 halo=np.exp(-1.6*(x*x*.46+(y+.07)**2*2.8))
 shadow=np.exp(-x*x*9-((y-.59)*33)**2)
 c=np.array([12,22,31])+halo[:,:,None]*[54,68,69]-shadow[:,:,None]*[10,14,16]
 im=Image.fromarray(c.astype('uint8'));d=ImageDraw.Draw(im)
 def font(n,b='Sans'):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVu'+b+'.ttf',n)
 d.text((74,105),'M U S E     /     3 D     S T U D I E S',font=font(28,'Sans-Bold'),fill='#f1d295')
 d.text((1006,105),f'{j+1:02d}   /   10',font=font(28),fill='#d5e2e3',anchor='ra')
 d.line((74,177,1006,177),fill='#739092',width=2)
 d.text((76,1605),topic,font=font(27,'Sans-Bold'),fill='#f1d295')
 d.text((70,1658),title,font=font(77,'Serif'),fill='#fcf5e9')
 d.text((76,1790),'V24    /    MODEL REVIEW                                      MINT   •   CC0',font=font(24),fill='#b5cdd0')
 bg.color_attachments[0].write(im.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())
if not preview:
 proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s','1080x1920','-r','60','-i','-','-vf','vflip,format=yuv420p','-c:v','libx264','-threads','2','-preset','ultrafast','-crf','17','-movflags','+faststart',str(W/'V24-Review.mp4')],stdin=subprocess.PIPE)
ctx.enable(gl.DEPTH_TEST)
for j,(key,title,topic) in enumerate(scenes):
 a=index[key];items=load_glb_v3(str(W/'categories'/a['repo']/a['path'])).static_items()
 assert len(items)==1
 item=items[0];mesh=item.mesh;arr=item.material.texture.array
 tex=ctx.texture((arr.shape[1],arr.shape[0]),4,arr.tobytes());tex.build_mipmaps();tex.use()
 path=W/'scratch/bake'/(key+'.npy')
 if path.exists():
  poses=np.load(path,mmap_mode='r');data=np.load(path.with_suffix('.npz'));uv=data['uv'];uv[:,1]=1-uv[:,1];idx=data['indices'];first=poses[0]
 else:
  poses=None;first=np.column_stack([mesh.pos,mesh.norm]);uv=mesh.uv;idx=mesh.idx
 pts=first[:,:3];ctr=(pts.min(0)+pts.max(0))*.5;size=np.ptp(pts,axis=0)
 span=max(size[1]*1.72,size[0]*2.60,size[2]*1.65)
 if j in (3,4,5):span=max(size[1]*1.83,size[2]*2.46,size[0]*2.6)
 ctr[1]+=.012*span
 v=ctx.buffer(first.astype('f').tobytes());u=ctx.buffer(uv.astype('f').tobytes());e=ctx.buffer(idx.astype('u4').tobytes())
 vao=ctx.vertex_array(prog,[(v,'3f 3f','p','n'),(u,'2f','uv')],e)
 background(j,title,topic)
 for f in ([135] if preview else range(270)):
  t=f/269;theta=(-1)**j*(.48*math.cos(math.pi*t)+.08)
  if j in (3,4,5):theta=1.10+.31*math.cos(math.pi*t)
  if poses is not None:v.write(poses[f%240].tobytes())
  eye=ctr+span*(1.76-.17*t)*np.array([math.sin(theta),.10 if poses is not None else .19,math.cos(theta)])
  proj=mat_perspective(36,width/height,.01*span,6*span)
  prog['mvp'].write((proj@mat_look_at(eye,ctr)).T.astype('f').tobytes())
  fb.clear();ctx.copy_framebuffer(fb,bg);fb.use();vao.render()
  raw=fb.read(components=4)
  if preview:Image.frombytes('RGBA',(width,height),raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM).convert('RGB').resize((270,480)).save(W/'scratch'/f'reel{j}.jpg')
  else:proc.stdin.write(raw)
 for obj in [vao,e,u,v,tex]:obj.release()
 print(j,title,time.time(),flush=True)
if not preview:proc.stdin.close();assert proc.wait()==0
