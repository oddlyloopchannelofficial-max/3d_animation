"""Read-only remote verification. Fetch into an isolated directory, compare all checksums."""
import tempfile,subprocess,json,sys,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
assets=json.loads((D/'MASTER_ASSET_INDEX.json').read_text())
for repo in (D/'repos').read_text().split():
 url='https://github.com/oddlyloopchannelofficial-max/'+repo+'.git'
 try:
  with tempfile.TemporaryDirectory() as tmp:
   subprocess.run(['git','clone','--depth','1','--quiet',url,tmp],check=True)
   sha=subprocess.check_output(['git','-C',tmp,'rev-parse','HEAD'],text=True).strip()
   records=[x for x in assets if x['repo']==repo]
   for a in records:
    for f in a['files']:
     if hashlib.sha256((Path(tmp)/f['path']).read_bytes()).hexdigest()!=f['sha256']:raise ValueError(f['path'])
   print(repo,sha,len(records),'verified')
 except (OSError,ValueError,subprocess.CalledProcessError) as exc:print(repo,'UNVERIFIED',exc)
