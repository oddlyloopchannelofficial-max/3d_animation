"""Offline review-only search and verified retrieval; does not approve Muse runtime."""
import argparse, base64, csv, gzip, hashlib, io, json, pathlib, re, subprocess
ROOT=pathlib.Path(__file__).resolve().parent
OWNER='oddlyloopchannelofficial-max'
REPOS={'muse-3d-'+x for x in ('historical-humans','modern-humans','clothing','animals','birds-aquatic','architecture','environments','vehicles-machinery','objects','materials')}
def load(n):return json.loads((ROOT/n).read_text())
def tokens(s):return set(re.findall(r'[\w]+',str(s).lower()))-{'a','the','in','of','with','for','and','model','find','asset'}
def search(query,category=None,region=None,license=None,limit=10,commercial=False):
 q=tokens(query);res=[]
 for i,r in load('search_index.json').items():
  if commercial and r.get('commercial_eligibility_status')!='VERIFIED_COMMERCIAL_AND_REDISTRIBUTABLE':continue
  if category and r['category']!=category or region and r['region']!=region or license and r['license']!=license:continue
  fields=[(r['title'],8),(r['keywords'],5),(r['synonyms'],4),(r['description'],3),(r['category'],2),(r['region'],2),(r['style'],2),(r['colors'],2),(r['materials'],2),(r['period'],2),(r['scene'],1),(r['regional_names'],2),(r['format'],1),(r['license'],1)]
  if r.get('rigged') is True:fields.append(('rigged skeleton skinned',4))
  if isinstance(r.get('animations'),int) and r['animations']>0:fields.append(('animated animation',4))
  matched=set();score=0
  for v,w in fields:
   hit=q&tokens(v);matched|=hit;score+=w*len(hit)
  if query.lower().strip()==r['title'].lower():score+=100
  if query.lower().strip() in r['title'].lower():score+=10
  if q and not matched:continue
  score+=20*len(matched)/max(1,len(q))
  res.append((score,len(matched),i,r))
 return [{'asset_id':i,'score':round(s,2),'matched_terms':m,'title':r['title'],'category':r['category'],'region':r['region'],'license':r['license'],'format':r['format'],'metadata_record':r['record'],'selectable':False,'commercial_eligibility_status':r.get('commercial_eligibility_status','PENDING_LICENSE_REVIEW'),'license_evidence_path':r.get('license_evidence_path'),'attribution_required':r.get('attribution_required')} for s,m,i,r in sorted(res,key=lambda t:(-t[0],-t[1],t[2]))[:limit]]
def record(asset_id):
 e=load('asset_retrieval_index.json')[asset_id];loc=e['record'];p=ROOT/loc['path']
 with p.open() as f:
  for n,line in enumerate(f,1):
   if n==loc['line']:
    r=json.loads(line);assert r['asset_id']==asset_id;return r
 raise ValueError('No canonical record')
def verify(b,sha,size):
 if len(b)!=size or hashlib.sha256(b).hexdigest()!=sha:raise ValueError('Integrity mismatch')
def safe_path(relative):
 p=pathlib.PurePosixPath(relative)
 if p.is_absolute() or '..' in p.parts or not p.parts:raise ValueError('Unsafe path')
 return p
def retrieve(asset_id,cache,local_categories=None):
 e=load('asset_retrieval_index.json')[asset_id];repo=e['repository'];rev=e['revision']
 if repo not in REPOS or not re.fullmatch('[a-f0-9]{40}',rev):raise ValueError('Unexpected repository or revision')
 root=(pathlib.Path(cache)/repo).resolve();root.mkdir(parents=True,exist_ok=True)
 if not local_categories:
  logged=subprocess.check_output(['gh','api','user','--jq','.login'],text=True,timeout=45).strip()
  if logged!=OWNER:raise ValueError('Use only the authorized 3D MODEL GitHub account')
 def blob(p):
  rel=safe_path(p['path']);h=p['git_blob']
  if not re.fullmatch('[a-f0-9]{40}',h):raise ValueError('Invalid blob')
  if local_categories:
   path=(pathlib.Path(local_categories)/repo/rel).resolve();localroot=(pathlib.Path(local_categories)/repo).resolve()
   if localroot not in path.parents:raise ValueError('Unsafe local path')
   raw=path.read_bytes()
  else:
   # Git blob is content-addressed and was pinned in the original manifest.
   resp=json.loads(subprocess.check_output(['gh','api',f'repos/{OWNER}/{repo}/git/blobs/{h}'],timeout=90))
   if resp['sha']!=h or resp['encoding']!='base64':raise ValueError('Blob response mismatch')
   raw=base64.b64decode(resp['content'])
  verify(raw,p['sha256'],p['bytes']);return raw
 outputs=[]
 for f in e['files']:
  rel=safe_path(f['path']);dest=(root/rel).resolve()
  if root not in dest.parents:raise ValueError('Unsafe cache path')
  if dest.exists():raw=dest.read_bytes();verify(raw,f['sha256'],f['bytes'])
  else:
   if 'package'in f:
    pkg=f['package'];parts=pkg.get('parts') or [pkg]
    if pkg.get('parts') and any(p['path']!=pkg['path']+f'.part{i:03}' for i,p in enumerate(parts)):raise ValueError('Invalid multipart order')
    compressed=b''.join(blob(p) for p in parts);verify(compressed,pkg['sha256'],pkg['bytes'])
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:raw=stream.read(f['bytes']+1)
   else:raw=blob(f)
   verify(raw,f['sha256'],f['bytes']);dest.parent.mkdir(parents=True,exist_ok=True)
   with dest.open('xb') as out:out.write(raw)
  outputs.append(str(dest))
 if e['attribution_required']:
  notice=e['notice']
  if not notice or notice=='UNKNOWN':raise ValueError('Required attribution unresolved')
  dest=(root/safe_path(e['primary_path'])).with_suffix(pathlib.Path(e['primary_path']).suffix+'.LICENSE.txt')
  if dest.exists() and dest.read_text()!=notice:raise ValueError('Attribution file mismatch')
  if not dest.exists():dest.write_text(notice)
 return {'asset_id':asset_id,'revision':rev,'verified_files':outputs,'selectable':False,'runtime_compatibility':'PENDING_VALIDATION'}
def main():
 p=argparse.ArgumentParser();p.add_argument('query',nargs='?',default='');p.add_argument('--id');p.add_argument('--retrieve',action='store_true');p.add_argument('--cache',default='muse-cache');p.add_argument('--local-categories');p.add_argument('--category');p.add_argument('--region');p.add_argument('--license');p.add_argument('--limit',type=int,default=10);p.add_argument('--approved',action='store_true');p.add_argument('--commercial',action='store_true');args=p.parse_args()
 if args.approved:result=[] # no connected Muse approval, no false production selection
 elif args.id:result=retrieve(args.id,args.cache,args.local_categories) if args.retrieve else record(args.id)
 else:result=search(args.query,args.category,args.region,args.license,args.limit,args.commercial)
 print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
