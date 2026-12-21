"""Run with the category checkout parent and a fresh cache as arguments."""
import sys,json,tempfile
from pathlib import Path
from argparse import Namespace
from muse import resolve,D
def test(categories,cache):
 args=Namespace(categories=categories,cache=cache,review=False,study=False)
 rows=[a for a in json.loads((D/'MASTER_ASSET_INDEX.json').read_text()) if 'package' in a['files'][0]]
 assert rows
 for a in rows:
  p=resolve(a,args)
  assert resolve(a,args)==p
 with tempfile.TemporaryDirectory() as tmp:
  args.categories=Path(tmp)
  args.cache=Path(tmp)/'out'
  p=args.categories/a['repo']/a['files'][0]['package']['path']
  p.parent.mkdir(parents=True)
  p.write_bytes(b'invalid')
  try:resolve(a,args)
  except ValueError as error:assert 'Corrupt package' in str(error)
  else:raise RuntimeError('Corrupt input accepted')
 print(len(rows),'packages verified twice, corrupt package rejected')
if __name__=='__main__':test(*map(Path,sys.argv[1:]))
