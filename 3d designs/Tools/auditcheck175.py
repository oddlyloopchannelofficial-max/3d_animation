"""Run in master directory. Verify bytes for the indexed primaries present locally."""
from pathlib import Path
import hashlib,json
rows=json.loads(Path('asset_index.json').read_text())
found={};missing=[];failed=[]
for x in rows:
 path=Path(x['path'])
 if not path.resolve().is_relative_to(Path.cwd().resolve()):raise ValueError(path)
 if not path.is_file():missing.append(x['id']);continue
 h=hashlib.sha256(path.read_bytes()).hexdigest()
 if h==x['sha256']:found[x['id']]=h
 else:failed.append(x['id'])
print(json.dumps(dict(verified=found,missing=missing,failed=failed),indent=2))
if failed:raise SystemExit(1)
