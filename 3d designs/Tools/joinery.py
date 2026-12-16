"""Furniture workshop. Metre dimensions. Each part has face-aligned wood UVs."""
from mesh import *
from materials import tile
from numpy import pi,cos,sin
from collections import defaultdict
class Shop:
 def __init__(self,i):
  self.m=Model();self.parts=defaultdict(list)
  for label,color,style,rough in [('Teak','98603a','grain',.55),('Walnut','523229','grain',.48),('Linen','d5bc94','plain',.8),('Wool','427071','twill',.87),('Brass','c49a52','brushed',.3),('Iron','333b40','hammered',.52)]:
   self.m.mat(label,'ffffff',rough,int(label in ['Brass','Iron']),tile(i,label,color,round(rough*100),style,96)['BaseColor'])
 def put(self,m,v,f,uv):
  self.parts[m].append((v,f,uv))
 def finish(self,path):
  for material,parts in self.parts.items():
   v,f,uv=zip(*parts);shift=np.cumsum([0]+list(map(len,v)))
   self.m.part(np.vstack(v),np.vstack([a+b for a,b in zip(f,shift)]),material,np.vstack(uv))
  self.m.save(path)
 def box(self,m,c,size,b=.004,tilt=0):
  half=np.array(size)/2;b=min(b,min(half)*.86);inner=half-b
  ring=[np.r_[-h,-h+b*.5,h-b*.5,h] for h in half]
  for j in range(3):
   a,d=(j+1)%3,(j+2)%3
   for side in (-1,1):
    x,y=np.meshgrid(ring[a],ring[d]);p=np.zeros(x.shape+(3,));p[:,:,a]=x;p[:,:,d]=y;p[:,:,j]=side*half[j]
    q=np.clip(p,-inner,inner);v,f=grid(q+b*unit(p-q))
    uv=v[:,[a,d]] if half[a]<half[d] else v[:,[d,a]]
    self.put(m,v@Rotation.from_euler('x',tilt).as_matrix().T+c,f if side<0 else f[:,::-1],uv+[c[1],c[0]])
 def round(self,m,c,r,h,kind='plain'):
  t=np.linspace(0,2*pi,41)[None,:]
  if kind=='turned':width=[.73,1,1,.62,.48,.86,.67,.55,.84,1,.95];y=[0,.035,.08,.12,.25,.32,.38,.7,.82,.9,1]
  elif kind=='taper':width=[.58,.64,.97,1];y=[0,.035,.96,1]
  else:width=[.955,1,1,.955];y=[0,.08,.92,1]
  R=np.r_[r*.0005,r*np.array(width),r*.0005][:,None];Y=h*(np.r_[0,y,1][:,None]-.5)
  v,f=grid(np.stack([R*sin(t),Y+0*t,R*cos(t)],2))
  self.put(m,v+c,f[:,::-1],np.c_[v[:,0]+v[:,2],v[:,1]])
def table(s,w,d,h,style,top=0):
 if style in ('pedestal','tripod','cafe'):
  s.round(top,[0,h-.021,0],w/2,.042)
  s.round(1,[0,h-.049,0],w*.43,.025)
  s.round(5 if style=='cafe' else 1,[0,h/2-.013,0],w*.083,h-.075,'turned' if style=='pedestal' else 'plain')
  if style=='tripod':
   for a in np.arange(3)*2*pi/3:
    s.round(1,[.24*w*cos(a),.028,.24*w*sin(a)],w*.128,.056)
   s.round(1,[0,.054,0],w*.30,.042)
  else:s.round(5 if style=='cafe' else 1,[0,.025,0],w*.31,.05)
  return
 s.box(top,[0,h-.022,0],[w,.044,d],.012)
 for side in [-1,1]:
  X=side*(w/2-.083);Z=side*(d/2-.074)
  s.box(1,[0,h-.082,Z],[w-.16,.082,.031])
  s.box(1,[X,h-.082,0],[.031,.082,d-.15])
  for z in [-abs(Z),abs(Z)]:
   if style in ('turned','taper'):s.round(1,[X,(h-.044)/2,z],.043,h-.044,style)
   else:s.box(5 if style=='steel' else 1,[X,(h-.044)/2,z],[.054,h-.044,.054])
  if style in ['steel','trestle']:s.box(5 if style=='steel' else 1,[X,.042,0],[.058,.084,d-.10])
 if style=='trestle':s.box(0,[0,.19,0],[w-.12,.082,.048])
 if style=='shelf':s.box(0,[0,h*.36,0],[w-.11,.028,d-.10])
