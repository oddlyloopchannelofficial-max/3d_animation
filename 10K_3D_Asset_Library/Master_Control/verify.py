from pathlib import Path
import json,sys,subprocess,hashlib,collections
D=Path(__file__).resolve().parent
root=Path(sys.argv[1])
assets=json.loads((D/'MASTER_ASSET_INDEX.json').read_text())
checks=json.loads((D/'QUALITY_TRACKER.json').read_text())
assert len(assets)==len(checks)==len({x['id'] for x in assets})
assert len(set(x['primary_sha256'] for x in assets))==len(assets)
fingerprints=[r['geometry'] for r in checks.values() if 'geometry' in r]
assert len(set(fingerprints))==len(fingerprints)
count=0
for a in assets:
 for f in a['files']:
  p=root/a['repo']/f['path']
  assert p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'],p
  count+=1
print(count,'files',len(assets),'assets',collections.Counter(x['region'] for x in assets))
