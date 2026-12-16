"""Build exactly the next up-to-ten catalogue entries. Never replace an existing GLB."""
from studio import *
import sys,subprocess
entries=list(CAT)[int(sys.argv[1]):int(sys.argv[1])+10]
paths=[]
for k in entries:
 p=target(k)
 if not p.exists():
  if k.startswith('CLO'):
   from tailor import tailor
   tailor(k)
  if k.startswith('BRD'):
   from aviary import fly
   fly(k)
  if k.startswith('ANM'):
   from fauna import animal
   animal(k)
 paths.append(str(p))
subprocess.run(['blender','-b','-t','3','--factory-startup','--disable-autoexec','--python-exit-code','1','-P','Tools/batch_import.py','--',*paths],check=True,stdout=sys.stderr)
subprocess.run([sys.executable,'Tools/ledger.py'],check=True,stdout=sys.stderr)
print(json.dumps(paths))
