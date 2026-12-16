"""Small craft and railway stock. +Z bow. Render craft with the lower chine submerged."""
from v93_road import *
class Vessel(Vehicle):
 def hull(self,L,x,H,stern,bow):
  t=np.linspace(-1,1,81)
  shape=PchipInterpolator([-1,-.7,0,.53,1],[stern,.89,1,.814,bow])(t)
  chine=H*(1+.27*t**4+.13*t)
  path=np.array([[-1,1],[-.86,.42],[-.51,.106],[-.19,0],[.19,0],[.51,.106],[.86,.42],[1,1],[.93,.98],[.76,.55],[.45,.27],[-.45,.27],[-.76,.55],[-.93,.98],[-1,1]])
  points=np.array([np.c_[path[:,0]*x*r,path[:,1]*y,np.full(len(path),z*L*.5)] for z,r,y in zip(t,shape,chine)])
  v,f=grid(points);self.put(0,v,f,v[:,1:])
  for side in [-1,1]:
   r=shape*x*side
   v,f=grid(np.stack([np.c_[r*1.005,chine*.83,t*L*.5],np.c_[r*1.005,chine,t*L*.5]]))
   self.put(7,v,f if side==1 else f[:,::-1],v[:,1:])
   for k,y0 in enumerate((.67,1.007)):
    p=np.stack([np.c_[r*(1.015 if k else .954),chine*(y0+a),t*L*.5] for a in (-.023,.021)])
    v,f=grid(p);self.put(6 if k else 9,v,f if side==1 else f[:,::-1],v[:,1:])
   for u in (-.44,.38):
    X=np.interp(u,t,r);Y=np.interp(u,t,chine)
    self.box(2,[X*.955,Y+.022,u*L*.5],[.056,.058,L*.033],.012)
  for row in [points[0],points[-1]]:
   self.put(0,row[:8],np.array([[0,k,k+1] for k in range(1,7)]),row[:8,:2])
 def static(self,i,name):
  for (_,mat),parts in self.parts.items():
   v,f,u=zip(*parts);offset=np.cumsum([0]+list(map(len,v)))
   self.m.part(np.vstack(v),np.vstack([a+b for a,b in zip(f,offset)]),mat,np.vstack(u))
  self.m.j['asset']['extras']={'source':'Tools/v93_harbour.py','license':'original'}; self.m.save('out%s/VEH_%03d_%s.glb'%(sys.argv[1],i+1,name))
boats=[('Dugout',4.8,.78,.37,.06,2),('Dinghy',3.3,1.49,.51,.69,2),('Skiff',5.8,1.96,.72,.84,3),('Longboat',8.7,1.57,.76,.16,6),('Fishing_launch',8.45,2.82,1.18,.76,1),('Pilot_boat',11.4,3.53,1.7,.83,0),('Tug',15.1,5.74,2.21,.77,0),('Day_sailer',6.47,2.09,.9,.46,1),('Cutter',11.5,3.71,1.51,.68,0),('Schooner',17.8,4.98,1.98,.58,0)]
def boat(i,args):
 name,L,W,H,stern,count=args;s=Vessel(i);s.hull(L,W/2,H,stern,.04)
 for z in np.linspace(-L*.26,L*.26,count):
  for offset in (-.0156,.0156):s.box(6,[0,H*.73,z+L*offset],[W*.699,.068,L*.029],.012)
  for side in (-1,1):s.box(2,[side*.246*W,H*.766,z],[.029,.011,.044],.004)
 if i>=4:
  s.box(7,[0,H*.76,0],[W*.77,H*.16,L*.68])
  if i<7 or i>=8:
   w=W*.59;d=L*.32;y=H*.8;ht=min(2.41,1.48*H)
   s.box(7,[0,y+ht*.285,0],[w,ht*.57,d],.081)
   s.box(3,[0,y+ht*.765,0],[w*.96,ht*.44,d*.98],.045)
   s.box(0,[0,y+ht,0],[w+.27,.139,d+.22])
   for side in [-1,1]:
    for z in [-d*.49,0,d*.49]:s.box(2,[w*.49*side,y+ht*.78,z],[.083,ht*.51,.083])
   for side in (-1,1):
    s.box(5 if side<0 else 9,[side*w*.47,y+ht+.139,0],[.127,.16,.18],.038)
    for row in (-.23,.23):
     s.box(6,[0,y+ht*.792,row*2.15*d],[.06,.43*ht,.06])
   if i==6:
    s.round(6,[0,2.96,-3.67],.59,2.59);s.round(5,[0,4.16,-3.67],.62,.34)
    for side in [-1,1]:
     for z in [-3,0,3]:
      a,b=np.meshgrid(np.linspace(0,2*pi,33),np.linspace(0,2*pi,13))
      q=.53+.144*cos(b);v,f=grid(np.stack([.144*sin(b),q*cos(a),q*sin(a)],2))
      v=v+[side*W*.49,1.71,z];s.put(1,v,f,v[:,1:])
   elif i<=5:
    s.round(6,[0,y+ht+.72,0],.041,1.5);s.box(4,[0,y+ht+1.5,0],[1.2,.16,.19])
  if i>=7:
   for ratio in ([.214,-.238] if i==9 else [.196]):
    z=ratio*L;s.round(6,[0,H+L*.302,z],.009*L,L*.72)
    a,b=np.meshgrid(np.linspace(0,1,15),np.linspace(0,1,21));q=(1-.994*b)
    v,f=grid(np.stack([.09*L*sin(a*pi)*q,H+L*(.191+.45*b),z-L*(.02+.354*a*q)],2))
    s.round(5,[0,H+L*.66,z],.012*L,L*.041)
    s.box(6,[0,H+L*.188,z-L*.19],[L*.012,L*.014,L*.399])
    s.put(7,v,f,v[:,1:]);s.put(7,v+[.003,0,0],f[:,::-1],v[:,1:])
 s.static(i+30,name)
