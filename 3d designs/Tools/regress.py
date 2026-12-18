from v16_local import *
results={}
for fn in sys.argv[1:]:
 j,d=load(Path(fn));parts=list(mesh(j,d));results[fn]={}
 for a in j['animations']:
  name=a['name']
  try:t,m=pose(j,d,name)
  except (KeyError,AssertionError):continue
  results[fn][name]=measure(parts,m)['hip_edge_range']
print(json.dumps(results))
