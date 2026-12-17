"""Run from 3d designs in a Git checkout. Standard Python 3 only."""
import csv,json,hashlib,subprocess,argparse,urllib.parse,urllib.request,io,zipfile,struct
from pathlib import Path
def git(*args):return subprocess.check_output(['git',*args])
def export():
 rev=git('rev-parse','HEAD').decode().strip()
 a=json.loads(git('show',rev+':3d designs/asset_index.json'))
 m={x['id']:x for x in json.loads(git('show',rev+':3d designs/asset_manifest.json'))}
 paths=set(git('ls-tree','--name-only','-rz',rev).decode().split('\0'))
 assert len(m)==len(a)==len({x['id'] for x in a})==750
 rows=[]
 for x in a:
  y=m[x['id']];p=x['path']
  assert p in paths and y['uri']==p and y['sha256']==x['sha256'],p
  url='https://raw.githubusercontent.com/oddlyloopchannelofficial-max/3d_animation/'+rev+'/3d%20designs/'+urllib.parse.quote(p)
  row={k:x.get(k,'') for k in 'id name license format size sha256 version vertices triangles materials textures resolution bones units up'.split()}
  row.update(category=y['category'],path=p,stage=y['stage'],quality=y['status'],muse=y['muse'],clips=' | '.join(x.get('clips') or []),host=y.get('host'),keywords=' '.join((x['id'].replace('_',' '),y['category'],x['name'])).lower(),revision=rev,url=url)
  rows.append(row)
 with open('Muse Integration/catalogue.csv','w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def verify(row,b):
 if len(b)!=int(row['size']) or hashlib.sha256(b).hexdigest()!=row['sha256']:raise ValueError('size or SHA-256 mismatch')
 if row['path'].endswith('.zip'):
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   if z.testzip():raise ValueError('ZIP CRC failure')
   return dict(files=z.namelist())
 magic,v,size,n=struct.unpack_from('<4sIII',b)
 if magic!=b'glTF' or v!=2 or size!=len(b):raise ValueError('GLB header')
 j=json.loads(b[20:20+n])
 return dict(meshes=len(j['meshes']),skins=len(j.get('skins',[])),materials=len(j.get('materials',[])),images=len(j.get('images',[])),clips=[a.get('name') for a in j.get('animations',[])])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--approved',action='store_true');p.add_argument('--file');p.add_argument('--download',action='store_true');p.add_argument('terms',nargs='*');o=p.parse_args()
 if o.export:export();raise SystemExit
 rows=list(csv.DictReader(open('Muse Integration/catalogue.csv',encoding='utf8')))
 hits=[r for r in rows if all(t.lower() in (r['id']+' '+r['keywords']+' '+r['clips']).lower() for t in o.terms) and (not o.approved or r['quality'] in ('APPROVED_HERO','PRODUCTION_READY'))]
 if o.file or o.download:
  if len(hits)!=1 or (o.file and o.download):p.error('Use one exact ID and either --file or --download')
  r=hits[0];b=Path(o.file).read_bytes() if o.file else urllib.request.urlopen(r['url'],timeout=60).read(int(r['size'])+1)
  print(json.dumps(verify(r,b)))
  if o.download:
   with open(Path(r['path']).name,'xb') as f:f.write(b)
 else:
  for r in hits:print(r['id'],r['quality'],r['url'])
