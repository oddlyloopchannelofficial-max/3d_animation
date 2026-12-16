"""Non-destructive topology-preserving corrections on the reviewed studies.
Run only after their first import. Earlier revisions remain in the previous Git commit."""
from studio import *
import sys,subprocess
from fauna import traits
def edit(key):
 p=target(key);b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);data=bytearray(b[28+n:]);meta=g['asset']['extras']
 if meta.get('refinement'):return str(p)
 def read(j):
  a=g['accessors'][j];v=g['bufferViews'][a['bufferView']]
  return np.frombuffer(data,'<f4' if a['componentType']==5126 else '<u2',offset=v['byteOffset'],count=v['byteLength']//(4 if a['componentType']==5126 else 2)).reshape(a['count'],-1)
 i=int(key[-3:]);pts=[]
 for k,q in enumerate(g['meshes'][0]['primitives']):
  at=q['attributes'];v=read(at['POSITION']);pts.append(v);idx=read(q['indices']).reshape(-1,3)
  x,y,z=v.T
  if key.startswith('ANM'):
   L,A,R,H,M,E,T=np.array(traits[i-7].split()[:7],float)/100;h=A-.77*R
   if k==0:
    # Taper the flank, lift the abdomen, accent the shoulder and haunch.
    tuck=np.exp(-((z/L+.104)/.16)**2)
    y+=np.maximum(h-y,0)*tuck*(.14 if i in [9,10,11,13] else .38)
    x*=1-.13*tuck+.035*np.cos(5*pi*z/L)
   if k>=10 and len(v)==575 and y.min()<.24*A:
    # Slim the shaft while blending the upper limb into the torso.
    gridv=v.reshape(23,25,3);axis=gridv[:,:-1].mean(1)
    for j,u in enumerate(np.linspace(0,1,23)):
     gridv[j,:,0]=axis[j,0]*(1-.24*u**4)+(gridv[j,:,0]-axis[j,0])*(.8+.18*sin(pi*u)-.32*u**7)
     gridv[j,:,2]=axis[j,2]+(gridv[j,:,2]-axis[j,2])*(.8+.2*sin(pi*u)-.22*u**6)
   if k==3 and i in [7,8,24,25]:y+=H*.1*np.sin(np.linspace(0,pi,len(y)))
   if k>=11 and len(v)==575 and y.min()>h and i in [7,8,24,25]:
    u=(y-y.min())/np.ptp(y);x*=1+.14*u;z-=H*.25*u*u
   if i==18 and k>10 and len(v)==247 and y.max()>A+R*.6:
    z*=1.45;y-=R*.34
   if i in [9,11,14,15,30,31] and k>=11 and len(v)==575 and y.min()>h:
    x*=1+.64*(y-y.min())/np.ptp(y)
  if key.startswith('CLO'):
   if i in [6,12,23,37,38] and k==0:
    # Project outer cut rings and their paired inner wall onto smooth openings.
    N=len(v)//2;faces=idx[(idx<N).all(1)]
    e=np.sort(np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1)
    e,c=np.unique(e,axis=0,return_counts=True);r=np.unique(e[c==1]);r=np.r_[r,r+N]
    if i==12:y[r[y[r]<1.17]]=1.096
    if i in (6,37):x[r[abs(x[r])>.156]]=np.sign(x[r[abs(x[r])>.156]])*.183
    if i==38:y[r[y[r]>.92]]=.986
   if i in [3,34] and k>=3:
    x*=1.12;z*=1.14
   if i==15:x*=1.49;y-=.068*np.clip((1.33-y)/.38,0,1)
   if i==5:z+=.022*np.tanh((z-.03)*19)
   if i==23 and k==1:y[y<1.03]=1.005+.12*(y[y<1.03]-1)
   if i in [9,10] and k>0 and len(v) in (243,2916):x*=1.058;z*=1.045
  if key.startswith('BRD'):
   if len(v) in (112,465) and i in (13,14,18,19,44,45,46):
    s=np.sign(x);u=np.linspace(0,1,len(v))
    # Fold secondaries over the flanks instead of presenting a splayed fan.
    x*=.94;z-=np.maximum(0,y.mean()-y)*.32
   if len(v)==126 and i==13:x*=1.66
   if len(v)==126 and i==45:y*=.77
   if len(v)==575 and k==0 and i==19:
    y0=y.mean();z*=.56;y[:]=y0+(y-y0)*1.15
   if k==0 and i in (14,44,46):x*=.83;y[:]=y.mean()+(y-y.mean())*.89
   if k==0 and i in (11,12,26):y[:]=y.mean()+(y-y.mean())*1.09
  a=g['accessors'][at['POSITION']];a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
  a,b0,c=v[idx].transpose(1,0,2);fn=np.cross(b0-a,c-a);normal=read(at['NORMAL']);n1=np.zeros_like(normal)
  for j in range(3):np.add.at(n1,idx[:,j],fn)
  ok=np.linalg.norm(n1,axis=1)>1e-13;normal[ok]=unit(n1[ok])
 meta['refinement']=1
 s=json.dumps(g,separators=(',',':')).encode();s+=b' '*(-len(s)%4)
 new=struct.pack('<4sIII4s',b'glTF',2,28+len(s)+len(data),len(s),b'JSON')+s+struct.pack('<I4s',len(data),b'BIN\0')+data
 tmp=p.with_suffix('.pending');tmp.write_bytes(new);tmp.replace(p)
 return str(p)
if __name__=='__main__':
 keys=sys.argv[1:];assert len(keys)<=10
 paths=[edit(k) for k in keys]
 subprocess.run(['blender','-b','-t','3','--factory-startup','--disable-autoexec','--python-exit-code','1','-P','Tools/batch_import.py','--',*paths],check=True,stdout=sys.stderr)
 ledger=Path('asset_index.json')
 import hashlib
 rows=json.loads(ledger.read_text())
 for r in rows:
  if r['path'] not in paths:continue
  p=Path(r['path']);b=p.read_bytes();g=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
  acc=[g['accessors'][q['attributes']['POSITION']] for q in g['meshes'][0]['primitives']]
  bounds=[np.min([a['min'] for a in acc],0).tolist(),np.max([a['max'] for a in acc],0).tolist()]
  ps=[np.frombuffer(b,dtype='<f4',offset=28+struct.unpack_from('<I',b,12)[0]+g['bufferViews'][a['bufferView']]['byteOffset'],count=a['count']*3).reshape(-1,3) for a in acc]
  v=np.vstack(ps);r.update(version=2,size=len(b),bounds=bounds,sha256=hashlib.sha256(b).hexdigest(),geometry_sha256=hashlib.sha256(v[np.lexsort(v.T)].tobytes()).hexdigest(),refinement='Tools/refine.py')
 ledger.write_text(json.dumps(rows,indent=1))
 subprocess.run([sys.executable,'Tools/ledger.py'],check=True,stdout=sys.stderr)
 print(json.dumps(paths))
