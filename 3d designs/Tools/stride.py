from show import *
from gait import *
def inspect():
 r=Renderer(268,364,1.0);r.dynamic=True
 out=Image.new('RGB',(268*6,364*3))
 for k,path in enumerate(sorted(Path('Humans').glob('*/*.glb'))):
  if 'IND_001' in path.name:continue
  s=SkinnedGLB(str(path));m=materials_from_glb(str(path))
  for j in range(6):
   items=pose(s,m,'Walk',j*.1)
   cam=[[2.8,1.,.39],[.61,1.14,2.8],[-1.7,1.09,2.26]][min(k,2)]
   frame=r.render(items+[ground_item()],[],cam,[0,.88,0],41,studio(1.65),0,shadow_center=[0,1,0])
   out.paste(Image.fromarray(frame),(268*j,364*min(k,2)))
 out.save('Previews/Stride.jpg',quality=90)
if __name__=='__main__':inspect()
