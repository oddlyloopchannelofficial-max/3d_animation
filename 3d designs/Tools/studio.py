"""Swept sections, studio surfaces and weight-preserving glTF export."""
from mesh import *
from scipy.interpolate import PchipInterpolator
from numpy import pi,sin,cos
from scipy.spatial import cKDTree
CAT=json.loads(Path('Tools/catalogue.json').read_text())
def make(key):
 m=Model();m.j['asset']['extras']=dict(source='Tools/'+{'CLO':'tailor','BRD':'aviary','ANM':'fauna'}[key[:3]]+'.py',license='original',limitations='Study only. Check silhouettes, deformation, species details, ground contact and performance before scene use.')
 return m
def target(key):
 return Path({'CLO':'Clothing/Fitted','BRD':'Birds','ANM':'Animals/Land and Water'}[key[:3]])/(key+'_'+CAT[key].replace(' ','_')+'.glb')
def rigid(k):
 def bind(v):return np.tile([k,0,0,0],(len(v),1)),np.tile([1.,0,0,0],(len(v),1))
 return bind
def surface(m,p,mat,bind,uv=None,reverse=False):
 v,f=grid(p)
 if uv is None:
  a,b=np.meshgrid(np.linspace(0,1,p.shape[1]),np.linspace(0,1,len(p)));uv=np.c_[a.ravel(),b.ravel()]
 m.part(v,f[:,::-1] if reverse else f,mat,uv,bind if callable(bind) else rigid(bind))
def sweep(m,rows,mat,bind,axis=2,N=23,K=25,fold=0):
 # xyz + two radii, section planes XY, ZX or YZ
 t=np.linspace(0,1,N);a=np.linspace(0,2*pi,K)
 r=PchipInterpolator(np.linspace(0,1,len(rows)),rows)(t)
 p=np.tile(r[:,None,:3],(1,K,1));w=1+fold*(sin(12*a[None,:]+t[:,None]*2)+.4*sin(23*a[None,:]-3*t[:,None]))
 p[:,:,(axis+1)%3]+=w*cos(a)*r[:,3,None];p[:,:,(axis+2)%3]+=w*sin(a)*r[:,4,None]
 surface(m,p,mat,bind,reverse=r[-1,axis]>r[0,axis])
def oval(m,c,r,mat,k):
 a,b=np.meshgrid(np.linspace(0,2*pi,19),np.linspace(-pi/2+.002,pi/2-.002,13))
 surface(m,c+np.stack([cos(a)*cos(b),sin(b),sin(a)*cos(b)],2)*r,mat,k)
def cord(m,points,width,mat,k):
 t=np.linspace(0,1,max(10,len(points)*4));p=PchipInterpolator(np.linspace(0,1,len(points)),points)(t)
 z=unit(np.gradient(p,axis=0));ref=np.eye(3)[np.argmin(np.max(abs(z),axis=0))]
 x=unit(np.cross(z,ref));y=np.cross(z,x);a=np.linspace(0,2*pi,11)
 r=np.interp(t,np.linspace(0,1,len(width)),width) if isinstance(width,list) else np.full(len(t),width)
 surface(m,p[:,None,:]+r[:,None,None]*(x[:,None,:]*cos(a)[None,:,None]+y[:,None,:]*sin(a)[None,:,None]),mat,k,reverse=True)
def fabric(m,name,c,i,style='weave'):
 y,x=np.mgrid[:256,:256];rng=np.random.default_rng(i);l=1+rng.normal(0,.033,x.shape)+.043*sin(2.1*x)+.04*cos(2.3*y)
 if style=='check':l*=1-.19*((x%48<6)|(y%48<6))-.17*((x%48<2)|(y%48<2))
 if style=='stripe':l*=1-.18*(x%21<3)
 if style=='spots':l*=1-.68*((sin(.23*x+sin(.13*y))+cos(.32*y))>1.35)
 if style=='bars':l*=1-.83*(sin(.38*x+2*sin(.041*y)+.5*cos(.1*x))>.54)
 return m.mat(name,'ffffff',.75,tex=255*l[:,:,None]*rgb(c))
