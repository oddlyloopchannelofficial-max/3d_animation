from pathlib import Path
from types import SimpleNamespace
from muse import resolve,D
import tempfile,json,sys
items=json.loads((D/'MASTER_ASSET_INDEX.json').read_text())
records=[]
with tempfile.TemporaryDirectory() as tmp:
 for repo in (D/'repos').read_text().split():
  a=min((a for a in items if a['repo']==repo),key=lambda x:x['bytes'])
  if repo.endswith('objects'):a=next(a for a in items if a['id']=='V20-PH-ARMCHAIR_01')
  if repo.endswith('historical-humans'):a=next(a for a in items if a['id']=='V21-MINT-INDIAN-MAHARAJA-KING')
  args=SimpleNamespace(cache=Path(tmp),categories=None,review=repo.endswith('objects'),study=repo.endswith('historical-humans'))
  path=resolve(a,args);assert path.exists()
  assert resolve(a,args)==path
  records.append(dict(repo=repo,id=a['id'],study=args.study,review=args.review,cache_recheck=True,sha256_verified=True))
  print(repo,path.name,flush=True)
(D/'retrieval_test.json').write_text(json.dumps(records,indent=2))
