from show import *
from PIL import ImageDraw
def catalog(folder,label,cols=5):
 files=sorted(Path(folder).glob('*.glb'));w,h=250,215
 out=Image.new('RGB',(w*cols,(h+23)*((len(files)+cols-1)//cols)),'#192734');draw=ImageDraw.Draw(out)
 r=Renderer(w,h,1.25);r.dynamic=True
 for i,path in enumerate(files):
  items=build_items(str(path));v=np.vstack([it.mesh.pos for it in items]);extent=np.ptp(v,axis=0);s=1/extent.max()
  target=(v.min(0)+v.max(0))*s*.5
  for it in items:it.matrix=mat_scale(s)@it.matrix;it.mesh.uv[:,1]=1-it.mesh.uv[:,1]
  img=r.render(items+[ground_item()],[],target+[.81,.95,1.85],target,36,studio(1.3),0,shadow_center=target)
  x=i%cols*w;y=i//cols*(h+23)
  out.paste(Image.fromarray(img),(x,y));draw.text((x+8,y+h+4),path.stem.replace('_',' '),fill='white')
 out.save('Previews/'+label+'.jpg',quality=92)
if __name__=='__main__':catalog('Everyday Objects','Ceramics')
