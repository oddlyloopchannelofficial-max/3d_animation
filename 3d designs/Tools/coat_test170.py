from fit159 import *
j,d=load(Path('HUM_IND_013.glb'));host=list(mesh(j,d));storedata={}
def combine(parts):
 off=0;faces=[]
 for part in parts:
  faces.append(part[5].reshape(-1,3)+off);off+=len(part[0])
 return np.vstack(faces)
for suffix in ['base','trial']:
 a,e=load(Path('CLO_028_Laboratory_coat.glb' if suffix=='base' else 'coat170.glb'))
 assert a['nodes'][1:]==j['nodes'][1:]
 coat=list(mesh(a,e));storedata[suffix+'faces']=combine(coat[1:3])
 for name in ['Observe','Walk','Greet','Inspect','Bend']:
  t,m=pose(j,d,name)
  storedata[suffix+name]=np.array([np.vstack([skin(part,M) for part in coat[1:3]]) for M in m],dtype='f')
  if suffix=='base':storedata['host'+name]=np.array([skin(host[2],M) for M in m],dtype='f')
p=host[2][0];f=host[2][5].reshape(-1,3)
storedata['whole']=f;storedata['visible']=f[p[f,1].min(1)<.69]
np.savez('coat170.npz',**storedata)