def train(i):
 name=['Tram','Coach','Sleeper','Parcel_van','Gondola','Hopper','Flat_wagon','Refrigerated','Commuter','Observation'][i]
 L=[10,19,22,13,12,15,14,16,21,18][i];W=2.84;s=Vehicle(i);r=.433
 s.box(6,[0,.946,0],[W,.33,L]);s.box(1,[0,.639,0],[1.7,.41,L*.51])
 for side in [-1,1]:
  for sign in [-1,1]:
   for off in [-1,1]:s.roller(side,.877,sign*(L*.5-2.12)+off*.96,r)
  s.box(6,[0,.74,side*(L*.5+.31)],[.31,.22,.69])
 if i in [0,1,2,8,9]:
  s.box(0,[0,1.717,0],[W,1.27,L],.131);s.box(3,[0,2.86,0],[W-.084,1.06,L-.14],.105)
  s.box(7,[0,3.55,0],[W,.47,L],.189)
  for side in [-1,1]:
   for z in np.linspace(-L*.5+.11,L*.5-.11,[8,14,10,0,0,0,0,0,17,9][i]):
    s.box(0,[side*1.37,2.87,z],[.11,1.17,.183])
   for z in [-L*.36,L*.36]:
    s.box(2,[side*1.414,2.248,z],[.104,2.28,1.08]);s.box(3,[side*1.478,2.78,z],[.04,.88,.75])
   s.box(4,[.83*side,1.92,L*.5],[.48,.25,.114])
  if i in [0,8]:s.box(6,[0,3.936,0],[1.85,.35,L*.35])
  if i==9:s.box(3,[0,3.84,0],[2.38,.89,6.82],.35)
 elif i in [3,7]:
  s.box(7,[0,2.45,0],[W,2.74,L],.132)
  for side in [-1,1]:
   for z in np.arange(-L*.47,L*.49,.63):s.box(2,[side*1.42,2.45,z],[.09,2.56,.1])
   s.box(0,[side*1.49,2.39,0],[.12,2.49,2.83])
 elif i in [4,5]:
  for side in [-1,1]:
   s.box(0,[side*1.331,2.1,0],[.16,2,L]);s.box(0,[0,2.1,side*(L/2-.09)],[W,2,.18])
   for z in np.linspace(-L*.48,L*.48,12):s.box(6,[side*1.437,2.1,z],[.113,2,.143])
  if i==5:
   for z in [-3.6,0,3.6]:s.box(7,[0,2.97,z],[2.65,.34,.15])
 else:
  for z in [-4.27,0,4.27]:s.box(0,[0,1.97,z],[2.44,1.74,3.85])
 for sign in (-1,1):
  for side in (-1,1):
   s.box(6,[side*.872,1.06,sign*(L*.5+.095)],[.342,.26,.212],.042)
   s.box(5 if sign<0 else 4,[side*.872,1.09,sign*(L*.5+.211)],[.158,.112,.037],.017)
   s.box(2,[side*1.431,1.064,sign*L*.31],[.057,.059,.96])
   for u in (-.96,.96):s.box(6,[side*1.154,.73,sign*(L*.5-2.12)+u],[.134,.236,.384],.05)
 s.finish(name,i+40,r)
if __name__=='__main__':
 for num in map(int,sys.argv[2:]):
  if num<41:boat(num-31,boats[num-31])
  else:train(num-41)
