from show import *
from flight import birds
out=Image.new('RGB',(1200,6*184));r=Renderer(300,184,1.12);r.dynamic=True
for i,path in enumerate(sorted(Path('Birds').glob('*.glb'))):
 s=SkinnedGLB(str(path));m=materials_from_glb(str(path));w=birds[i][1]
 for j in range(4):
  it=pose(s,m,'Flight',j*.25/birds[i][9])
  frame=r.render(it,[],np.array([.46,.93 if j!=2 else -.52,1.05])*w,[0,0,0],32,studio(w),0,shadow_center=[0,0,0])
  out.paste(Image.fromarray(frame),(300*j,184*i))
out.save('Previews/Flight.jpg',quality=94)
