"""Create deterministic trial packs in metal/ next to copies of the original MAT_NNN.zip files."""
from pathlib import Path
import zipfile,json,io
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
dest=Path('metal');dest.mkdir(exist_ok=True)
for num,color,rough,grain in [(28,[.56,.58,.60],.34,(.65,20)),(29,[.84,.86,.88],.24,(12,.5)),(30,[.94,.51,.33],.23,(.7,4)),(31,[.46,.44,.43],.55,(1.6,1.6)),(48,[.66,.41,.20],.39,(2,3))]:
 name='MAT_%03d'%num
 with zipfile.ZipFile(name+'.zip') as z:meta=json.loads(z.read('surface.json'))
 rng=np.random.default_rng(17000+num)
 def noise(s):
  f=gaussian_filter(rng.normal(size=(511,511)),s,mode='wrap')
  return np.clip(f/f.std(),-3,3)
 broad=noise(21);fine=noise(grain);dust=noise(.55)
 pit=np.clip(-noise(1.4)-1.6,0,1) if num==31 else 0
 tarnish=np.clip(.6*broad+.32*noise(5)-.4,0,1) if num==48 else 0
 h=.023*fine+.009*dust-.14*pit+.04*tarnish
 dx,dy=[(np.roll(h,-1,k)-np.roll(h,1,k))*.5 for k in (1,0)]
 normal=np.stack([-dx,dy,np.ones_like(h)],2)
 normal=normal/np.linalg.norm(normal,axis=2,keepdims=True)*.5+.5
 base=np.array(color)*(1+.014*fine+.024*broad-.14*pit-.27*tarnish)[...,None]
 srgb=1.055*np.clip(base,0,1)**(1/2.4)-.055
 R=rough+.043*fine+.012*dust+.022*broad+.13*pit+.14*tarnish
 orm=np.stack([np.ones_like(h)-.25*pit,R,np.ones_like(h)],2)
 meta['muse_fallback']={'metallic':1,'roughness':round(float(R.mean()),4)}
 with zipfile.ZipFile(dest/(name+'.zip'),'w') as z:
  for file,arr in [('BaseColor',srgb),('Normal',normal),('ORM',orm)]:
   raw=np.rint(np.clip(np.pad(arr,((0,1),(0,1),(0,0)),mode='wrap'),0,1)*255).astype('uint8')
   assert np.array_equal(raw[0],raw[-1]) and np.array_equal(raw[:,0],raw[:,-1])
   buf=io.BytesIO();Image.fromarray(raw).save(buf,format='PNG')
   z.writestr(zipfile.ZipInfo(file+'.png'),buf.getvalue())
  z.writestr(zipfile.ZipInfo('surface.json'),json.dumps(meta))
