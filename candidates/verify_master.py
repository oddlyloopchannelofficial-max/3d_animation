"""Optional independent comparison for master rows whose indexes disagree."""
import hashlib,json,subprocess,csv
from pathlib import Path
ids=[r['blob'] for r in csv.DictReader(open('master750.csv')) if r['csv_sha256']!=r['manifest_sha256']]
checked={}
for sha in ids:
 b=subprocess.check_output(['git','cat-file','blob',sha])
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==sha
 checked[sha]=hashlib.sha256(b).hexdigest()
Path('conflicts_checked.json').write_text(json.dumps(checked,indent=2))
