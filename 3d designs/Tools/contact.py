from show import *
from gait import *
def check():
 results={}
 for path in sorted(Path('Humans').glob('*/*.glb')):
  if 'IND_001' in path.name:continue
  s=SkinnedGLB(str(path));v=s.prims[0]['pos'];points=[np.where((v[:,1]<.006)&(v[:,0]*side>0))[0] for side in [1,-1]]
  test=[[],[]]
  for f in range(73):
   t=f/60;posed=s.pose('Walk',t)[0][0]
   for j,k in enumerate(points):
    if (t/DURATION+.5*j)%1<=.56:test[j].append(posed[k]+[0,0,t*SPEED])
  # Correct phase wrapping for the split stance before measuring travel.
  for side,samples in enumerate(test):
   data=np.array(samples);data[:,:,2]=np.unwrap(data[:,:,2],axis=0,period=DURATION*SPEED)
   results[path.stem+['_L','_R'][side]]=dict(max_slide_mm=round(float(np.linalg.norm(np.ptp(data[:,:,[0,2]],axis=0),axis=1).max()*1000),2),sole_y_mm=[round(float(f(data[:,:,1].min(1))*1000),2) for f in [np.min,np.max]])
 print(results);Path('Quality Reports/Contact.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':check()
