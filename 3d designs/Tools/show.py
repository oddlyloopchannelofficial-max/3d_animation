import sys,os
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[2]/'production_system/shared/renderer'))
import moderngl
standalone=moderngl.create_standalone_context
moderngl.create_standalone_context=lambda:standalone(backend='egl')
from hybrid_render import *
from skinning import SkinnedGLB
# Avoid undefined fractional powers from floating point overshoot on Mesa.
import engine2
engine2.FRAG=engine2.FRAG.replace("max(dot(n, v), 0.0)", "clamp(dot(n, v), 0.0, 1.0)").replace("max(dot(h, v), 0.0)", "clamp(dot(h, v), 0.0, 1.0)")
engine2.COMPOSITE_FRAG=engine2.COMPOSITE_FRAG.replace("pow(col, vec3", "pow(max(col, vec3(0.0)), vec3")
def pose(s,materials,clip,t):
 result=[]
 for p,n,u,i,m in s.pose(clip,t):
  if s.g.materials[m].name=='Fitted textile':
   u=u.copy();u[:,1]=1-u[:,1]
  result.append(Item(Mesh(p,n,u,i,'part'),materials[m],np.eye(4)))
 return result
def ground_item():
 p=np.array([[-15,0,-15],[15,0,-15],[15,0,15],[-15,0,15]])
 return Item(Mesh(p,np.tile([0,1,0],(4,1)),p[:,::2],[0,2,1,0,3,2],"floor"),Material("#939898"),np.eye(4),cast_shadow=False)
def studio(radius):
 e=Environment();e.shadow_radius=radius;e.fog_density=0;e.sky_horizon=(.31,.35,.41);e.sky_top=(.04,.07,.13);e.bloom_strength=.09
 return e
if __name__=='__main__':
 r=Renderer(420,570,1.25);r.dynamic=True
 for path in sys.argv[1:]:
  s=SkinnedGLB(path);m=materials_from_glb(path)
  items=pose(s,m,s.g.animations[0].name,0)
  for i,(cam,target) in enumerate([((.6,1.12,2.95),(0,.86,0)),((.15,1.61,.57),(0,1.52,.08))]):
   Image.fromarray(r.render(items+[ground_item()],[],cam,target,38,studio(1.6),0,shadow_center=target)).save('/tmp/'+Path(path).stem+str(i)+'.jpg',quality=94)
