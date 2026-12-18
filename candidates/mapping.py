"""Reconcile the studio tree and its two indexes without assigning independent variants to master slots."""
import csv,hashlib,io,json,subprocess as sp
from pathlib import Path
pin='ac963801d637fbc084eb7298ed4af9fb3b4c68ce'
def git(*args):return sp.check_output(['git',*args])
def read(p):return git('show',pin+':3d designs/'+p)
tree={p:meta.split()[2] for meta,p in (line.split('\t') for line in git('ls-tree','-r','--full-tree',pin).decode().splitlines())}
rows=list(csv.DictReader(io.StringIO(read('Muse Integration/catalogue.csv').decode())))
manifest={r['id']:r for r in json.loads(read('asset_manifest.json'))}
assert len(rows)==len(manifest)==len(set(r['id'] for r in rows))==750
assert sum(r['format']=='GLB' for r in rows)==700
library={}
for r in rows:
 k=r['id'];m=manifest[k];path='3d designs/'+r['path'];blob=tree[path]
 assert m['uri']==r['path'],k
 state='indexes agree';actual=''
 if r['sha256']!=m['sha256']:
  state='index conflict'
  if Path('../../human_checked.json').exists():
   actual=json.load(open('../../human_checked.json'))[blob]
   state+=' / '+('manifest matches' if actual==m['sha256'] else 'CSV matches' if actual==r['sha256'] else 'neither matches')
 library[k]=dict(id=k,path=path,blob=blob,format=r['format'],quality=r['quality'],csv_sha256=r['sha256'],manifest_sha256=m['sha256'],comparison=state,actual_sha256=actual)
links=[]
for c in json.load(open('catalogue.json')):
 k=c['id']
 if k in library:
  r=library[k];assert r['path']==c['source'] and c['commit']==pin and r['csv_sha256']==c['sha256']==r['manifest_sha256']
  assert hashlib.sha256(git('cat-file','blob',r['blob'])).hexdigest()==c['sha256']
  r['actual_sha256']=c['sha256']
  targets=[k];kind='verified source'
 else:
  kind='related only'
  if k.startswith('table'):targets=['FUR_009_Farm_table','FUR_005_Worktable']
  elif k.startswith('cottage'):targets=[f'HSE_MOD_{n:03d}_Cottage' for n in range(31,36)]
  else:targets=[{'glazed_ceramic_bowl':'OBJ_011_Salad_bowl','stoneware_cup':'OBJ_047_Tea_tumbler','terracotta_water_jar':'OBJ_033_Water_matka'}[k]]
 assert set(targets)<=library.keys()
 links.append(dict(candidate=k,relationship=kind,master_ids='|'.join(targets),studio_commit=pin))
for file,items in [('master750.csv',list(library.values())),('mapping.csv',links)]:
 with open(file,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=items[0],lineterminator='\n');w.writeheader();w.writerows(items)