def seat(s,w,d,h,style):
 table(s,w,d,.45,'turned' if style in ['spindle','arm'] else 'taper')
 for x in [w/2-.06,.06-w/2]:
  s.box(1,[x,(h+.4)/2,-d/2+.052],[.048,h-.4,.052])
  if style in ('arm','lounge'):
   s.box(1,[x,.575,d*.31],[.042,.25,.042]);s.box(0,[x,.702,0],[.075,.041,d],.013)
 if style=='panel':s.box(0,[0,h-.15,-d/2+.048],[w-.11,.29,.036],.012)
 elif style in ['lounge','padded']:s.box(3,[0,h-.18,-d/2+.081],[w-.082,.38,.117],.046,-.11)
 elif style=='ladder':
  for y in np.linspace(.6,h-.04,3):s.box(0,[0,y,-d/2+.05],[w-.105,.075,.03])
 else:
  for x in np.linspace(-w/2+.124,w/2-.124,int(w*10)+1):s.round(0,[x,(h+.43)/2,-d/2+.053],.013,h-.43)
  s.box(0,[0,h-.04,-d/2+.05],[w,.082,.064],.016)
 if style in ['lounge','arm','padded']:s.box(2,[0,.482,.035],[w-.142,.082,d-.056],.036)
def cabinet(s,w,d,h,n,k,style):
 for side in [-1,1]:
  x=side*(w/2-.023)
  s.box(1,[x,h/2,0],[.046,h,d])
  for z in [-d*.38,d*.38]:s.round(4,[x,.048,z],.025,.096)
 s.box(0,[0,h-.02,0],[w+.04,.04,d+.042],.009)
 s.box(1,[0,h/2,-d/2+.008],[w-.08,h-.04,.016])
 dy=(h-.14)/n;dx=(w-.09)/k
 for j in range(k):
  x=(j-(k-1)/2)*dx
  if j:s.box(1,[x-dx/2,h/2,0],[.025,h-.08,d-.02])
  for l in range(n):
   y=.093+dy*l;s.box(0,[x,y,0],[dx,.026,d-.01])
   if style=='open' or (style=='hutch' and l>=n//2):continue
   s.box(0,[x,y+dy/2,d/2+.01],[dx-.025,dy-.016,.033])
   s.box(1,[x,y+dy/2,d/2+.03],[dx-.069,dy-.061,.016])
   s.box(4,[x,y+dy/2,d/2+.064],[min(.134,.45*dx),.024,.054])
def sofa(s,n,w,d,arms,chaise):
 for x in [-w*.42,w*.42]:
  for z in [-d*.38,d*.38]:s.round(1,[x,.083,z],.052,.166,'taper')
 s.box(3,[0,.231,0],[w,.226,d],.079)
 s.box(3,[0,.54,-d/2+.092],[w,.638,.205],.083,-.07)
 width=(w-.32*arms)/n
 for j in range(n):
  x=(j-(n-1)*.5)*width;extra=.62 if j==0 and chaise else 0
  if extra:
   s.box(3,[x,.23,d/2+.3],[width,.23,.63],.052)
   for side in [-1,1]:s.round(1,[x+side*.2,.08,d/2+.5],.046,.16)
  s.box(2,[x,.407,.095+extra/2],[width-.008,.172,d-.13+extra],.076)
  s.box(3,[x,.688,-d/2+.24],[width-.008,.47,.2],.082,-.14)
 if arms:
  for side in [-1,1]:s.box(3,[side*(w/2-.081),.473,.03],[.166,.382,d],.069)
def bed(s,w,d,tall,posts):
 table(s,w,d,.332,'turned');s.box(2,[0,.424,0],[w-.046,.223,d-.054],.092)
 s.box(0,[0,.63,-d/2],[w,.73,.072],.016)
 s.box(3,[0,.523,.279],[w+.02,.076,d-.55],.032)
 for x in ([-w*.23,w*.23] if w>1.25 else [0]):s.box(2,[x,.612,-d*.345],[.63,.165,.411],.078)
 for side in [-1,1]:
  for z in [-d/2,d/2]:
   h=tall if z<0 or posts else .59
   s.round(1,[side*(w/2-.041),h/2,z],.053,h,'turned')
  if posts:s.box(0,[side*(w/2-.041),tall-.052,0],[.05,.085,d])
 if posts:
  for z in [-d/2,d/2]:s.box(0,[0,tall-.052,z],[w,.085,.05])
sets=[
 (table,[('Bistro',.71,.71,.74,'cafe'),('Tea_table',.66,.66,.46,'pedestal'),('Banquet',2.7,1.05,.77,'turned'),('Hall_console',1.39,.38,.81,'shelf'),('Worktable',1.8,.81,.86,'steel'),('Coffee_table',1.14,.62,.39,'shelf'),('Lamp_stand',.47,.47,.63,'tripod'),('Writers_desk',1.23,.62,.75,'taper'),('Farm_table',2.18,.94,.76,'trestle'),('Dining_round',1.23,1.23,.75,'pedestal'),('Piano_bench',.86,.36,.49,'turned'),('Low_stool',.32,.32,.32,'taper'),('Bar_stool',.42,.42,.78,'cafe'),('Long_bench',1.89,.43,.47,'trestle')]),
 (seat,[('Spindle_chair',.51,.51,.98,'spindle'),('Reading_chair',.69,.68,1.04,'lounge'),('Dining_chair',.49,.52,.95,'ladder'),('Side_chair',.44,.49,.85,'panel'),('Carver',.62,.57,.94,'arm'),('Desk_chair',.55,.54,.88,'padded'),('Settee',1.46,.61,.97,'arm'),('Hall_bench',1.76,.54,.94,'ladder'),('Choir_bench',2.24,.49,.91,'panel')]),
 (cabinet,[('Bookcase',.91,.32,1.91,5,1,'open'),('Display_cubes',1.33,.36,1.38,4,4,'open'),('Library_wall',2.41,.34,2.15,6,3,'open'),('Shoe_rack',.84,.39,.59,3,1,'open'),('Vinyl_shelf',1.43,.39,.83,2,4,'open'),('Wardrobe',1.22,.59,2.01,1,2,'closed'),('Linen_press',.78,.48,1.71,3,1,'closed'),('Bedside',.52,.43,.56,2,1,'closed'),('Dresser',1.42,.51,.92,3,2,'closed'),('Sideboard',1.79,.48,.84,1,4,'closed'),('Apothecary_chest',1.33,.39,1.12,5,5,'closed'),('Kitchen_hutch',1.45,.48,2.14,6,2,'hutch'),('Media_console',1.68,.46,.53,1,3,'closed'),('Pantry',.73,.48,2.09,5,1,'hutch')]),
 (sofa,[('Club_chair',1,.92,1,True,False),('Loveseat',2,1.65,.88,True,False),('Three_seater',3,2.23,.93,True,False),('Sectional',3,2.54,.96,True,True),('Armless_sofa',2,1.41,.79,False,False),('Daybed',1,1.91,.97,False,False),('Corner_chaise',2,1.64,.95,False,True)]),
 (bed,[('Single',.94,1.98,1.05,False),('Double',1.42,1.97,1.14,False),('Canopy',1.85,2.14,2.17,True)])]
if __name__=='__main__':
 i=0
 for fn,rows in sets:
  for name,*args in rows:
   i+=1;s=Shop(i);fn(s,*args);s.finish('Furniture/FUR_%03d_%s.glb'%(i,name))
 s=Shop(48);table(s,1.45,.72,.755,'steel')
 for j in range(2):
  s.box(0,[-.391,.445+j*.153,0],[.443,.15,.572]);s.box(4,[-.391,.445+j*.153,.31],[.13,.022,.052])
 s.box(1,[-.391,.65,0],[.443,.114,.572]);s.finish('Furniture/FUR_048_Drawer_desk.glb')
 s=Shop(49);cabinet(s,1.47,.71,.89,2,3,'closed');s.box(2,[0,.923,-.116],[1.71,.066,1.07]);s.finish('Furniture/FUR_049_Kitchen_island.glb')
 s=Shop(50);table(s,1.23,.57,.784,'turned')
 for x in [-.56,.56]:s.box(1,[x,.993,-.236],[.04,.42,.085])
 s.box(0,[0,1.21,-.178],[1.22,.04,.215]);s.box(1,[0,.941,-.256],[1.1,.288,.025]);s.finish('Furniture/FUR_050_Shelf_desk.glb')
