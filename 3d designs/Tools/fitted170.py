from fit159 import *
j,d=load(Path('HUM_IND_013.glb'));a,e=load(Path('coat170.glb'))
assert j['nodes'][1:]==a['nodes'][1:]
assert np.allclose(array(j,d,j['skins'][0]['inverseBindMatrices']),array(a,e,a['skins'][0]['inverseBindMatrices']))
host=list(mesh(j,d));coat=list(mesh(a,e));sheet=Image.new('RGB',(1080,960))
p,n,u,b,w,f,t=host[2];f=f.reshape(-1,3);f=f[p[f,1].min(1)<.69];host[2]=(p,n,u,b,w,f.copy(),t)
for row,name in enumerate(['Observe','Walk','Greet','Bend']):
 t,m=pose(j,d,name)
 for col,k in enumerate(np.linspace(0,len(t)-1,8,dtype=int)[1:-1]):
  sheet.paste(frame(host[:1]+host[2:]+coat,m[k],1.77,[0,.8,1.6,3.1,-1.6,-.5][col]),(180*col,240*row))
sheet.save('fitted170.jpg',quality=95)
