"""Flight silhouettes, front +Z. Three linked bones drive each wing."""
from mesh import *
from numpy import sin,cos,pi
from scipy.interpolate import PchipInterpolator
birds=[
# species span body length girth brow beak tail chord sweep beat colour palette
 ('Gull',1.21,.364,.088,.063,.084,.154,.211,.16,2.8,'e6e6e2 a5afb9 323540 edab31'),
 ('Swift',.436,.125,.023,.021,.012,.062,.048,.071,6,'413931 463c3b 231f21 221c18'),
 ('Raven',1.23,.432,.104,.081,.115,.195,.298,.094,3.4,'242631 292b33 15161c 151922'),
 ('Tern',.764,.215,.044,.041,.086,.185,.104,.121,4.5,'f4f4ed b2c0cb 404656 d95b2b'),
 ('Mallard',.913,.373,.091,.061,.115,.089,.173,.115,5.7,'98745a 746e65 234e47 dda733'),
 ('Pigeon',.662,.231,.063,.044,.037,.104,.136,.074,5,'888496 9096a3 353444 584644')]
def bird(i,spec):
 name,span,L,r,H,B,T,C,S,rate,palette=spec
 m=Model();colors=palette.split()
 rng=np.random.default_rng(405+i)
 for j,c in enumerate(colors+['151315','ecc568','fefdf7']):
  y,x=np.mgrid[0:64,0:64];noise=1+.032*sin(x*.68+abs(y-32)*1.2)+rng.normal(0,.024,x.shape)
  m.mat(['Breast','Covert','Primary','Bill','Eye','Orbital','Glint'][j],'ffffff',.76 if j!=4 else .24,tex=noise[:,:,None]*rgb(c)*255)
 bones=[('Thorax',-1,np.zeros(3))]
 for side in [1,-1]:
  for k,ratio in enumerate([.09,.42,.69]):
   bones.append((('L' if side==1 else 'R')+str(k),0 if k==0 else len(bones)-1,np.array([side*span*.5*ratio,0.,0.])))
 m.rig(bones)
 def weights(v):
  x=abs(v[:,0])*2/span;t=np.interp(x,[0,.055,.17,.33,.51,.62,.77,1],[0,0,1,1,2,2,3,3]);a=np.floor(t).astype(int);b=np.minimum(a+1,3);d=t-a
  return np.c_[a+3*((a>0)&(v[:,0]<0)),b+3*((b>0)&(v[:,0]<0)),a,a],np.c_[1-d,d,d*0,d*0]
 def rigid(v):return np.zeros((len(v),4)),np.tile([1.,0,0,0],(len(v),1))
 def oval(loc,scale,mat):
  o=tm.creation.icosphere(2);v=o.vertices*scale+loc;m.part(v,o.faces,mat,v[:,:2]/L,rigid)
 t,u=np.meshgrid(np.linspace(0,2*pi,33),np.linspace(0,1,44))
 width=PchipInterpolator([0,.24,.53,.74,.96,1],[.07,.63,1,.88,.44,.12])(u)
 v,f=grid(np.stack([r*width*cos(t),r*width*sin(t)+r*.37*u**4,L*(u-.5)],2))
 m.part(v,f[:,::-1],0,v[:,[0,2]]/L,rigid)
 z=L*.452;h=r*.44
 oval([0,h,z],[H,H*1.04,H*1.2],2 if i in [4,5] else 0)
 for side in [-1,1]:
  for mat,radius,dx in [(5,.192,.935),(4,.145,1),(6,.042,1.13)]:
   oval([side*H*dx,h+H*(.19 if mat==6 else .14),z+H*.265],[H*radius]*3,mat)
 u,t=np.meshgrid(np.linspace(0,1,13),np.linspace(0,2*pi,17))
 v,f=grid(np.stack([H*(.68 if i==4 else .39)*(.99-u*.9)*cos(t),h-H*(.078+.28*u**4)+H*.26*(1-.93*u)*sin(t),z+H*.78+B*u],2))
 m.part(v,f,3,skin=rigid)
 def plume(start,tip,width,mat,moving):
  p=np.array(start);d=np.array(tip)-p;perp=unit(np.cross(d,[0,1,0]))
  a,b=np.meshgrid(np.linspace(-1,1,5),np.linspace(0,1,9))
  q=p+d*b[:,:,None]+width*(.02+sin(pi*b)**.54)[:,:,None]*a[:,:,None]*perp
  q[:,:,1]+=width*(.19*sin(pi*b)-.16*a*a)
  v,f=grid(q);uv=np.c_[b.ravel(),a.ravel()*.5+.5]
  for sign in [1,-1]:m.part(v+[0,sign*.00027,0],f if sign==1 else f[:,::-1],mat,uv,weights if moving else rigid)
 for j in range(11):
  q=j/5-1;fork=1-(.61 if i in (1,3) else -.17)*(1-abs(q))
  plume([r*.28*q,0,-L*.31],[r*1.17*q,.018*q*q,-L*.44-T*fork],r*.23,2 if i else 0,False)
 for side in [1,-1]:
  for k in range(19):
   a=k/18;w=span*.5;Z=C*.38-S*a**2
   start=[side*w*(.03+.56*a),r*.3*sin(a*pi),C*.25-.29*S*a]
   tip=[side*w*(.13+.87*a),r*.28*sin(pi*a)-.28*r*a,Z-C*(1-.81*a**4)]
   plume(start,tip,C*(.18 if k<12 else .135),2 if k>=13 else 1,True)
  a,b=np.meshgrid(np.linspace(0,1,10),np.linspace(.025,1,25))
  v,f=grid(np.stack([side*w*b,r*.29*sin(pi*b)-.24*r*b+C*.13*sin(pi*a),C*.46-S*b*b-a*C*(.72-.68*b**3)],2))
  for sign in [1,-1]:m.part(v+[0,.00045*sign,0],f if sign==1 else f[:,::-1],1,v[:,::2]/C,weights)
 t=np.linspace(0,1/rate,25);q=t*rate*2*pi;tracks={}
 for base,side in [(1,1),(4,-1)]:
  for k,amp in enumerate([32,18,21]):
   wave=sin(q-.64*k);tracks[base+k]=np.c_[wave*3,side*cos(q)*4,side*(amp*wave+[7,-3,-9][k])]
 m.clip('Flight',t,tracks);m.save('Birds/BRD_%03d_%s.glb'%(i+1,name))
if __name__=='__main__':
 for i,row in enumerate(birds):bird(i,row)
