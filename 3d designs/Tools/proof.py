"""Studio proofs from GLB rest positions. Compile proof.cpp as a shared library in /tmp."""
import numpy as np,json,struct,ctypes as ct,sys,io
from PIL import Image,ImageDraw
from pathlib import Path
draw=ct.CDLL('/tmp/proof.so').draw
def ptr(a):return ct.c_void_p(a.ctypes.data)
def render(p,S=256,yaw=None,clay=False,zoom=1):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);data=b[28+n:]
 def view(i):
  v=g['bufferViews'][i];return data[v['byteOffset']:v['byteOffset']+v['byteLength']]
 def read(j):
  a=g['accessors'][j];return np.frombuffer(view(a['bufferView']),{5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]).reshape(a['count'],-1)
 angle=.99 if p.stem[:3] in ['ANM','VEH'] else .19 if p.stem[:3] in ['CLO','HUM'] else .58
 tilt=.62 if p.stem[:3] in ['BRD','TER'] else .24
 from scipy.spatial.transform import Rotation
 if yaw is not None:angle=yaw
 R=Rotation.from_euler('yx',[angle,tilt]).as_matrix().T
 parts=g['meshes'][0]['primitives'];vs=[read(q['attributes']['POSITION'])@R for q in parts]
 P=np.vstack(vs);mid=(P.max(0)+P.min(0))/2;scale=S*.88/np.ptp(P[:,:2],0).max()
 if zoom!=1:
  if p.stem.startswith("HUM"):mid[1]=P[:,1].max()-.094*np.ptp(P[:,1])
  scale*=zoom
 image=np.full((S,S,3),[221,228,231],dtype=np.uint8);z=np.full((S,S),-1e8,np.float32);cache={}
 for q,v in zip(parts,vs):
  a=q['attributes'];P=(v-mid)*[scale,-scale,scale]+[S/2,S/2,0];N=read(a['NORMAL'])@R
  V=np.ascontiguousarray(np.c_[P,read(a['TEXCOORD_0']),.56+.58*np.maximum(0,N@[-.48,.72,.49])+.11*abs(N[:,1])],dtype=np.float32)
  idx=read(q['indices']).astype(np.int32)
  k=q['material']
  if k not in cache:
   mat=g['materials'][k]['pbrMetallicRoughness'];tex=np.ones((1,1,3))*255
   if 'baseColorTexture' in mat:
    j=g['textures'][mat['baseColorTexture']['index']]['source'];tex=np.asarray(Image.open(io.BytesIO(view(g['images'][j]['bufferView']))).convert('RGB'))
   cache[k]=np.ascontiguousarray(tex*np.power(mat.get('baseColorFactor',[1,1,1,1])[:3],1/2.2),dtype=np.uint8)
  tex=np.full((1,1,3),[193,184,170],np.uint8) if clay else cache[k];draw(S,S,ptr(image),ptr(z),ptr(V),ptr(idx),idx.size//3,ptr(tex),tex.shape[1],tex.shape[0])
 return Image.fromarray(image)
if __name__=='__main__':
 for group in sys.argv[1:]:
  paths=sorted(Path('.').rglob(group+'_*.glb'));im=Image.new('RGB',(1600,177*((len(paths)+9)//10)),'white');d=ImageDraw.Draw(im)
  for j,p in enumerate(paths):
   x=j%10*160;y=j//10*177;im.paste(render(p,320).resize((158,158)),(x,y));d.text((x+4,y+159),p.stem[:25],fill='#223845')
  im.save('Previews/Proof_'+group+'.jpg',quality=90)
