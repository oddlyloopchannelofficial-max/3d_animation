import json,hashlib,sys
from pathlib import Path
D=Path(__file__).resolve().parent
root=Path(sys.argv[1])
baseline=json.loads((D/'QUALITY_TRACKER.json').read_text())
edits={x['id']:x for x in json.loads((D/'edits.json').read_text())}
results={x['id']:x for x in map(json.loads,(root/'reimport.jsonl').read_text().splitlines())}
assert results.keys()==edits.keys()
for key,e in edits.items():
 for f in e['files']:
  p=root/e['repo']/f['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
 x=results[key];old=baseline[key]
 assert old['faces']==x['faces']+e['removed'] and not x['small_faces']
 assert all(x[k]==old[k] for k in ('bounds','materials','images','uv'))
print(len(results),'review meshes verified')
