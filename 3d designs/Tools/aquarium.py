from show import *
from reef import species
from PIL import ImageDraw
from geometry import mat_scale,mat_translate,mat_rot_y
def fish():
 for spec,path in zip(species,sorted(Path('Animals/Marine').glob('*.glb'))):
  yield spec,SkinnedGLB(str(path)),materials_from_glb(str(path))
def swimmer(row,t):
 spec,s,m=row;items=pose(s,m,'Swim',t%2)
 for it in items:
  it.mesh.uv[:,1]=1-it.mesh.uv[:,1]
  it.matrix=mat_translate(-.61,0,0)@mat_scale(1/spec[1])
 return items
if __name__=='__main__':
 r=Renderer(450,270,1.2);r.dynamic=True
 out=Image.new('RGB',(900,810))
 for j,row in enumerate(fish()):
  e=studio(1.3);e.sky_horizon=(.021,.085,.13)
  img=Image.fromarray(r.render(swimmer(row,.23),[],[-.38,.13,1.83],[0,0,0],36,e,0,shadow_center=[0,0,0]))
  ImageDraw.Draw(img).text((10,10),row[0][0],fill='white')
  out.paste(img,(j%2*450,j//2*270))
 out.save('Previews/Reef.jpg',quality=94)
