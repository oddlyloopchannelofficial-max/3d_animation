"""Recover a clean, pinned workspace without modifying existing clones."""
import sys,subprocess,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
base=Path(sys.argv[1]);base.mkdir(exist_ok=True,parents=True)
for repo,info in json.loads((D/'REPOSITORY_REGISTRY.json').read_text()).items():
 dst=base/repo
 url='https://github.com/oddlyloopchannelofficial-max/'+repo+'.git'
 if not dst.exists():subprocess.run(['git','clone',url,str(dst)],check=True)
 def git(*args):return subprocess.check_output(['git','-C',str(dst),*args],text=True).strip()
 assert git('remote','get-url','origin')==url and git('rev-parse','HEAD')==info['remote_commit'],repo
 manifest=dst/'checksums.json'
 assert hashlib.sha256(manifest.read_bytes()).hexdigest()==info['sha256_manifest']
 for f in json.loads(manifest.read_text()):
  assert hashlib.sha256((dst/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
 print(repo,'verified')
