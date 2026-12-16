"""Civic street exteriors. Exterior signage uses geometry only."""
from homes import *
import sys
class Street(House):
 def __init__(self,i):
  super().__init__(i)
  rng=np.random.default_rng(i)
  y,x=np.mgrid[:128,:128]/128
  self.accent=self.m.mat('Enamel','ffffff',.31,.26,tex=255*rgb(['146563','255877','794735','304355','71564b'][i%5])*(1+.033*rng.normal(size=x.shape))[:,:,None])
  self.lamp=self.m.mat('Opal','fff0c9',.18)
  self.leaf=self.m.mat('Boxwood','ffffff',.87,tex=255*rgb('3d633b')*(1+.163*rng.normal(size=x.shape))[:,:,None])
  self.m.j['asset']['extras']={'license':'original','source':'Tools/v93_civic.py'}
 def facade(self,n,door,wall,shutters,shop=False):
  super().facade(n,door,wall,shutters,shop)
  for j in range(n):
   x=(j-(n-1)*.5)*2.6
   if j==door:
    self.box(5,[x,2.45,.18],[1.43,.06,.34]);self.box(self.lamp,[x,2.4,.215],[.93,.05,.164])
    self.box(self.accent,[x,.19,.083],[.99,.25,.039])
   else:
    w=2.15 if shop else 1.42
    self.box(self.accent,[x,2.448,.13],[w+.19,.047,.21])
    self.box(5,[x,.29 if shop else .83,.117],[w+.16,.04,.245])
 def volume(self,x,z,n,d,floors,pitch,*args):
  super().volume(x,z,n,d,floors,pitch,*args)
  W,D=n*2.6,d*2.6;h=.39+floors*3
  self.wall(x,0,z)
  for side in (-1,1):
   self.box(5,[side*(W/2-.077),h*.5,-D/2-.158],[.083,h,.103])
   if pitch:
    self.box(5,[0,h-.087,side*(D/2+.365)],[W+.88,.089,.171])
   else:
    self.box(5,[0,h+.65,side*D/2],[W+.29,.078,.236])
    self.box(5,[side*W/2,h+.65,0],[.222,.078,D])
  if not pitch:
   for xpos in (-.238,.238):
    for zpos in (-.122,.122):
     height=.28+.161*zpos*D
     self.box(5,[xpos*W,h+.082+height*.5,zpos*D],[.094,height,.101])
   for q in np.linspace(-.28,.28,n+1):self.box(2,[q*W,h+.451,0],[.035,.025,D*.43],-.16)
   for u in [-.17,0,.17]:self.box(2,[0,h+.451+.161*u*D,u*D],[.61*W,.026,.038])

from PIL import Image,ImageDraw,ImageFont
names=['Market','Clinic','Station','Academy','Workshop','Offices','Depot','Mill','Cafe','Laboratory']
def sign(s,title,w,y):
 im=Image.new('RGB',(512,96),'#18404c');dr=ImageDraw.Draw(im)
 font=ImageFont.truetype('DejaVuSans-Bold.ttf',53);dr.text((256,45),title.upper(),anchor='mm',fill='#ffe3a7',font=font)
 mat=s.m.mat('Fascia','ffffff',.53,tex=np.array(im))
 s.box(5,[0,y,.28],[w+.16,1.01,.27])
 v=np.array([[-w/2,y-.46,.425],[w/2,y-.46,.425],[w/2,y+.46,.425],[-w/2,y+.46,.425]])
 s.put(mat,v@s.rot.T+s.origin,np.array([[0,1,2],[0,2,3]]),np.array([[0,1],[1,1],[1,0],[0,0]]))
