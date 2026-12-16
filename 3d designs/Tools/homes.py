"""Exterior street kit. Bay modules support actual window and door openings."""
from joinery import *
from math import atan2,hypot
class House(Shop):
 def __init__(self,i):
  self.m=Model();self.parts=defaultdict(list)
  paint=['e5c49a','eae1ca','c5d7d6','b9c2aa','e6d7c5'][i%5]
  roof=['8e4132','504f51','3c5960','a54e32','584941'][i%5]
  for j,(style,name,color,r) in enumerate([('pores','Plaster',paint,.81),('grain','Cedar','8b5737',.56),('pores','Trim','f6f0db',.73),('pores','Glass','3c6775',.18),('roof','Roof',roof,.6),('pores','Metal','34424a',.39),('fleck','Base','817c74',.87),('masonry','Brick','aa6247',.8)]):
   tex=tile(i,'Brick' if j==7 else name,color,round(r*100),style,96)['BaseColor']
   self.m.mat(name,'ffffff',r,.48 if j==5 else 0,tex)
  self.origin=np.zeros(3);self.rot=np.eye(3)
 def wall(self,x,y,z,angle=0):
  self.origin=np.array([x,y,z]);self.rot=Rotation.from_euler('y',angle).as_matrix()
 def box(self,m,c,size,angle=0):
  half=np.array(size)*.5;assert min(half)>0,(m,c,size)
  v=[];f=[];uv=[]
  for j in range(3):
   for side in [-1,1]:
    a=np.roll(np.array([[-1,-1,side],[1,-1,side],[1,1,side],[-1,1,side]]),j+1,axis=1)*half
    b=np.array([[0,1,2],[0,2,3]])+len(v);f.extend(b if side>0 else b[:,::-1])
    v.extend(a);uv.extend(a[:,[(j+1)%3,(j+2)%3]]/[2,2])
  pts=np.array(v)@Rotation.from_euler('x',angle).as_matrix().T+c
  self.put(m,pts@self.rot.T+self.origin,np.array(f),np.array(uv)+[c[0],c[1]])
 def facade(self,n,door,wall,shutters,shop=False):
  for i in range(n):
   x=(i-(n-1)*.5)*2.6;entry=i==door;bottom=0 if entry else .34 if shop else .89
   w=1.12 if entry else 2.15 if shop else 1.42
   for side in [-1,1]:
    self.box(wall,[x+side*(w+2.6)/4,1.5,0],[(2.6-w)/2,3,.19])
    self.box(2,[x+side*w/2,(2.35+bottom)/2,.06],[.095,2.35-bottom,.2])
    if shutters and not entry:
     self.box(1,[x+side*(w/2+.24),1.62,.15],[.35,1.49,.09])
     for y in [1.05,2.18]:self.box(5,[x+side*(w/2+.24),y,.202],[.33,.062,.034])
   self.box(wall,[x,2.675,0],[w,.65,.19])
   self.box(2,[x,2.35,.068],[w+.18,.118,.21])
   if entry:
    self.box(1,[x,1.16,0],[w,2.32,.125])
    for y in [.52,1.65]:self.box(3 if y>1 else 1,[x,y,.086],[.84,.77,.078])
    self.box(5,[x+.4,1.06,.149],[.05,.235,.062])
   else:
    self.box(wall,[x,bottom*.5,0],[w,bottom,.19])
    self.box(3,[x,(2.35+bottom)/2,0],[w,2.35-bottom,.04])
    self.box(2,[x,bottom,.104],[w+.22,.106,.33])
    self.box(2,[x,1.94,.058],[w,.053,.082])
    self.box(2,[x,(2.35+bottom)/2,.06],[.057,2.35-bottom,.082])
 def volume(self,x,z,n,d,floors,pitch,entry,wall=0,shutters=False,shop=False):
  W=n*2.6;D=d*2.6;top=.39+floors*3
  self.wall(x,0,z);self.box(6,[0,.195,0],[W+.31,.39,D+.3])
  for floor in range(floors):
   y=.39+floor*3
   self.wall(x,0,z);self.box(2,[0,y,0],[W+.29,.14,D+.29])
   for a in range(4):
    self.wall(x+[0,W/2,0,-W/2][a],y,z+[D/2,0,-D/2,0][a],a*pi/2)
    self.facade(n if a%2==0 else d,entry if a==0 and (floor==0 or (floor==1 and getattr(self,"balcony",False))) else -1,wall,shutters,shop and floor==0)
  self.wall(x,top,z);self.box(2,[0,0,0],[W+.55,.19,D+.53])
  if pitch:
   h=D*.5*pitch;angle=atan2(h,D*.5)
   for side in [-1,1]:
    self.box(4,[0,h*.5+.16,D*.25*side],[W+.82,.178,hypot(h,D*.5)+.84],side*angle)
    self.box(2,[0,.02,(D*.5+.34)*side],[W+.86,.243,.13])
    tri=np.array([[side*W/2,0,-D/2],[side*W/2,0,D/2],[side*W/2,h+.17,0]])
    self.put(wall,tri,np.array([[0,2,1]] if side>0 else [[0,1,2]]),tri[:,1:]/2)
    for g in [-1,1]:self.box(2,[g*(W*.5+.41),h*.5+.14,D*.25*side],[.11,.239,hypot(h,D*.5)+.87],side*angle)
   self.box(4,[0,h+.27,0],[W+.87,.146,.212])
  else:
   for side in [-1,1]:
    self.box(0,[side*W/2,.31,0],[.16,.62,D])
    self.box(0,[0,.31,side*D/2],[W,.62,.16])
   self.box(5,[0,.38,0],[W*.61,.11,D*.43],-.16)
 def porch(self,x,z,w,kind):
  self.wall(x,0,z)
  self.box(6,[0,.224,.81],[w,.448,1.72])
  for i in range(3):self.box(6,[0,.168-.054*i,1.83+.305*i],[2.15,.336-.108*i,.315])
  for xx in np.linspace(.21-w/2,w/2-.21,max(2,round(w/2.6)+1)):
   self.box(1,[xx,1.81,1.43],[.158,2.79,.158])
   self.box(2,[xx,.669,1.43],[.26,.46,.26])
  if kind=='balcony':
   self.box(2,[0,3.35,.92],[w+.21,.21,1.95])
   for xx in np.linspace(-w/2,w/2,int(w*4)):self.box(5,[xx,3.9,1.81],[.042,.94,.042])
   self.box(1,[0,4.38,1.81],[w+.16,.082,.084])
   for side in [-1,1]:self.box(5,[side*w/2,4.38,.92],[.068,.07,1.82])
  else:self.box(4,[0,3.16,1.03],[w+.3,.19,2.16],.136)
