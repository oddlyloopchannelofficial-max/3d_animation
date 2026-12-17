"""From 3d designs run python Tools/v10_furniture.py. Writes staging only."""
from v93_furniture import *
import v93_furniture as old
from materials import tile as bake
def weave(i,label,color,rough,style,N):
 if label=='Wool':color=['366065','874434','49546e','2d6563','93653f','5e525e','456076'][i%7]
 if label=='Linen':color=['d1bd9c','d6c7ae','c9b6a2'][i%3]
 return bake(i,label,color,rough,style,192)
old.tile=weave
class Studio(Shop):
 def finish(self,path):
  self.m.j['asset']['extras']['source']='Tools/v10_furniture.py'
  super().finish(path)
 def pad(self,m,c,size,tilt=0):
  # Domed upholstery with a continuous perimeter welt and arc-length UVs
  a,b,d=np.array(size)*.5
  t=np.linspace(0,2*pi,97);x,z=cos(t),sin(t)
  fac=(x**6+z**6)**(-1/6);x*=a*fac;z*=d*fac
  u=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(z)))]
  rot=Rotation.from_euler('x',tilt).as_matrix()
  for mat,y,r in [(m,b*np.sign(sin(q:=np.linspace(-1.566,1.566,25)))*np.abs(sin(q))**.62,cos(q)**.62),(self.edge,.003*sin(q:=np.linspace(0,2*pi,9)),1+.003*cos(q)/max(a,d))]:
   pts=np.stack([np.outer(r,x),np.outer(y,np.ones_like(x)),np.outer(r,z)],2)
   v,f=grid(pts);uv=np.stack(np.meshgrid(u,np.r_[0,np.cumsum(np.hypot(np.diff(y),a*np.diff(r)))]),2)
   if mat==m:
    # close both poles, using planar top mapping to avoid radial texture pinching
    uv=v[:,::2].copy()
    for start,sign in [(0,1),(len(v)-len(x),-1)]:
     ring=start+np.arange(len(x)-1)
     cap=np.stack([ring,ring+1,np.full_like(ring,len(v))],1)
     f=np.vstack([f,cap[:,::sign]])
     v=np.vstack([v,[0,v[start,1],0]])
     uv=np.vstack([uv,[0,0]])
   self.put(mat,v@rot.T+c,f,uv.reshape(-1,2)*2)
 def box(self,m,c,size,b=.004,tilt=0):
  if 38<=self.i<=47 and m in (2,3) and b>=.03:
   self.pad(m,c,size,tilt);return
  super().box(m,c,size,b,tilt)
def couch(s,n,w,d,arms,chaise):
 for x in [-w*.41,w*.41]:
  for z in [-d*.36,d*.36]:
   s.round(1,[x,.075,z],.045,.15,'taper');s.round(4,[x,.012,z],.031,.024)
 s.box(1,[0,.136,0],[w-.09,.054,d-.08],.012)
 s.box(3,[0,.225,0],[w,.174,d],.026)
 s.box(3,[0,.531,-d/2+.08],[w,.635,.163],.027,-.06)
 width=(w-.32*arms)/n
 for j in range(n):
  x=(j-(n-1)*.5)*width;extra=.62 if j==0 and chaise else 0
  if extra:
   s.box(3,[x,.225,d/2+.299],[width,.174,.63],.026)
   for side in [-1,1]:s.round(1,[x+side*.2,.078,d/2+.5],.046,.156)
  s.pad(2,[x,.397,.09+extra/2],[width-.006,.185,d-.13+extra])
  s.pad(3,[x,.681,-d/2+.235],[width-.006,.477,.208],-.16)
 if arms:
  for side in [-1,1]:s.pad(3,[side*(w/2-.081),.459,.016],[.17,.388,d])
if __name__=='__main__':
 sys.argv=['build','10']
 i=0
 for fn,rows in sets:
  for name,*args in rows:
   i+=1
   if i<36:continue
   s=Studio(i)
   (couch if fn==sofa else fn)(s,*args)
   if i in [36,37]:
    w,d,h,n,k,_=args
    for x in np.linspace(-w/2+.075,w/2-.075,round(w*18)):
     s.box(0,[x,h-.063,d/2+.011],[.017,.037,.012],.003)
    if i==37:
     for j in range(3):
      s.box(4,[0,.093+(.39*(j+2))+.052,.215],[.64,.011,.012])
      for x in [-.31,.31]:s.box(4,[x,.093+.39*(j+2)+.025,.215],[.012,.058,.012])
   if i>=45:
    w,d=args[:2]
    for x in np.linspace(-w/2+.155,w/2-.155,int(w*7)):
     s.box(1,[x,.793,-d/2+.04],[.083,.353,.024],.01)
   s.finish('FUR_%03d_%s.glb'%(i,name))
 s=Studio(48);table(s,1.45,.72,.755,'steel')
 for j in range(2):
  y=.445+j*.153
  s.box(0,[-.391,y,0],[.443,.15,.572]);s.box(1,[-.391,y,.288],[.413,.119,.018])
  for x in [-.44,-.342]:s.box(4,[x,y,.312],[.013,.017,.035])
  s.box(4,[-.391,y,.33],[.13,.019,.016])
 s.box(1,[-.391,.65,0],[.443,.114,.572]);s.finish('FUR_048_Drawer_desk.glb')
 s=Studio(49);cabinet(s,1.47,.71,.89,2,3,'closed')
 stone=s.m.mat('Honed stone','ffffff',.34,tex=bake(49,'Stone','d9d6cc',34,'fleck',256)['BaseColor'])
 s.box(stone,[0,.923,-.116],[1.71,.066,1.07],.012)
 for x in [-.65,0,.65]:s.box(1,[x,.8,-.46],[.077,.18,.26],.01)
 s.finish('FUR_049_Kitchen_island.glb')
 s=Studio(50);table(s,1.23,.57,.784,'turned')
 for x in [-.56,.56]:s.box(1,[x,.993,-.236],[.04,.42,.085])
 s.box(0,[0,1.21,-.178],[1.22,.04,.215]);s.box(1,[0,.941,-.256],[1.1,.288,.025])
 for x in [-.29,0,.29]:s.box(0,[x,.992,-.171],[.022,.42,.19])
 s.box(4,[0,1.196,-.068],[1.16,.009,.009]);s.finish('FUR_050_Shelf_desk.glb')
