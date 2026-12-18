"""Publish only decisions bound to the exact reviewed bytes in decisions.json."""
from pathlib import Path
import hashlib,json
rows=json.load(open('catalogue.json'))
decisions=json.load(open('decisions.json'))
assert set(decisions)=={r['id'] for r in rows}
for row in rows:
 k=row['id'];decision=decisions[k]
 digest=hashlib.sha256(Path(row['glb']).read_bytes()).hexdigest()
 assert digest==row['glb_sha256']==decision['sha256']
 audit=json.load(open(k+'/topology.json'))
 imported=json.load(open(k+'/import.json'))
 assert audit['sha256']==digest==imported['sha256']
 assert all(audit[q]==0 for q in ['boundaries','oversubscribed','winding','degenerate','inverted_or_flat'])
 report=json.load(open(row['validation']))
 assert not (report['issues']['numWarnings'] or report['issues']['numErrors'])
 assert imported['triangles']==audit['triangles']==report['info']['totalTriangleCount']
 row.update(status=decision['status'],review=decision['review'],topology=k+'/topology.json',roundtrip=k+'/import.json')
Path('catalogue.json').write_text(json.dumps(rows,indent=2))
