from pathlib import Path
from PIL import Image
import json,sys,base64,io
D=Path(__file__).resolve().parent
root=Path(sys.argv[1])
items=json.loads((D/'MASTER_ASSET_INDEX.json').read_text())
quality=json.loads((D/'QUALITY_TRACKER.json').read_text())
cards=[]
for a in items:
 im=Image.open(root/a['repo']/a['preview_local']).convert('RGBA')
 im.thumbnail((240,240));bg=Image.new('RGB',im.size,'#818b98');bg.paste(im,mask=im.getchannel('A'))
 buf=io.BytesIO();bg.save(buf,'JPEG',quality=83)
 cards.append(dict(id=a['id'],name=a['name'],image=base64.b64encode(buf.getvalue()).decode(),category=a['category'],region=a['region'],meta=' '.join(a['tags']),text=a.get('description',a['context']),url=a['repository_url']+'/blob/'+a['remote_commit']+'/'+a['path'],source=a['source'],lic=a['evidence'],sha=a['primary_sha256'],size=round(a['bytes']/1e6,2),batch=a['batch'],triangles=quality[a['id']].get('faces',0),commit=a['remote_commit'],study=bool(a.get('study_file')),review=bool(a.get('review_files')),files=len(a['files'])))
cards.sort(key=lambda x:(not x['study'],x['region'],x['name']))
Path(sys.argv[2]).write_text((D/'catalog.template').read_text().replace('005</b>',str(max(a['batch'] for a in items)).zfill(3)+'</b>').replace('382 review',str(len(items))+' review').replace('191 ',str(len(items)//2)+' ').replace('380 CC0',str(len(items)-2)+' CC0').replace('/*INDEX*/',json.dumps(cards).replace('<','\\u003c')))
