from mesh import *
from numpy import sin,cos,pi
from scipy.interpolate import PchipInterpolator
# body length, height radius, width radius, eye station, dorsal and anal extensions, fork depth
species=[
 ('Anemonefish',.093,.205,.105,.19,.082,.071,.01,'ed6719','e85116'),
 ('BlueTang',.214,.256,.083,.15,.073,.082,.085,'2157c9','f9c92e'),
 ('Butterflyfish',.132,.322,.072,.21,.12,.09,.04,'f9cf39','edac19'),
 ('Tuna',.86,.137,.101,.135,.138,.071,.176,'365376','304667'),
 ('Angelfish',.162,.303,.085,.17,.24,.216,.054,'204784','eeba28'),
 ('Mackerel',.32,.114,.081,.158,.088,.057,.123,'448b86','4c6f6b')]
def build(i,spec):
 name,L,H,W,E,D,A,F,base,tip=spec
 m=Model();stations=[0,.28,.48,.67,.84,1.02]
 m.rig([('spine%02d'%j,j-1,np.array([r*L,0.,0.])) for j,r in enumerate(stations)])
 def skin(p):
  u=np.interp(p[:,0]/L,stations,np.arange(6));j=np.minimum(u.astype(int),4);f=u-j
  return np.c_[j,j+1,j,j],np.c_[1-f,f,f*0,f*0]
 knots=[0,.04,.14,.34,.54,.7,.87,.96,1]
 height=PchipInterpolator(knots,[.039,.29,.61,1,.96,.73,.29,.172,.183])
 width=PchipInterpolator(knots,[.028,.26,.6,1,.84,.61,.26,.16,.13])
 def level(x):return -.14*H*np.exp(-x*10)+.021*H*sin(x*6)
 t,u=np.meshgrid(np.linspace(0,2*pi,49),np.linspace(0,1,85),indexing='ij')
 p,f=grid(L*np.stack([u,level(u)+H*height(u)*cos(t),W*width(u)*sin(t)],2))
 # grid vertex order follows longitude, then polar angle
 y,x=np.mgrid[0:1:256j,0:1:384j];v=cos(y*2*pi)
 tex=255*rgb(base)*np.ones(x.shape+(1,))
 def paint(mask,col):tex[mask]=rgb(col)*255
 if i==0:
  for mid,w in [(.245,.045),(.545+.04*cos(6*v),.054),(.876,.032)]:
   paint(abs(x-mid)<w+.017,'241d20');paint(abs(x-mid)<w,'fff6e9')
 if i==1:
  paint((abs(v-.51+.84*x)<.19)|(v>.82)|((x-.66)**2*37+(v-.25)**2*4<1),'101c32');paint(x>.95-.16*abs(v),'efc237')
 if i==2:
  paint((abs(x-E+.12*v)<.065)|(v>.84),'30272c');paint((x-.72)**2*180+(v-.28)**2*9<1,'251f21')
 if i in [3,5]:
  paint(v<.15,'bacad0');paint(v<-.48,'ecede8')
  if i==5:paint((sin(115*x+3*sin(v*8))>.27)&(v>.32)&(x>.25),'213a4a')
  else:paint(abs(v-.05)<.04,'d8b449')
 if i==4:
  paint((cos(88*x+2.3*v)>.38)&(x>.24),'edbe42');paint((abs(x-E+.06*v)<.052),'101b2d')
 paint(abs(x-.277-.041*(1-v*v))<.005,'4f3b32')
 tex*=((.91+.085*v)+.046*sin(x*289+2*sin(150*y))*cos(y*150))[:,:,None]
 m.part(p,f,m.mat('Scale field','ffffff',.4,.09,tex),np.c_[u.ravel(),t.ravel()/(2*pi)],skin)
 fin=m.mat('Fin',tip,.5);dark=m.mat('Margin','242028',.4);gold=m.mat('Eye ring','d3a45b',.3);shine=m.mat('Reflection','f6f3eb',.18)
 def ell(c,r,mat):
  o=tm.creation.icosphere(2);m.part(L*(o.vertices*r+c),o.faces,mat,skin=skin)
 def web(root,end,mat):
  a=np.linspace(0,1,9)[:,None,None];points=root[None]*(1-a)+end[None]*a
  points[:,:,2]+=.003*sin(np.arange(len(end))*pi*.5)[None,:]*a[:,:,0]
  p,f=grid(L*points);sel=np.arange(len(f))>=(len(end)-1)*14
  for fs,material in [(f[~sel],mat),(f[sel],dark)]:
   n=len(p);back=p.copy();back[:,2]-=.001*L;m.part(np.vstack([p,back]),np.vstack([fs,fs[:,::-1]+n]),material,skin=skin)
 for side in (-1,1):
  h=H*.18;z=W*width(E)*.979*side;rad=.041 if i not in (3,5) else .026
  for scale,off,mat in [(1,0,dark),(.86,.009,gold),(.62,.016,dark)]:
   ell([E,h,z+side*off],[rad*scale,rad*scale,.013],mat)
  ell([E-.009,h+.009,z+side*.028],[.005]*3,shine)
  s=np.linspace(0,1,41);x=.32+.04*s
  web(np.c_[x,(-.02-.37*s)*H,side*W*width(x)*.87],np.c_[x+(.12+.085*sin(pi*s)),(-.23-.42*s)*H,side*(W+.058*sin(pi*s))],fin)
  x=np.linspace(.265 if side==1 else .55,.855,65);q=np.linspace(0,1,len(x))
  y=side*height(x)*H+level(x)
  web(np.c_[x,y*.7,x*0],np.c_[x+.04*sin(pi*q),y+side*(D if side==1 else A)*sin(pi*q)**(.61 if i!=3 else 2.8)*(1+.06*cos(25*pi*q)),x*0],fin)
 s=np.linspace(-1,1,81)
 web(np.c_[.957+0*s,s*H*.16,s*0],np.c_[1.17+F*abs(s)**1.5-.042*s**6,s*(.17+F*.48),s*0],fin)
 ell([.016,level(0),0],[.018,.013,.024],dark)
 t=np.linspace(0,2,65);tracks={}
 for j,amp in enumerate([1.7,3,5,8,13,17]):
  q=[1.08,.84,.68,.45,.62,.71][i]*amp*sin(2*pi*[3,2,2,1,2,3][i]*t-(.75+.06*i)*j);tracks[j]=np.c_[q*0,q,q*0]
 m.clip('Swim',t,tracks);m.save('Animals/Marine/ANM_%03d_%s.glb'%(i+1,name))
if __name__=='__main__':
 for j,s in enumerate(species):build(j,s)
