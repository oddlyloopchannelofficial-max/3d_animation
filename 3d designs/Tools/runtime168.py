"""From 3d designs run python Tools/runtime168.py --audit. No file mutations."""
import argparse,json,hashlib,re
from pathlib import Path
from collections import Counter
def checked(rows,manifest):
 def keyed(xs):
  if len(xs)!=750 or len(set(x['id'] for x in xs))!=750:raise ValueError('inventory IDs')
  return {x['id']:x for x in xs}
 a,b=keyed(rows),keyed(manifest)
 if a.keys()!=b.keys():raise ValueError('different ID sets')
 paths=set();groups=Counter()
 for uid,x in a.items():
  y=b[uid];uri=y['uri'];p=Path(uri)
  if uri!=x['path'] or p.is_absolute() or '..' in p.parts or uri.casefold() in paths or '\\' in uri or ':' in uri:raise ValueError(uid+' path')
  paths.add(uri.casefold());groups['/'.join(p.parts[:2] if p.parts[0]=='Humans' else p.parts[:1])]+=1
  if x['sha256']!=y['sha256'] or not re.fullmatch('[a-f0-9]{64}',x['sha256']):raise ValueError(uid+' hash')
  if x.get('clips',[])!=y.get('clips',[]):raise ValueError(uid+' clip disagreement')
  if p.suffix=='.glb':
   if y.get('units')!='m' or y.get('up')!='Y' or len(y.get('bounds',[]))!=2:raise ValueError(uid+' scale')
  elif p.suffix!='.zip' or not y.get('surface'):raise ValueError(uid+' surface')
  if not y.get('source') or not y.get('preview'):raise ValueError(uid+' support metadata')
 if len(groups)!=15 or set(groups.values())!={50}:raise ValueError('category counts')
 return a,b,groups
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--audit',action='store_true');ap.add_argument('--search',default='');ap.add_argument('--review');ap.add_argument('--clip')
 args=ap.parse_args()
 a,b,groups=checked(*[json.loads(Path(n+'.json').read_text()) for n in ['asset_index','asset_manifest']])
 if args.audit:
  print(json.dumps(dict(records=len(a),categories=groups,unique_digests=len(set(x['sha256'] for x in b.values())),status=Counter(x['status'] for x in b.values()),muse=Counter(x['muse'] for x in b.values()),selectable=sum(bool(x['selectable']) for x in b.values()),scope='metadata only'),indent=2));return
 if args.review:
  x=b[args.review];p=Path(x['uri']).resolve()
  if not p.is_relative_to(Path.cwd().resolve()) or hashlib.sha256(p.read_bytes()).hexdigest()!=x['sha256']:raise ValueError('Unverified primary bytes')
  if args.clip and args.clip not in x.get('clips',[]):raise ValueError('Unknown clip')
  print(json.dumps(dict(mode='review_only',runtime='MUSE_RUNTIME_PENDING',primary=x,requested_clip=args.clip,required_evidence=['build','import log','asset digest','frame range','lighting','camera','motion and collision notes','reviewer decision']),indent=2));return
 if not args.search:ap.error('specify --audit, --search or --review')
 for uid,x in b.items():
  words=' '.join([uid,x['name'],x['category'],x['uri'],*x.get('clips',[])]).casefold()
  if all(t in words for t in args.search.casefold().split()):print(uid,x['name'],x['status'],x['muse'])
if __name__=='__main__':main()
