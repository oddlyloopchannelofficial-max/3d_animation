import sys,subprocess,json,hashlib
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
for tag,r in json.loads(Path(__file__).with_name('Met.json').read_text()).items():
 assert r['isPublicDomain']
 for suffix,url in [('',r['primaryImage']),('b',r['additionalImages'][0])]:
  assert url.startswith('https://images.metmuseum.org/')
  p=out/(tag+suffix+'.jpg')
  b=p.read_bytes() if p.exists() else subprocess.check_output(['curl','--retry','2','--max-time','60','-fsSL',url])
  assert hashlib.sha256(b).hexdigest()==r['inputs'][suffix]
  if not p.exists():p.write_bytes(b)
