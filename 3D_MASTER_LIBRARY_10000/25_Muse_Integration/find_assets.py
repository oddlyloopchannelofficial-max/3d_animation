#!/usr/bin/env python3
"""Offline asset lookup plus opt-in hash-verified retrieval. Does not train Muse."""
import argparse, hashlib, json, pathlib, re, urllib.request, tempfile, os
ROOT=pathlib.Path(__file__).resolve().parents[1]
INDEX=ROOT/'asset_index.json'
SYNONYMS={'veshti':['dhoti'],'dhoti':['veshti'],'sari':['saree'],'saree':['sari'],'rickshaw':['auto'],'farmer':['farm','agriculture'],'village':['rural'],'bus':['transport'],'walking':['walk'],'swimming':['swim'],'pbr':['material','texture'],'hdr':['hdri'],'temple':['mandir'],'tamil':['south','madurai','brihadeeswara','tamil'],'human':['people','character']}
HOSTS={'cdn.mint.gg','dl.polyhaven.org','raw.githubusercontent.com'}
def tokens(x):return set(re.findall(r'[a-z0-9]+',x.lower()))
def search(rows,q,origin=None,category=None,region=None,animation=None,include_pending=False):
 terms=tokens(q);expanded=set(terms)
 for t in terms:expanded.update(SYNONYMS.get(t,[]))
 result=[]
 for a in rows:
  if not include_pending and not a.get('production_ready'):continue
  if origin and a['classification'].lower()!=origin.lower():continue
  if category and category.lower() not in a['category'].lower():continue
  if region and region.lower() not in (a.get('region','')+' '+a.get('description','')+' '+a['asset_name']).lower():continue
  if animation and not any(animation.lower() in c.lower() for c in a['animation_information']['clips']):continue
  h=tokens(a['asset_name']+' '+a['category']+' '+a['classification']+' '+a.get('description','')+' '+' '.join(a['animation_information']['clips']))
  sc=len(h&expanded)+3*len(tokens(a['asset_name'])&terms)
  if terms and sc==0:continue
  result.append((sc,a))
 return [a for _,a in sorted(result,key=lambda x:(-x[0],x[1]['asset_id']))]
def safe_path(relative):
 p=(ROOT/relative).resolve()
 if not p.is_relative_to(ROOT.resolve()):raise ValueError('Path outside master directory')
 return p
def payloads(a):
 if a.get('files'):return [(x['path'],x['sha256'],x['url']) for x in a['files']]
 return [(a['storage_path'],a['sha256'],a.get('download_url'))]
def verify(a):
 rows=[]
 for rel,sha,url in payloads(a):
  p=safe_path(rel);actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
  rows.append({'path':rel,'status':'PASS' if actual==sha else 'MISSING' if actual is None else 'HASH_MISMATCH'})
 return rows
def retrieve(a):
 if not(a.get('commercial_use') and a.get('modification') and a.get('redistribution')):raise ValueError('Record lacks permissions')
 for rel,sha,url in payloads(a):
  p=safe_path(rel)
  if p.exists():
   if hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise ValueError('Existing bytes fail hash: '+rel)
   continue
  from urllib.parse import urlparse
  u=urlparse(url or '')
  if u.scheme!='https' or u.hostname not in HOSTS:raise ValueError('Unapproved download host')
  req=urllib.request.Request(url,headers={'User-Agent':'MuseMasterLibraryV20/1.0 (hash-pinned retrieval; Powered by Poly Haven)'})
  with urllib.request.urlopen(req,timeout=60) as r:
   if urlparse(r.geturl()).hostname not in HOSTS:raise ValueError('Unexpected redirect host')
   data=r.read(100*1024*1024+1)
  if len(data)>100*1024*1024 or hashlib.sha256(data).hexdigest()!=sha:raise ValueError('Downloaded bytes differ from pinned hash: '+rel)
  p.parent.mkdir(parents=True,exist_ok=True)
  with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:f.write(data);tmp=pathlib.Path(f.name)
  os.replace(tmp,p)
 return verify(a)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('query',nargs='?',default='');p.add_argument('--origin',choices=['Indian','International']);p.add_argument('--category');p.add_argument('--region');p.add_argument('--animation');p.add_argument('--include-pending',action='store_true');p.add_argument('--limit',type=int,default=10);p.add_argument('--verify-id');p.add_argument('--retrieve-id');args=p.parse_args()
 rows=json.loads(INDEX.read_text());
 if args.verify_id or args.retrieve_id:
  ident=args.verify_id or args.retrieve_id; a=next((x for x in rows if x['asset_id']==ident),None)
  if a is None:raise SystemExit('Unknown asset ID')
  if args.retrieve_id and not a['production_ready'] and not args.include_pending:raise SystemExit('Unapproved asset: pass --include-pending for explicit offline trial retrieval')
  result=retrieve(a) if args.retrieve_id else verify(a);print(json.dumps(result,indent=2));raise SystemExit(0 if all(x['status']=='PASS' for x in result) else 2)
 found=search(rows,args.query,args.origin,args.category,args.region,args.animation,args.include_pending)
 print(json.dumps([dict(asset_id=a['asset_id'],name=a['asset_name'],category=a['category'],classification=a['classification'],status=a['validation_status'],production_ready=a['production_ready'],rigged=a['rig_information']['armatures']>0,storage_path=a['normalized_file_path'],description=a['description']) for a in found[:max(0,args.limit)]],indent=2))
if __name__=='__main__':main()
