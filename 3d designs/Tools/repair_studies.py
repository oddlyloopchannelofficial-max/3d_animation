"""Second pass on eight excluded studies only. Keep original versions in Git history."""
from studio import *
import sys,subprocess
def adjust(key):
 p=target(key);b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);i=int(key[-3:])
 if g['asset']['extras'].get('repair'):return str(p)
 m=Model();m.j=g;m.buf=bytearray(b[28+n:]);m.j['asset']['extras']['repair']=1
 def read(j):
  a=g['accessors'][j];v=g['bufferViews'][a['bufferView']]
  return np.frombuffer(m.buf,dtype='<f4' if a['componentType']==5126 else '<u2',offset=v['byteOffset'],count=v['byteLength']//(4 if a['componentType']==5126 else 2)).reshape(a['count'],-1).copy()
 prim=g['meshes'][0]['primitives']
 if key.startswith('ANM'):
  # Replace the failed four-legged stance. Preserve the original material library.
  g['meshes'][0]['primitives']=[];g['nodes']=[dict(mesh=0)];g['scenes']=[dict(nodes=[0])];g['animations']=[]
  if i==45:
   m.rig([('Back',-1,np.zeros(3)),('Neck',0,np.array([0,.074,.13]))]+[('Flipper%d'%j,0,np.array([.09*(-1)**j,.062,.116 if j<2 else -.116])) for j in range(4)])
   sweep(m,[[0,.032,0,.183,.129],[0,.068,0,.229,.169],[0,.092,0,.218,.157],[0,.148,0,.159,.118],[0,.172,0,.006,.004]],7,0,1)
   for h in [.067,.077]:
    t=np.linspace(0,2*pi,53);cord(m,np.c_[.168*cos(t),h+t*0,.226*sin(t)],.004,1,0)
   for j in range(5):
    z=(j-2)*.065
    for s in [-1,1]:
     cord(m,[[0,.173-.93*z*z,z],[.09*s,.153-.95*z*z,z+.014],[.146*s*(1-9*z*z),.088,z+.017]],[.002,.0025,.001],6,0)
   oval(m,[0,.084,.203],[.039,.043,.096],0,1)
   oval(m,[0,.098,.274],[.05,.046,.064],0,1)
   for s in [-1,1]:
    oval(m,[s*.043,.114,.302],[.011]*3,3,1)
    oval(m,[s*.049,.119,.307],[.003]*3,4,1)
   for j in range(4):
    s=(-1)**j;z=.121 if j<2 else -.121
    cord(m,[[.067*s,.067,z],[.145*s,.041,z],[.19*s,.022,z*.62]],[.04,.034,.021],0,j+2)
    for t in [-1,0,1]:cord(m,[[.18*s,.022,z*.64+t*.012],[.214*s,.008,z*.5+t*.018]],[.01,.002],1,j+2)
   t=np.linspace(0,3.5,61);o=t*0;m.clip('Explore',t,{1:np.c_[5*sin(t*2*pi/3.5),12*sin(t*2*pi/3.5),o]})
  else:
   kang=i==37;size={34:.49,35:1.18,36:.82,37:1.46}[i];w={34:.163,35:.284,36:.212,37:.142}[i];dark=2 if i!=34 else 7
   def P(*x):return np.array(x)*size
   def ell(pos,rad,c,k):oval(m,P(*pos),P(*rad),c,k)
   def rope(points,width,c,k):cord(m,np.array(points)*size,np.array(width).tolist() if size==1 else [x*size for x in width],c,k)
   def loft(rows,c,k):sweep(m,np.array(rows)*size,c,k,1,32,40)
   neck=.882 if not kang else .925;zh=.221 if not kang else .287
   bones=[('Pelvis',-1,P(0,0,0)),('Chest',0,P(0,.53,0)),('Head',1,P(0,neck,zh))]
   for s in [-1,1]:
    k=len(bones);bones.extend([('Humerus'+str(s),1,P(w*s,.703,.123)),('Forearm'+str(s),k,P((w+.08)*s,.405,.164)),('Palm'+str(s),k+1,P((w+.06)*s,.12,.32))])
   m.rig(bones)
   loft([[0,.247,-.124,.023,.026],[0,.32,-.137,.152,.175],[0,.456,-.113,.185,w*.88],[0,.61,.017,.178,w*.92],[0,.735,.088,.171,w],[0,.807,.117,.112,w*.66],[0,.858,.16,.033,.051]],0,0)
   rope([[0,.69,.068],[0,.813,.152],[0,neck,zh]],[.125,.105,.097],0,1)
   if not kang:ell((0,.63,.153),(.81*w,.178,.055),dark,1)
   h=.096 if kang else .145
   ell((0,neck,zh),(h,h*1.14,h),0,2)
   ell((0,neck-.037,zh+.77*h),(.82*h,.85*h,.64*h),1 if i==34 or kang else dark,2)
   ell((0,neck-.048,zh+1.28*h),(.63*h,.423*h,.95*h if kang else .39*h),0 if kang else dark,2)
   ell((0,neck-.041,zh+(2.14 if kang else 1.62)*h),(.31*h,.176*h,.16*h),2,2)
   for s in [-1,1]:
    j=3 if s<0 else 6
    if kang:
     loft([[s*.042,neck+.034,zh-.02,.029,.019],[s*.081,neck+.125,zh-.045,.023,.034],[s*.095,neck+.21,zh-.08,.003,.004]],0,2)
    else:
     ell((s*h,neck,zh),(.32*h,.47*h,.18*h),dark,2)
     rope([[0,neck+.052,zh+.113],[.065*s,neck+.06,zh+.146],[.104*s,neck+.045,zh+.121]],[.022,.026,.011],0,2)
    for dx,dy,dz,rad,c in [(0,0,0,.153,6),(.012,0,.089,.111,3),(.021,.052,.18,.042,4)]:
     ell((s*h*(.389+dx),neck+h*(.139+dy),zh+h*(1.19+dz)),(rad*h,)*3,c,2)
    if kang:
     rope([[w*s,.71,.119],[.125*s,.573,.144],[.084*s,.561,.284],[.053*s,.508,.304]],[.052,.038,.029,.018],0,j)
     ell((.133*s,.314,-.018),(.111,.211,.14),0,0)
     rope([[.135*s,.298,.041],[.167*s,.108,-.154],[.163*s,.041,-.051]],[.094,.049,.032],0,0)
     ell((.16*s,.035,.091),(.046,.035,.222),7,0)
    else:
     a=(w+.074)*s
     rope([[s*w*.59,.726,.093],[a,.609,.109],[a,.413,.168]],[w*.59,w*.49,.081],0,j)
     rope([[a,.458,.147],[a,.27,.236],[a,.103,.341]],[.081,.092,.065],0,j+1)
     ell((a,.068,.353),(.086,.066,.081),dark,j+2)
     for k in range(4):ell((a+(k-1.5)*.032,.039,.407),(.02,.038,.041),dark,j+2)
     rope([[s*w*.52,.4,-.098],[s*.164,.235,.014],[s*.157,.057,-.177]],[.131,.089,.049],0,0)
     ell((s*.157,.04,-.088),(.071,.039,.153),dark,0)
   if kang or i==34:rope([[0,.394,-.192],[0,.212,-.374],[0,.067,-.637],[.071,.052,-.893]],[.113 if kang else .032,.07 if kang else .029,.035,.008],0,0)
   t=np.linspace(0,3.7,75);a=2*pi*t/3.7;o=t*0
   m.clip('Scan',t,{2:np.c_[5*sin(a),21*sin(a),3*sin(2*a)]})
   if kang:
    t=np.linspace(0,.84,51);a=t/.84;phase=np.clip((a-.19)/.59,0,1)
    m.clip('Hop',t,{2:np.c_[6*sin(2*pi*a),a*0,a*0]})
    clip=g['animations'][-1];clip['channels'].append(dict(sampler=1,target=dict(node=1,path='translation')))
    clip['samplers'].append(dict(input=clip['samplers'][0]['input'],output=m.acc(np.c_[a*0,.26*4*phase*(1-phase),a*0]),interpolation='LINEAR'))
 elif key=='BRD_013':
  a,t=np.meshgrid(np.linspace(-.99,.99,101),np.linspace(.001,1,41));phi=a*1.11
  v=np.stack([.97*t*sin(phi),.25+t*.98*cos(phi),-.199-.38*t+.011*cos(41*phi)],2)
  surface(m,v,8,0)
  for q in np.linspace(-1.055,1.055,27):
   P=np.array([[.97*u*sin(q),.25+u*.98*cos(q),-.176-.38*u] for u in [.1,.47,.84,1]])
   cord(m,P,[.002,.004,.002],5,0)
   for r,c in [(.045,5),(.034,9),(.019,4)]:oval(m,P[-1]+[0,0,.05-r],[r,r,.009],c,0)
 else:
  parts=[q['attributes'] for q in prim];pts,jj,ww=[np.vstack([read(at[name]) for at in parts]) for name in ('POSITION','JOINTS_0','WEIGHTS_0')];tree=cKDTree(pts)
  def bind(v):
   k=tree.query(v)[1];return jj[k],ww[k]
  a,t=np.meshgrid(np.linspace(-1,1,55),np.linspace(0,1,45))
  if i==15:
   g['meshes'][0]['primitives']=[]
   v=np.stack([a*(.24+.126*t),1.466-.52*t-.087*abs(a),-.033-.11*t+.017*cos(a*28)],2)
   surface(m,v,0,bind)
   for s in [-1,1]:
    patch=np.stack([s*(.127+.079*a+.036*t),1.442-.624*t**1.46-.027*a,.136*np.tanh(t*9)+.031+.012*cos(11*a)],2)
    surface(m,patch,0,bind)
    for k in [1,-2]:cord(m,patch[::4,k],.005,1,bind)
  else:
   g['meshes'][0]['primitives']=[prim[0]]
   panel=np.stack([.143*a*(1-.33*t),.924+.332*t,.163-.041*a*a+.006*sin(a*12)],2);surface(m,panel,0,bind)
   for s in [-1,1]:
    strap=np.stack([s*(.084+.021*a+.061*sin(t*pi)),1.221+.215*sin(pi*t),.163-.29*t],2)
    surface(m,strap,0,bind);oval(m,[.085*s,1.234,.171],[.011,.011,.005],1,bind)
   cord(m,panel[27,::5]+[0,0,.005],.004,1,bind)
 g['asset']['extras']['limitations']='Revised silhouette. Requires fresh visual, movement and contact approval. No automatic selection.'
 tmp=p.with_suffix('.stage');m.save(tmp);tmp.replace(p)
 return str(p)
if __name__=='__main__':
 keys=list(json.loads(Path('Quality Reports/Review.json').read_text())['blocked'])
 paths=[adjust(k) for k in keys]
 subprocess.run(['blender','-b','-t','3','--factory-startup','--disable-autoexec','--python-exit-code','1','-P','Tools/batch_import.py','--',*paths],check=True)
 # Replace only their index rows. The ledger derives current geometry and animation metadata.
 a=Path('asset_index.json');prev=json.loads(a.read_text());a.write_text(json.dumps([r for r in prev if r['path'] not in paths],indent=1))
 try:subprocess.run([sys.executable,'Tools/ledger.py'],check=True)
 except Exception:a.write_text(json.dumps(prev,indent=1));raise
 rows=json.loads(a.read_text())
 for r in rows:
  if r['path'] in paths:
   r.update(version=3,refinement='Tools/repair_studies.py',default_selection=False,proof='Previews/Proof_'+r['id'][:3]+'.jpg')
   r['preview']=r['proof']
 a.write_text(json.dumps(rows,indent=1))
