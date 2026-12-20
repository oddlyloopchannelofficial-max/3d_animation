"""Rank review pairs by low-frequency luminance hash. Never reject automatically."""
from PIL import Image,ImageDraw
from pathlib import Path
import json,sys,numpy as np,itertools
D=Path(__file__).resolve().parent;lib=Path(sys.argv[1])
items=json.loads((D/'MASTER_ASSET_INDEX.json').read_text())
def thumb(a):
 im=Image.open(lib/a['preview']).convert('RGBA')
 bg=Image.new('RGBA',im.size,'#838383');bg.alpha_composite(im);return bg.convert('RGB')
basis=np.cos(np.pi*(np.arange(32)+.5)*np.arange(8)[:,None]/32)
def phash(x):
 a=np.asarray(thumb(x).convert('L').resize((32,32),Image.Resampling.LANCZOS),float)
 d=(basis@a@basis.T).flatten()[1:]
 return int(''.join('1' if b else '0' for b in d>np.median(d)),2)
h=list(map(phash,items))
pairs=sorted(((h[i]^h[j]).bit_count(),i,j) for i,j in itertools.combinations(range(len(items)),2))
sheet=Image.new('RGB',(900,720),'#18242d');draw=ImageDraw.Draw(sheet)
for k,(dist,i,j) in enumerate(pairs[:12]):
 x=(k%3)*300;y=(k//3)*180
 for t,id in enumerate((i,j)):
  sheet.paste(thumb(items[id]).resize((140,140)),(x+5+t*145,y+5))
  draw.text((x+5+t*145,y+150),items[id]['name'][:22],fill='#ffffff')
sheet.save(D/'Similarity.jpg',quality=93)
(D/'visual_pairs.json').write_text(json.dumps(dict(comparisons=len(pairs),method='63-bit DCT on single diagnostic previews. Different backgrounds and camera angles may hide matches.',nearest=[[d,items[i]['id'],items[j]['id']] for d,i,j in pairs[:30]]),indent=2))
print(len(pairs),pairs[:5])
