from show import *
from PIL import ImageDraw
def sheet(folder,name,columns=5):
 files=sorted(Path(folder).glob('*.glb'));w,h=300,210
 out=Image.new('RGB',(w*columns,(h+25)*((len(files)+columns-1)//columns)),'#14222a');draw=ImageDraw.Draw(out)
 r=Renderer(w,h,1.2);r.dynamic=True
 for i,path in enumerate(files):
  items=build_items(str(path));target=np.array([0,items[0].mesh.pos[:,1].max()*.42,0])
  for it in items:it.mesh.uv[:,1]=1-it.mesh.uv[:,1]
  img=r.render(items,[],target+[18,101,59],target,102,studio(125),0,shadow_center=target)
  x=i%columns*w;y=i//columns*(h+25)
  out.paste(Image.fromarray(img),(x,y));draw.text((x+8,y+h+4),path.stem.replace('_',' '),fill='white')
 out.save('Previews/'+name+'.jpg',quality=91)
if __name__=='__main__':sheet('Mountains and Terrain','Relief')
