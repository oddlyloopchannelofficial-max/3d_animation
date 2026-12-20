from pathlib import Path
from PIL import Image,ImageDraw
import json
stats={}
for group in range(2):
 im=Image.new('RGB',(1250,735),'#111822');draw=ImageDraw.Draw(im)
 for k in range(25):
  stem='MAT_%03d'%(group*25+k+1)
  path=Path(stem)
  st=stats[stem]=json.loads(path.with_suffix('.json').read_text())
  x=k%5*250;y=k//5*147
  im.paste(Image.open(str(path)+'.jpg').resize((246,123)),(x,y))
  draw.text((x+6,y+126),stem,fill='white')
 im.save('surface163_'+str(group)+'.jpg',quality=94)
Path('surface163.json').write_text(json.dumps(stats,indent=2))
