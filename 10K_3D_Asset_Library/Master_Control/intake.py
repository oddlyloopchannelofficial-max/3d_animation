import json,hashlib,subprocess,sys,concurrent.futures
from pathlib import Path
D=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve();batch=int(sys.argv[2]);code=f'{batch:03d}'
if batch!=json.loads((D/'RESUME_CHECKPOINT.json').read_text())['unfinished_batch']:raise ValueError('Only the next batch may be staged')
repos=(D/'repos').read_text().split()
rev='208079d7a393d4f6efa4050d7856588e21d88efa'
def fetch(url):
 return subprocess.check_output(['curl','--fail','-sSL','--max-time','60','--retry','2',url])
assert b'CC0 1.0 Universal' in fetch(f'https://raw.githubusercontent.com/mintdotgg/free-3d-models/{rev}/README.md')
catalog={x['slug']:x for x in json.loads(fetch(f'https://raw.githubusercontent.com/mintdotgg/free-3d-models/{rev}/catalog.json'))}
def get(pair):
 n,region,context,s=pair
 x=catalog[s]
 assert x['glbUrl'].startswith('https://cdn.mint.gg/owned-artifacts/')
 p=root/repos[n-1]/'Assets'/region/(s+'.glb')
 p.parent.mkdir(exist_ok=True,parents=True)
 b=p.read_bytes() if p.exists() else fetch(x['glbUrl'])
 assert len(b)==x['glbBytes'] and b[:4]==b'glTF' and int.from_bytes(b[8:12],'little')==len(b)
 h=hashlib.sha256(b).hexdigest()
 if not p.exists():p.write_bytes(b)
 return dict(id='V24-MINT-'+s.upper(),name=x['name'],repo=repos[n-1],path=str(p.relative_to(root/repos[n-1])),bytes=len(b),sha256=h,region=region,context=context.replace('-',' ')+' | intended scene, accuracy unverified',batch=batch,source=x['url'],download=x['glbUrl'],description=x['description'],license='CC0-1.0',creator='Mint AI 3D Modeler (provider reported)',evidence=f'https://github.com/mintdotgg/free-3d-models/blob/{rev}/README.md#license')
jobs=[(int(n),r,c,s) for n,r,c,*items in map(str.split,(D/(code+'.txt')).read_text().splitlines()) for s in items]
assert len(set(s for _,_,_,s in jobs))==len(jobs) and len(jobs)>0
assert sum(r=='Indian' for _,r,_,_ in jobs)*2==len(jobs)
used={a['source'] for a in json.loads((D/'MASTER_ASSET_INDEX.json').read_text()) if a['batch']!=batch}
print('New selections',len(jobs),'source overlap or missing',[s for _,_,_,s in jobs if not s in catalog or catalog[s]['url'] in used],flush=True)
assert all(catalog[s]['url'] not in used for _,_,_,s in jobs)
from plan_space import estimate
root.mkdir(parents=True,exist_ok=True)
plan=estimate(jobs,catalog,root)
print('Storage estimate',plan,flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 results=[]
 for j,f in [(j,pool.submit(get,j)) for j in jobs]:
  try:results.append(f.result())
  except Exception as e: print(j,repr(e))
print(len(results),len(set(x['sha256'] for x in results)))
(root/(code+'.json')).write_text(json.dumps(results,indent=2))
if len(results)!=len(jobs):raise SystemExit('Incomplete downloads. Rerun before staging.')
