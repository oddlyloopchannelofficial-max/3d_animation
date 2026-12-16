from show import *
from garments import inventory
from PIL import ImageDraw
def sheet():
 out=Image.new('RGB',(4*236,4*326),'#182633');r=Renderer(236,295,1.2);r.dynamic=True
 draw=ImageDraw.Draw(out)
 for j,path in enumerate(sorted(Path('Clothing').rglob('*.glb'))):
  s=SkinnedGLB(str(path));items=pose(s,materials_from_glb(str(path)),None,0)
  v=np.vstack([it.mesh.pos for it in items]);d=np.ptp(v,axis=0).max();aim=(v.max(0)+v.min(0))*.5
  cam=aim+np.array([1.06,.62,2.12])*d
  img=r.render(items,[],cam,aim,35,studio(2),0,shadow_center=aim)
  x=j%4*236;y=j//4*326;out.paste(Image.fromarray(img),(x,y))
  draw.text((x+5,y+302),path.stem.replace('_',' '),fill='white')
 out.save('Previews/Clothing.jpg',quality=92)
if __name__=='__main__':sheet()
