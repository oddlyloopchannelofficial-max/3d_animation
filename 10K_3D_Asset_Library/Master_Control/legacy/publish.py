"""Check category destinations. With --push, initialize verified empty private remotes only."""
from pathlib import Path
import json,sys,subprocess
D=Path(__file__).resolve().parent
owner='oddlyloopchannelofficial-max'
cats=Path(sys.argv[1]).resolve()
subprocess.run([sys.executable,str(D/'verify.py'),str(cats)],check=True)
def run(*args):return subprocess.check_output(args,text=True).strip()
assert run('gh','api','user','--jq','.login')==owner
reg=json.loads((D/'REPOSITORY_REGISTRY.json').read_text())
for name,item in reg.items():
 p=cats/name;full=owner+'/'+name;url='https://github.com/'+full+'.git'
 try:
  info=json.loads(run('gh','api','repos/'+full))
  if info['full_name']!=full or not info['private'] or not info['permissions']['push'] or info['archived']:raise ValueError('Need a writable private repository')
  if run('git','ls-remote',url):raise ValueError('Nonempty destination. Inspect before continuing.')
  def git(*args):return run('git','-C',str(p),*args)
  if git('status','--porcelain') or git('rev-parse','HEAD')!=item['local_commit']:raise ValueError('Local state changed')
  if item['bytes']>=3000000000:raise ValueError('Review storage warning')
  if '--push' in sys.argv:
   subprocess.run(['git','-C',str(p),'push',url,'HEAD:refs/heads/main'],check=True)
   assert run('git','ls-remote',url,'refs/heads/main').split()[0]==item['local_commit']
   print(name,'commit verified. Run remote_check.py for payload verification')
  else:print(name,'ready')
 except (ValueError,subprocess.CalledProcessError) as e:print(name,'skipped',e)
