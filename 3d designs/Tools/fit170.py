from fit159 import *
a,e=load(Path('CLO_028_Laboratory_coat.glb'))
for i,part in enumerate(mesh(a,e)):
 if i not in (1,2):continue
 p,n,u,b,w,f,t=part;at=a['meshes'][0]['primitives'][i]['attributes']
 t=np.clip((1.005-p[:,1])/.155,0,1);t=t*t*(3-2*t)
 p[:,0]*=1+t*.104
 p[:,2]=.018+(p[:,2]-.018)*(1+t*.20)
 n[:,0]/=1+t*.104;n[:,2]/=1+t*.20;n/=np.linalg.norm(n,axis=1,keepdims=True)
 assert np.isfinite(n).all()
 for k,val in [('POSITION',p),('NORMAL',n)]:at[k]=store(a,e,at[k],val)
write(Path('coat170.glb'),a,e)
