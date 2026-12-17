"""Apply to original Batch 74 garments only. Retain active skin bindings and clips."""
from v13_seams import *
def tailor(src,dst):
 j,d=load(src);k=int(src.name[4:7]);qs=j['meshes'][0]['primitives']
 assert k in range(28,33)
 if k==29:
  q=qs[1];at=q['attributes'];v=array(j,d,at['POSITION'])
  f=array(j,d,q['indices']).reshape(-1,3);keep=abs(v[:,0])<.3
  assert (~keep).sum()==56 and np.all(keep[f].all(1)==keep[f].any(1))
  idx=(keep.cumsum()-1)[f[keep[f].all(1)]].astype(f.dtype)
  for key,i in list(at.items()):at[key]=store(j,d,i,array(j,d,i)[keep])
  q['indices']=store(j,d,q['indices'],idx.reshape(-1,1))
 else:
  start=1 if k==28 else 2
  shell=qs[start];v=array(j,d,shell['attributes']['POSITION'])
  lo,hi=v[:,1].min(),v[:,1].max();hem={28:.619,30:.76,31:.55,32:.872}[k]
  for q in qs[start:start+3]:
   at=q['attributes'];p=array(j,d,at['POSITION']);n=array(j,d,at['NORMAL'])
   t=(hi-p[:,1])/(hi-lo)
   # Taper top of extension inside the jacket, and reduce flare at the bottom.
   sx=.76+(.10 if k!=32 else .05)*t
   sz=.70+.21*t
   if k in (30,31):
    blend=np.clip(t*6,0,1);sx=.81+.20*blend;sz=.78+.28*blend
   p[:,0]*=sx;p[:,2]=(p[:,2]-.015)*sz+.015
   p[:,1]=1.005-t*(1.005-hem)
   n[:,0]/=sx;n[:,2]/=sz;n[:,1]/=(1.005-hem)/(hi-lo)
   n/=np.linalg.norm(n,axis=1,keepdims=True)
   at['POSITION']=store(j,d,at['POSITION'],p);at['NORMAL']=store(j,d,at['NORMAL'],n)
  if k==31:
   j['materials'][0]['pbrMetallicRoughness']['baseColorFactor']=[.48,.73,.82,1.]
  if k==32:
   for q in qs[start+1:start+3]:q['material']=0
 dst.parent.mkdir(exist_ok=True);write(dst,j,d);print(src.stem,unfold(dst))
if __name__=='__main__':
 for x in sys.argv[1:]:tailor(Path(x),Path('tailored')/Path(x).name)
