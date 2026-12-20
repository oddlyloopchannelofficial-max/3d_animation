from fit159 import *
j,d=load(Path('seam162.glb'));parts=list(mesh(j,d))
im=Image.new('RGB',(900,1440))
for row,a in enumerate(j['animations']):
 t,m=pose(j,d,a['name'])
 for col,k in enumerate(np.linspace(0,len(t)-1,7,dtype=int)[1:-1]):
  im.paste(frame(parts,m[k],1.8,.55 if col<3 else -1.3),(180*col,240*row))
im.save('poses162.jpg',quality=95)
