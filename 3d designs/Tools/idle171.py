from fit159 import *
import copy
j,d=load(Path('dog171.glb'));a=copy.deepcopy(next(x for x in j['animations'] if x['name']=='Look'));a['name']='Idle'
for c in a['channels']:
 sm=a['samplers'][c['sampler']];t=np.arange(241,dtype='f')/60;phase=2*np.pi*t/4
 nod=c['target']['node'];waves={2:[1.5*np.sin(2*phase),2*np.sin(phase),np.zeros_like(t)],3:[-1*np.sin(2*phase),4*np.sin(phase+.2),1.7*np.sin(phase)],4:[2*np.sin(phase),8*np.sin(3*phase+.4),np.zeros_like(t)]}
 q=Rotation.from_euler('xyz',np.stack(waves[nod],axis=1),degrees=True).as_quat().astype('f');q[-1]=q[0]
 sm['input']=store(j,d,sm['input'],t[:,None]);sm['output']=store(j,d,sm['output'],q)
j['animations'].append(a);Path('idle').mkdir(exist_ok=True);write(Path('idle/idle171.glb'),j,d)
