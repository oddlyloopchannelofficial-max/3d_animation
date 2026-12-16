"""Vernacular silhouette studies. Interpretive exteriors, not surveyed buildings."""
from homes import *
from copy import deepcopy
names=['Windcatcher','Cabin','Terrace','Timber','Thinnai']
class Heritage(House):
 def __init__(self,i,k):
  super().__init__(i);self.k=k
  for j,(color,name,style) in enumerate([(['c2956a','785036','aa6146','edddbd','e3cc99'][k],'Wall','pores'),('503322','Timber','grain'),(['d1a781','ab8154','dbc8a4','533223','ad663a'][k],'Frame','grain'),('31312b','Recess','pores'),(['a67b55','675243','4e5056','654638','a3472e'][k],'Cover','roof'),('49392b','Hardware','pores'),('776d59','Plinth','fleck'),('9e5538','Brick','masonry')]):
   idx=self.m.mat(name,'ffffff',.82,tex=tile(i,'Brick',color,'82',style,96)['BaseColor'])
   self.m.j['materials'][j]=self.m.j['materials'].pop()
 def facade(self,n,door,wall,shutters,shop=False):
  k=self.k
  for i in range(n):
   x=(i-(n-1)*.5)*2.6;entry=i==door or (k==2 and door>=0 and i%2==0)
   if k==1:
    for j in range(13):self.box(0,[x,(j+.5)*3/13,0],[2.6,.215,.26+.045*(j%2)])
    self.box(1,[x,1.5,-.056],[2.6,3,.2])
   else:self.box(wall,[x,1.5,0],[2.6,3,.204])
   if entry:
    self.box(1,[x,1.108,.16],[1.19,2.22,.108])
    for t in range(6):self.box(0 if k==1 else 1,[x-.45+.18*t,1.06,.23],[.168,2.08,.065])
    self.box(5,[x+.35,1,.31],[.1,.1,.1])
    for a in [0.29,1.82]:self.box(5,[x,a,.28],[1.07,.082,.04])
    self.box(2,[x,2.24,.19],[1.48,.19,.32])
   else:
    w=[.54,.86,1.15,.98,.78][k];h=[.77,.88,1.51,1.09,1.24][k]
    self.box(3,[x,1.62,.19],[w,h,.11])
    for side in [-1,1]:
     self.box(2,[x+side*w/2,1.62,.26],[.079,h+.08,.09])
     self.box(2,[x,1.62+side*h/2,.26],[w+.22,.097,.17])
    if k!=0:
     for j in [-1,0,1]:self.box(2,[x+w*.247*j,1.62,.261],[.032,h,.04])
     self.box(2,[x,1.62,.264],[w,.051,.04])
   if k in (1,3):self.box(1,[x-1.25,1.5,.162],[.15,3,.18])
   if k==3:
    for dx in [-.75,.75]:self.box(1,[x+dx,1.5,.15],[.112,3,.15])
    for y in [.77,2.48]:self.box(1,[x,y,.144],[2.6,.126,.13])
def generate(i):
 k,j=divmod(i,10);s=Heritage(i+100,k);n=[2,3,4,3,2,4,3,5,4,5][j];d=[2,2,2,3,3,3,4,2,4,3][j]
 if k==2:n*=2
 W,D=n*2.6,d*2.6;floors=[1+(j in [4,6,8]),1,2,1+(j%3!=0),1][k];h=.39+floors*3
 pitch=[0,.54,.42,.81,.39][k]
 door=0 if k==2 else n//2
 s.volume(0,0,n,d,floors,pitch,door,7 if k==2 else 0)
 s.wall(0,0,D/2)
 if k==0:
  # Remove the modern roof insert. Add an earthen parapet and vented towers.
  for m in [5]:
   s.parts[m]=[part for part in s.parts[m] if part[0][:,1].mean()<h]
  for sign in [-1,1]:
   s.box(0,[sign*(W/2-.11),1.38,2.52],[.23,2.76,5.04])
   s.box(0,[sign*(W/4+.43),1.38,4.98],[W/2-.86,2.76,.23])
  s.box(1,[0,1.21,4.98],[1.74,2.42,.12]);s.box(0,[0,2.61,4.98],[1.82,.48,.46])
  for sign in ([-1,1] if j in [2,7,8,9] else [-1]):
   x=sign*(W/2-1.36);z=-D*.67;t=2.6+.41*(j%4)
   s.box(0,[x,h+t*.5,z],[1.48,t,1.45])
   for a in range(4):
    s.wall(x,h+t,z+D/2,a*pi/2)
    for g in range(4):s.box(3,[(g-1.5)*.331,-.81,.752],[.214,1.36,.08])
   s.wall(0,0,D/2);s.box(0,[x,h+t,z],[1.69,.23,1.67])
 elif k==2:
  for a in range(n//2):
   x=(a*2-(n-1)*.5)*2.6
   s.box(7,[x,h+D*.21,-D/2],[.91,1.75,.88])
   for side in [-1,1]:s.box(4,[x+.234*side,h+D*.21+1,-D/2],[.28,.32,.27])
   for l in range(3):s.box(6,[x,.18-l*.054,.42+l*.27],[1.53,.36-l*.108,.32])
 else:
  if k==1:
   s.box(6,[-W/2-.27,(h+D*.27+.61)/2,-D/2],[.92,h+D*.27+.61,1.04])
   for side in [-1,1]:
    for t in range(13):s.box(0,[side*W/2,(t+.5)*3/13+.39,.18],[.235,.212,.36+.18*(t%2)])
  if k in [1,4] or j%2==0:
   s.box(6,[0,.198,.91],[W+.36,.396,1.88])
   s.box(4,[0,3.07,1.12],[W+.73,.157,2.52],.26)
   for x in np.linspace(-W/2+.16,W/2-.16,n+1):
    s.box(1,[x,1.61,1.83],[.154,2.47,.165]);s.box(2,[x,2.72,1.83],[.27,.19,.27])
   if k==4:
    for side in [-1,1]:
     offset=(door-(n-1)/2)*2.6;length=W/2-side*offset-.88
     if length>.2:s.box(0,[side*(W/2-length/2),.57,.88],[length,.38,1.53])
  for l in range(3):s.box(6,[(door-(n-1)/2)*2.6,.18-l*.054,(2 if k in [1,4] or j%2==0 else .32)+l*.29],[1.52,.36-l*.108,.32])
 s.finish('Historical Houses/HSE_HIST_%03d_%s.glb'%(i+1,names[k]))
if __name__=='__main__':
 for i in range(50):generate(i)
