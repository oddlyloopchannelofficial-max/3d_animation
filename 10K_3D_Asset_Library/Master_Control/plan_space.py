"""Estimate working space on a shared filesystem using current verified receipt sizes."""
import json,shutil,sys
from pathlib import Path
D=Path(__file__).resolve().parent
def estimate(jobs,catalog,root):
 repos=(D/'repos').read_text().split()
 registry=json.loads((D/'REPOSITORY_REGISTRY.json').read_text())
 planned={}
 for n,r,c,s in jobs:
  assert r in ('Indian','International') and 1<=n<=len(repos)
  repo=repos[n-1];size=catalog[s]['glbBytes']
  if not 0<size<95000000:raise ValueError(s)
  planned[repo]=planned.get(repo,0)+size
 total=sum(planned.values())
 # Model worst case repairs and packed Git copies, plus two bare validation clones.
 clones=sum(sorted((registry[k]['tracked_bytes']+2*v for k,v in planned.items()),reverse=True)[:2])
 estimate=4*total+clones
 free=shutil.disk_usage(root).free
 return dict(planned=planned,payload=total,estimated_extra_bytes=estimate,free=free,margin=free-estimate)
if __name__=='__main__':
 jobs=[(int(n),r,c,s) for n,r,c,*items in map(str.split,Path(sys.argv[1]).read_text().splitlines()) for s in items]
 print(json.dumps(estimate(jobs,{a['slug']:a for a in json.loads(Path(sys.argv[2]).read_text())},'.'),indent=2))
