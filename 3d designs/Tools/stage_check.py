"""Bake camera, casts and static transforms for a Blender composition check."""
from cinematic import *
from stage import layout
if __name__=='__main__':
 rows=[]
 for f in range(2700):
  t=f/60
  rows.append([camera(t).tolist(),list(actors(t))])
 loc=layout()
 lookup={k:str(find(k)) for k in {p[0] for p in loc}|{a[0] for a in rows[0][1]}}
 Path('../stage.json').write_text(json.dumps(dict(layout=loc,lookup=lookup,frames=rows)))
 print(len(loc),len(lookup),len(rows))
