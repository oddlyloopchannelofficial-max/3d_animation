import json,hashlib,subprocess,sys,concurrent.futures
from pathlib import Path
D=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
repos=(D/'repos').read_text().split()
rev='208079d7a393d4f6efa4050d7856588e21d88efa'
def fetch(url):
 return subprocess.check_output(['curl','--fail','-sSL','--max-time','60','--retry','2',url])
catalog={x['slug']:x for x in json.loads(fetch(f'https://raw.githubusercontent.com/mintdotgg/free-3d-models/{rev}/catalog.json'))}
def get(pair):
 n,s=pair
 x=catalog[s]
 assert x['glbUrl'].startswith('https://cdn.mint.gg/owned-artifacts/')
 p=root/repos[n-1]/'Assets'/'International'/(s+'.glb')
 p.parent.mkdir(exist_ok=True,parents=True)
 b=p.read_bytes() if p.exists() else fetch(x['glbUrl'])
 assert len(b)==x['glbBytes'] and b[:4]==b'glTF' and int.from_bytes(b[8:12],'little')==len(b)
 h=hashlib.sha256(b).hexdigest()
 if not p.exists():p.write_bytes(b)
 return dict(id='V24-MINT-'+s.upper(),name=x['name'],repo=repos[n-1],path=str(p.relative_to(root/repos[n-1])),bytes=len(b),sha256=h,region='International',context='International scene collection, no origin inferred',source=x['url'],download=x['glbUrl'],description=x['description'],license='CC0-1.0',creator='Mint AI 3D Modeler (provider reported)',evidence=f'https://github.com/mintdotgg/free-3d-models/blob/{rev}/README.md#license')
jobs=[(int(n),s) for n,*items in map(str.split,(D/'003.txt').read_text().splitlines()) for s in items]
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 results=[]
 for j,f in [(j,pool.submit(get,j)) for j in jobs]:
  try:results.append(f.result())
  except Exception as e: print(j,repr(e))
print(len(results),len(set(x['sha256'] for x in results)))
(root/'003.json').write_text(json.dumps(results,indent=2))
if len(results)!=len(jobs):raise SystemExit('Incomplete downloads. Rerun before staging.')
if (D/'MASTER_ASSET_INDEX.json').exists():
 expected={x['id']:x['primary_sha256'] for x in json.loads((D/'MASTER_ASSET_INDEX.json').read_text()) if x['batch']==3}
 if expected!={x['id']:x['sha256'] for x in results}:raise SystemExit('Stop: source hashes differ from checkpoint.')
