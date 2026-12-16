"""Render ten-row multi-angle proof sheets in index order from the staged V9 directory."""
from proof import *
from PIL import ImageFont
for start in range(0,700,10):
 root=Path('../V9')
 sheet=Image.new('RGB',(1212,1712),'#112233')
 d=ImageDraw.Draw(sheet)
 for k,title in enumerate(['Clay 3/4','Front','Side','Rear','Colour 3/4','Detail']):
  d.text((144+k*178,18),title,fill='#f8e8ce',font=ImageFont.load_default(16))
 for j,row in enumerate(json.loads((root/f'{start}.json').read_text())):
  p=root/row['path'];y=j*166+49
  d.text((9,y+49),p.stem[:11],fill='#91e8cf',font=ImageFont.load_default(14))
  d.text((9,y+77),p.stem[11:25],fill='white')
  for k,angle in enumerate([.68,0,1.570796,3.14159,.68,.29]):
   tile=render(p,290,angle,k==0,(4.85 if p.stem.startswith('HUM') else 2.23) if k==5 else 1)
   sheet.paste(tile.resize((162,162),Image.Resampling.LANCZOS),(143+k*178,y))
 sheet.save(f'Previews/V9_sheet_{start//10+1:02}.jpg',quality=86,optimize=True)
 print(start,flush=True)