def generate(i):
 k,j=divmod(i,5);s=House(i)
 # Vary the floor plan, volumes, access bay and roof, not just finishes.
 n=[2,3,4,3,4][j];d=[3,2,3,4,2][j];level=[1,1,2,2,1,2,1,3,2,2][k]
 pitch=[.41,0,.56,0,.26,.38,.64,0,.32,.51][k]
 door=[0,1,2,0,3][j];x=(door-(n-1)*.5)*2.6
 s.balcony=level>1 and k!=9
 s.volume(0,0,n,d,level,pitch,door,7 if k in [2,6,9] else 0,k in [0,2,6])
 s.porch(x,d*1.3,2.53 if j!=1 else 6.9,'balcony' if level>1 and k!=9 else 'cover')
 if k>=4:
  bays=[1,2,2,3,1,2][k-4];depth=[2,2,3,2,1,3][k-4]
  side=1 if door<n/2 else -1
  s.balcony=False
  s.volume(side*((n+bays)*1.3+1.52),(d-depth)*1.3-(k%3)*1.32,bays,depth,1+(k==7),0 if k in [5,7,8] else .45,0,7 if k in [4,8] else 0)
  s.wall(side*((n+bays)*1.3+1.52),0,(d-depth)*1.3-(k%3)*1.32+depth*1.3)
  for ii in range(3):s.box(6,[(1-bays)*1.3,.18-.06*ii,.25+.38*ii],[1.71,.36-.12*ii,.4])
 if k in [0,2,6,9]:
  s.wall(0,0,0);s.box(7,[-n*.73,.39+3*level+.52,0],[.71,2.6+d*pitch,.69])
 s.finish('Modern Houses/HSE_MOD_%03d_%s.glb'%(i+1,['Veranda','Terrace','Gabled','Townhouse','Ranch','Split','Cottage','Apartment','Courtyard','Homestead'][k]))
if __name__=='__main__':
 for i in range(50):generate(i)
