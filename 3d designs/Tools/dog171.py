from fit159 import *
src=Path('ANM_007_Dog.glb');j,d=load(src);parts=list(mesh(j,d))
def bell(x,c,s):return np.exp(-((x-c)/s)**2)
for i,part in enumerate(parts):
 p,n,u,b,w,f,t=part;x,y,z=p.T;at=j['meshes'][0]['primitives'][i]['attributes']
 if i==0:
  x*=1+.18*bell(z,.17,.13)-.10*bell(z,-.04,.09)+.10*bell(z,-.2,.09)
  y+=.048*bell(z,-.058,.118)*np.clip((.48-y)/.13,0,1)-.018*bell(z,.155,.085)
 elif i==1:x*=1.19
 elif i==2:
  y+=.012*bell(z,.39,.09)*np.clip((y-.52)/.1,0,1)
  x*=1+.08*bell(z,.41,.06)
 elif i==3:
  fct=np.clip((z-.45)/.16,0,1);x*=.9-.17*fct;y[:]=.505+(y-.505)*(.88-.16*fct)
  y-=.015*bell(z,.55,.06);z-=.019*fct
 elif i==4:z-=.019;y-=.005;x*=.90
 elif i in range(5,11):
  p[:]=p.mean(0)+(p-p.mean(0))*1.18
  x+=np.sign(x)*.005;z+=.002
 elif i in [11,12]:
  top=np.clip((y-.58)/.12,0,1);x-=np.sign(x)*.024*top;z+=.036*top**2;y+=.018*top
 elif i==13:y+=.023*bell(z,-.32,.06)
 elif i in [14,19,24,29]:
  taper=bell(y,.346,.09);x+=.011*np.sign(x)*taper
  z+=.014*bell(y,.18,.05)*(1 if i<24 else -1)
 else:continue
 q=j['meshes'][0]['primitives'][i];tri=f.reshape(-1,3);r=p[tri];norm=np.zeros_like(p)
 fn=np.cross(r[:,1]-r[:,0],r[:,2]-r[:,0])
 for col in tri.T:np.add.at(norm,col,fn)
 length=np.linalg.norm(norm,axis=1,keepdims=True)
 norm=np.where(length>1e-10,norm/np.maximum(length,1e-10),n)
 norm[(norm*n).sum(1)<0]*=-1
 for key,val in [('POSITION',p),('NORMAL',norm)]:at[key]=store(j,d,at[key],val)
for i,color in [(0,[.62,.43,.29,1]),(1,[.78,.56,.38,1]),(6,[.18,.055,.016,1])]:
 j['materials'][i]['pbrMetallicRoughness']['baseColorFactor']=color
write(Path('dog171.glb'),j,d)
assert j['animations']==load(src)[0]['animations']
