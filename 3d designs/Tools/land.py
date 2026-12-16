"""Land studies. Each tile has its own height function, seed and baked biome map."""
from mesh import *
from scipy.ndimage import zoom,gaussian_filter
from numpy import sin,cos,exp,tanh,sqrt,abs,pi
families=['Alpine','Gorge','Caldera','Dunes','Coast','Highlands','River','Farmland','Mesa','Seabed']
def terrain(i):
 family,k=divmod(i,5);rng=np.random.default_rng(8500+i)
 size=321
 z,x=np.mgrid[-1:1:complex(size),-1:1:complex(size)]
 def noise(n):return zoom(rng.normal(size=(n,n)),size/n,order=3)
 a,b,c,d,e,f=[noise(n) for n in (5,10,20,40,80,160)]
 u=x+.09*a+.025*c;w=z+.08*b+.02*d
 ang=np.arctan2(w,u);r=np.hypot(u,w);t=k*.16
 fractal=.16*a+.085*b+.04*c+.019*d+.01*e+.005*f
 ridges=.2*(1-abs(b))+.09*(1-abs(c))+.042*(1-abs(d))+.02*(1-abs(e))+.008*(1-abs(f))
 path=x-.32*sin(z*(3+3*t)+k)-.09*sin(z*8)+.025*c
 palette=['6b7945','8b857c','f2f6ff'];relief=50;span=150
 def peak(x0,z0,s):return exp(-((u-x0)**2+(w-z0)**2)/s)
 if family==0:
  h=.08+(.9-r*.65+ridges+.15*cos((3+k)*ang)*r).clip(0)*(.8+.37*peak(.3-t,.2,.2))+.25*fractal
 elif family==1:
  h=.6+.46*tanh((abs(path)-.14-t*.21)*11)+.13*ridges+.25*fractal+.022*sin(w*14+u*7)
  palette=['80603e','a55439','e7b579'];relief=32
 elif family==2:
  h=exp(-((r-.47-t*.2)/(.18+t*.16))**2)*(.82+.34*ridges+.11*a)+.17*fractal+.21*peak(t-.2,0,.048)
  palette=['383737','685952','b8a796']
 elif family==3:
  phase=(x*cos(t)+z*sin(t))*(13+2*k)+2.9*sin(z*3+k)+.35*a
  h=.48+.3*cos(phase)+.1*sin(2*phase)+.09*sin(z*6)+.18*fractal
  palette=['ae6836','da9f5e','f6d195'];relief=10
 elif family==4:
  h=.25*tanh((path+t-.4)*5)+.27*peak(t-.36,-.25,.09)+(.32+path*.25)*fractal+.13*ridges
  palette=['507b78','e1cb98','638451'];relief=18
 elif family==5:
  h=.58*exp(-((w-u*t)**2)*2)+.54*fractal+.16*cos(u*(4+k)+w*2)+.08*ridges
  palette=['364e39','658047','a1aa62'];relief=26
 elif family==6:
  h=.24*tanh((abs(path)-.1-t*.1)*18)+.35*abs(path)+.23*fractal+.07*sin(z*3)
  palette=['386267','aeae73','496c35'];relief=8
 elif family==7:
  field=(x*.65+z*.35+fractal*.35)*(5+k)
  h=(field+.15*sin(2*pi*field))*.09+.03*fractal-.055*exp(-(path/.075)**2)
  palette=['676634','b2aa4a','67804a'];relief=10
 elif family==8:
  mask=peak(-.43,-.2,.21)+peak(.27,.32-t,.14)+peak(.55,-.59,.09)
  h=.44*tanh((mask-.32)*8)+.28*mask+.21*fractal+.028*sin(mask*43)
  palette=['aa7548','92442f','dfad78'];relief=38
 else:
  h=.42*fractal+.18*ridges+.07*sin(39*x+9*z+2*b)+.65*peak(t-.3,.1,.11)+.35*peak(-.4,-.35,.05)
  palette=['25484d','548681','b8bd95'];relief=12
 h-=h.min();h*=relief
 slope=np.linalg.norm(np.gradient(gaussian_filter(h,1.6)),axis=0)*size/span
 mask=(h/h.max()+.04*c+.025*d).clip(0,1)
 if family==0:mask=np.where(mask>.72,1,mask*.61)
 colors=rgb(''.join(palette)).reshape(3,3)*255
 tex=np.stack([np.interp(mask,[0,.5,1],ch) for ch in colors.T],2)
 rock=np.clip((slope-.52)*2,0,1)[:,:,None]
 if family in [0,2,4,5,6]:tex=tex*(1-rock)+rock*np.array([117,110,100])
 tex*=1+(.046*e+.041*f+.04*d+.03*rng.normal(size=h.shape))[:,:,None]
 v,faces=grid(np.stack([x*span/2,gaussian_filter(h,1),z*span/2],2)[::4,::4])
 v[:,1]-=v[:,1].min()
 model=Model();model.part(v,faces,model.mat(families[family],'ffffff',.91,tex=tex),v[:,::2]/span*.997+.5)
 model.save('Mountains and Terrain/TER_%03d_%s.glb'%(i+1,families[family]))
if __name__=='__main__':
 for i in range(50):terrain(i)
