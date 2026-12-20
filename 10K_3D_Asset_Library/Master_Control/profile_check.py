from pathlib import Path
import json,sys,hashlib
D=Path(__file__).resolve().parent;out=Path(sys.argv[1]);src=json.loads((D/'QUALITY_TRACKER.json').read_text())
profiles=json.loads((D/'compact.json').read_text());checks={x['id']:x for x in map(json.loads,(D/'compact.jsonl').read_text().splitlines())}
expected={a['id'] for a in json.loads((D/'MASTER_ASSET_INDEX.json').read_text()) if a['category'] in ('architecture','environments') and a['path'].endswith('.glb')}
assert len(checks)==len(profiles) and set(checks)=={r['id'] for r in profiles}==expected
totals={}
for a in profiles:
 q=checks[a['id']];old=src[a['id']]
 assert all(old[k]==q[k] for k in ['geometry','faces','vertices','bounds','uv','materials'])
 assert len(old['images'])==len(q['images']) and all(min(i)>0 for i in q['images'])
 assert hashlib.sha256((out/a['repo']/a['path']).read_bytes()).hexdigest()==a['sha256']
 t=totals.setdefault(a['repo'],dict(count=0,original=0,delivery=0));t['count']+=1;t['original']+=a['original'];t['delivery']+=a['bytes']
for r,t in totals.items():
 reg=json.loads((D/'REPOSITORY_REGISTRY.json').read_text())[r];t['reduction_pct']=round(100*(1-t['delivery']/t['original']),2)
 t['projected_delivery_gb']=round((reg['bytes']-t['original']+t['delivery'])*reg['target']/reg['count']/1e9,3)
print(totals);(D/'DELIVERY.json').write_text(json.dumps(totals,indent=2))