def generate(i):
 k,j=divmod(i,5);s=Street(62+i);n=[3,4,5,3,5][j];d=[2,3,2,4,3][j];W=2.6*n;D=2.6*d
 level=[1,2,1,2,1,3,1,2,1,2][k]+int(j==4 and k in [1,3,5,7,9]);h=level*3+.39
 door=(n-1)//2;x=(door-(n-1)*.5)*2.6
 s.volume(0,0,n,d,level,[0,0,.45,.36,.22,0,.35,.48,.31,0][k],door,7 if k in [2,3,7,8] else 0,False,True)
 s.wall(0,0,D/2)
 for l in range(3):s.box(6,[x,.18-.057*l,.26+.41*l],[3+.28*l,.36-.114*l,.43])
 if k in [0,8]:
  for idx in range(n*6):
   pos=(idx+.5)*2.6/6-W*.5;col=2 if idx%2==0 else (4 if k==8 else 1)
   s.box(col,[pos,2.64,.74],[2.6/6,.072,1.47],.24);s.box(col,[pos,2.365,1.45],[2.6/6,.26,.06])
  if k==8:
   for side in [-1,1]:
    pos=side*(W/2-1);s.box(1,[pos,.48,1.87],[1.4,.086,.71])
    for u in [-.5,.5]:s.box(5,[pos+u,.24,1.87],[.074,.48,.51])
    for u in [1.29,2.46]:
     s.box(1,[pos,.28,u],[1.45,.1,.31])
     for r in [-.52,.52]:s.box(5,[pos+r,.13,u],[.095,.26,.22])
 elif k in [1,5,9]:
  s.box(5,[0,2.91,1.17],[W*.84,.17,2.4])
  for side in [-1,1]:
   s.box(5,[side*W*.39,1.49,2.24],[.17,2.98,.17])
   s.box(3,[side*(W/2-.23),h*.5,.14],[.37,h,.19])
  if k==1:
   s.box(2,[0,h+.55,.15],[1.73,1.73,.22])
   s.box(4,[0,h+.55,.31],[1.25,.36,.11]);s.box(4,[0,h+.55,.31],[.36,1.25,.12])
  if k==5:
   for j2 in range(n+1):s.box(5,[-W/2+2.6*j2,h*.5+.325,.24],[.16,h+.65,.28])
  if k==9:
   for j2 in range(2+j):
    xx=(j2-(1+j)*.5)*1.05;s.box(5,[xx,h+1.02,-1.42],[.65,2.04,.68]);s.box(6,[xx,h+2.06,-1.42],[.97,.18,.96])
 elif k in [2,3]:
  for xx in np.linspace(-W/2+.27,W/2-.27,n+1):
   s.box(2,[xx,1.57,2.34],[.26,3.14,.26])
   s.box(6,[xx,.43,2.34],[.44,.86,.44])
   s.box(1,[xx,2.91,1.35],[.18,.26,2.68])
  s.box(4,[0,3.08,1.42],[W+.94,.17,3.04],.097)
  if k==2:
   s.box(6,[0,.16,2.16],[W+3,.32,4.25])
   for u in [5.2,6.55]:s.box(5,[0,.16,u],[W+3,.16,.117])
   for xx in np.arange(-W/2-1,W/2+1,.61):s.box(1,[xx,.05,5.86],[.21,.1,2.24])
  else:
   s.box(7,[0,h+.7,-1.68],[2.1,2.87,2.08]);s.box(4,[0,h+2.18,-1.68],[2.32,.21,2.36])
 else:
  for a in range(n):
   if a==door:continue
   xx=(a-(n-1)/2)*2.6
   for l in range(11):s.box(5 if l%3 else 6,[xx,.51+l*.185,.22],[2.32,.178,.11])
   s.box(6,[xx,.19,1.09],[2.52,.38,2.16])
  if k==7:
   for a in [-1,1]:
    xx=a*(W/2-.73);s.box(7,[xx,h*.79,-D+.86],[.86,1.58*h,.83]);s.box(5,[xx,h*1.58,-D+.86],[1,.38,.98])
  else:s.box(5,[0,2.87,.83],[W+.47,.11,1.74],.085)
 if k==6:
  for xx in (-W*.41,W*.41):
   s.box(5,[xx,1.4,3.1],[.17,2.8,.17]);s.box(4,[xx,1.21,3.1],[.24,.5,.24])
  s.box(5,[0,2.72,2.4],[W+.56,.16,2.03],.06)
  for q in range(j+1):
   xx=W*.39-(q%3)*.92;yy=.82+.88*(q//3)
   s.box(1,[xx,yy,1.64],[.86,.88,.87])
   for edge in [-1,1]:s.box(5,[xx+edge*.28,yy,2.09],[.052,.88,.042])
 for side in [-1,1]:s.box(5,[side*1.8,3.4,.11],[.094,.96,.25])
 sign(s,names[k],4.9,3.81 if k not in (1,5,9) else 3.64)
 for side in [-1,1]:
  s.box(s.accent,[side*2.507,3.81 if k not in (1,5,9) else 3.64,.426],[.086,1.014,.092])
  if k in [0,1,3,5,8,9]:
   pos=side*(W*.5-.79)
   y0=.43;z0=3.33 if k in [1,3,5,8,9] else 1.26
   s.box(6,[pos,.196,z0],[1.11,.392,.61])
   s.box(s.accent,[pos,.385,z0],[1.17,.094,.67])
   for q in range(5):
    s.box(s.leaf,[pos+(q-2)*.197,.505,z0],[.222,.28+.14*cos(i+q),.418])
  if k==2:
   s.box(2,[side*(W*.5+.51),.347,2.09],[.19,.059,4.08])
  if k in (4,6,7):
   for row in range(3):s.box(s.accent,[side*(W*.5-.109),1.22+row*.268,.167],[.21,.158,.089])
 if k in (0,8):
  for u in (-.47,.47):
   s.box(5,[u*W,2.35,.792],[.047,.061,1.51],-.279)
   s.box(5,[u*W,2.31,.159],[.074,.54,.115])
 if k in (1,3,5,9):
  for side in (-1,1):
   s.box(s.lamp,[side*1.31,2.79,1.18],[.658,.077,.239])
 if k in (4,6,7):
  for side in (-1,1):
   s.box(5,[side*1.47,1.092,1.58],[.145,2.18,.143])
   for q in range(4):s.box(s.accent,[side*1.47,.38+.38*q,1.58],[.155,.167,.155])
 if k==2:s.box(s.accent,[0,.337,4.059],[W+2.91,.038,.167])
 s.finish('out%s/BLD_%03d_%s.glb'%(sys.argv[1],i+1,names[k]))
if __name__=='__main__':
 for num in map(int,sys.argv[2:]):generate(num-1)
