"""Use MakeHuman hm08 CC0 data. See Licenses for exact inputs."""
from mesh import *
import sys
from scipy.spatial.distance import cdist
base=[];groups={}
for l in open(sys.argv[1]):
 if l.startswith('v '):base.append(list(map(float,l.split()[1:])))
 if l.startswith('g '):group=groups.setdefault(l.split()[1],[])
 if l.startswith('f '):
  ids=[int(i.split('/')[0])-1 for i in l.split()[1:]]
  for a,b in zip(ids[1:],ids[2:]):group.append([ids[0],a,b])
d=np.load(sys.argv[2])
def character(region,num,gender,age,mix,height,tone,shirt,wrap):
 v=np.array(base)
 for ethnic,wt in zip(['african','asian','caucasian'],mix):
  for a,w in [('young',1-age),('old',age)]:
   key='targets/macrodetails/'+ethnic+'-'+gender+'-'+a
   v[d[key+'.index'].astype(int)]+=wt*w*d[key+'.vector']*.001
 body=np.array(groups['body']);v[:,1]-=v[body,1].min();v*=height/v[body,1].max()
 def center(k):return v[np.unique(groups['joint-'+k])].mean(0)
 bones=[('root',-1,np.zeros(3))]
 for i,k in enumerate(['pelvis','spine-3','spine-1','neck','head']):bones.append((k,i,center(k)))
 for side in ['l-','r-']:
  h=len(bones)
  for i,(k,parent) in enumerate(zip(['shoulder','elbow','hand','upper-leg','knee','ankle','foot-2'],[3,h,h+1,1,h+3,h+4,h+5])):
   bones.append((side+k,parent,center(side+k)))
 def skin(p):
  distances=[]
  for i,(_,_,start) in enumerate(bones):
   end=bones[{1:2,2:3,3:4,4:5,6:7,7:8,9:10,10:11,11:12,13:14,14:15,16:17,17:18,18:19}.get(i,i)][2]
   t=end-start
   distances.append(np.linalg.norm(p-start-np.clip(((p-start)@t)/max(t@t,1e-8),0,1)[:,None]*t,axis=1))
  a=np.stack(distances,1);a[:,0]=10;a[p[:,1]>center('neck')[1]+.035,5]=0
  j=np.argsort(a)[:,:4];w=np.exp(-np.take_along_axis(a,j,1)*65)
  for side,ankle in [(1,11),(-1,18)]:
   select=(p[:,1]<.067)&(p[:,0]*side>0);j[select]=[ankle,0,0,0];w[select]=[1,0,0,0]
  return j,w/w.sum(1)[:,None]
 model=Model();model.rig(bones)
 def part(p,f,m):model.part(p,f,m,p[:,:2]*5,skin)
 def ell(c,r,m):
  obj=tm.creation.icosphere(3);part(obj.vertices*r+c,obj.faces,m)
 rng=np.random.default_rng(811+num)
 y,x=np.indices((96,96));weave=232+10*np.sin(x*2.094)*np.cos(y*2.094)+rng.normal(0,5,x.shape)
 cloth=model.mat('Cotton',shirt,.82,tex=np.repeat(weave[:,:,None],3,2))
 leg=model.mat('Twill','30445a',.84,tex=np.repeat(weave[:,:,None],3,2))
 skinmat=model.mat('Complexion',tone,.58);hair=model.mat('Hair','2a1e1a' if age<.6 else '514844',.84)
 white=model.mat('Sclera','dfd4c4');iris=model.mat('Iris','392017',.34);black=model.mat('Pupil','161119',.23)
 waist=center('spine-4')[1];neck=center('neck')[1]
 p=v[body].mean(1);x,y,z=p.T
 exposed=(y>neck-.065)|((np.abs(x)>abs(center('l-elbow')[0])*.61)&(y>waist-.1))|(y<.115)
 if wrap:exposed|=y<.28
 part(v,body[exposed],skinmat)
 tights=np.array(groups['helper-tights']);p=v[tights].mean(1);x,y,z=p.T
 clothv=v.copy();clothv[:,0]*=1.024;clothv[:,2]*=1.065;clothv[:,2]+=.0025*np.sin(v[:,1]*124+v[:,0]*32)
 upper=(y>waist-.035)&(np.abs(x)<abs(center('l-elbow')[0])*1.02)
 top=clothv.copy();top[:,1]=np.maximum(top[:,1],waist-.018);top[:,0]*=1.025;top[:,2]*=1.04
 direction=unit(center("l-elbow")-center("l-shoulder"));cut=center("l-shoulder")+.69*(center("l-elbow")-center("l-shoulder"))
 for side in [-1,1]:
  flip=np.array([side,1,1]);excess=(top*flip-cut)@direction;sel=(top[:,0]*side>.19)
  top[sel]-=np.maximum(excess[sel],0)[:,None]*direction*flip
 part(top,tights[upper],cloth)
 if not wrap:part(clothv,tights[(y<=waist+.01)&(y>.09)],leg)
 else:
  a,t=np.meshgrid(np.linspace(-np.pi,np.pi,129),np.linspace(0,1,61))
  r=1+.032*np.cos(23*a+2*t)+.04*np.sin(42*a)*np.exp(-a*a*5)
  pts=np.stack([(.247-.082*t)*r*np.sin(a),.204+t*(waist+.002-.204)+.006*np.sin(7*a)*(1-t),.025+(.16-.026*t)*r*np.cos(a)],2)
  pp,ff=grid(pts);border=np.isin(np.arange(len(ff))//256,[1,3,4,56,58])
  part(pp,ff[~border],model.mat('Veshti','fff5df',.85,tex=np.repeat(weave[:,:,None],3,2)));part(pp,ff[border],model.mat('Woven border','ce9437'))
 for side in ['l-','r-']:
  c=center(side+'eye');rad=.0144
  ell(c,[rad]*3,white);ell(c+[0,0,rad*.94],[.0064,.0064,.0018],iris);ell(c+[0,0,rad*1.025],[.003,.003,.001],black)
  ell(c+[0,.016,rad*1.01],[.019,.003,.009],hair)
 mask=(v[body].mean(1)[:,1]>center('l-eye')[1]+.038+np.minimum(0,(v[body].mean(1)[:,2]-center('l-eye')[2])*.39))
 scalp=v.copy();pivot=center('head');scalp=(scalp-pivot)*[1.09,1.11,1.09]+pivot
 hairmesh=tm.Trimesh(scalp,body[mask],process=True);hairmesh=max(hairmesh.split(only_watertight=False,repair=False),key=lambda o:len(o.faces));tm.smoothing.filter_taubin(hairmesh,iterations=6);part(hairmesh.vertices,hairmesh.faces,hair)
 if gender=='female':ell(pivot+[0,.033,-.079],[.071,.071,.064],hair)
 t=np.linspace(0,4,49);q=np.sin(t*np.pi/2);o=q*0
 model.clip('Observe',t,{3:np.c_[q*1.7,o,o],4:np.c_[o,6*q,o],5:np.c_[q*3,14*q,o],6:np.c_[o,o,-18+q],13:np.c_[o,o,18-q]})
 from gait import walk
 if not wrap:walk(model,bones)
 model.save('Humans/'+region+'/HUM_'+region[:3].upper()+'_%03d.glb'%num)
character('Indian',1,'male',.37,[.25,.4,.35],1.72,'965b40','498583',True)
character('American',1,'female',.1,[.43,.15,.42],1.66,'aa6b4c','bd5945',False)
character('Indian',2,'female',.55,[.18,.55,.27],1.59,'80472f','b37c31',False)
character('American',2,'male',.76,[.12,.08,.80],1.81,'cd9270','465676',False)
