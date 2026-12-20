from PIL import Image
from pathlib import Path
import json,sys
n=sys.argv[1];a=json.load(open('intake/'+n+'.json'));out=Image.new('RGB',(1000,1120))
for i,x in enumerate(a):
 p=Image.open('control/Previews/'+x['id']+'.jpg')
 out.paste(p.resize((100,112)),(100*(i%10),112*(i//10)))
out.save('control/Batch-'+n+'.jpg',quality=90)
