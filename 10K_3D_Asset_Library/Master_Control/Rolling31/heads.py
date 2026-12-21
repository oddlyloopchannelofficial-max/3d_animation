import concurrent.futures,glob,json,subprocess
s=json.load(open(glob.glob('central/10*/resume_checkpoint.json')[0]))
def head(n):
 a=subprocess.check_output(['git','ls-remote','https://github.com/oddlyloopchannelofficial-max/'+n+'.git','refs/heads/main']).decode().split()[0]
 print(n,a==s['commits'][n],a[:8])
list(concurrent.futures.ThreadPoolExecutor(5).map(head,s['commits']))
