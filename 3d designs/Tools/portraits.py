from show import *
from cast import details
from PIL import ImageDraw
def page(low,high,title):
 r=Renderer(214,312,1.0);r.dynamic=True
 out=Image.new('RGB',(214*8,344*((high-low+4)//4)),'#172230');draw=ImageDraw.Draw(out)
 for num in range(low,high+1):
  for j,region in enumerate(('Indian','American')):
   path=next(Path('Humans',region).glob('*_%03d.glb'%num))
   s=SkinnedGLB(str(path));m=materials_from_glb(str(path));items=pose(s,m,'Walk',.23)
   cam=[1.21,1.35,3.07] if num%2 else [-.94,1.25,3.14];aim=[0,.91,0]
   img=r.render(items+[ground_item()],[],cam,aim,36,studio(1.8),0,shadow_center=aim)
   x=((num-low)%4*2+j)*214;y=(num-low)//4*344
   out.paste(Image.fromarray(img),(x,y));draw.text((x+4,y+319),path.stem+'  '+details(region,num)[-1][0],fill='white')
 out.save('Previews/'+title+'.jpg',quality=94)
if __name__=='__main__':page(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
