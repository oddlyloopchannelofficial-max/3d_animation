def cottage():
 X=raw['accessors'][0]['max'][0]-.1
 H=raw['nodes'][1]['translation'][1]*2-.24
 rise=.93; slope=math.atan(rise/X)
 m=timber(int(name[-2:]))
 wall=mat('Lime render',(.78,.66,.48),.87);roof=mat('Patinated zinc',(.065,.105,.12),.38)
 roof.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.62
 trim=mat('Bottle green',(.028,.097,.075),.36);stone=mat('Limestone',(.32,.29,.26),.8)
 glass=mat('Reflective panes',(.04,.09,.15),.085);glass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.62
 box('Plinth',(0,0,.12),(2*X+.2,3.7,.24),stone,.02)
 box('Render',(0,0,(H+.24)/2),(2*X,3.5,H-.24),wall,.01)
 mesh=b.data.meshes.new('Gable prism')
 mesh.from_pydata([(x,y,z) for y in (-1.75,1.75) for x,z in [(-X,H),(X,H),(0,H+rise)]],[],[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)])
 g=b.data.objects.new('Gables',mesh);b.context.collection.objects.link(g);mesh.materials.append(wall);parts.append(g)
 box('Ridge',(0,0,H+rise+.08),(.19,4.2,.15),roof,.04)
 for sign in [-1,1]:
  u=(X+.24)/2;length=2*u/cos(slope)
  z=H+rise-u*math.tan(slope)
  box('Roof',(sign*u,0,z),(length,4.16,.14),roof,.012).rotation_euler.y=sign*slope
  for j in [-1,1]:
   box('Bargeboard',(sign*u,j*2.08,z-.055),(length,.075,.19),trim,.008).rotation_euler.y=sign*slope
  if final:
   for j in range(-6,7):
    box('Standing seam',(sign*u,j*.31,z+.082),(length,.025,.048),roof,.006).rotation_euler.y=sign*slope
  a=sign*X*.60
  box('Casing',(a,-1.79,1.7),(.96,.11,1.13),trim,.012)
  box('Glass',(a,-1.85,1.7),(.8,.025,.97),glass)
  box('Mullion',(a,-1.88,1.7),(.045,.046,.98),trim)
  box('Transom',(a,-1.88,1.7),(.81,.05,.05),trim)
  box('Sill',(a,-1.87,1.095),(1.11,.28,.09),stone,.012)
  if final:
   box('Side casing',(sign*(X+.04),0,1.7),(.1,1.28,1.13),trim,.012)
   for j in [-1,1]:box('Side glass',(sign*(X+.1),j*.295,1.7),(.025,.54,.96),glass)
   box('Side sill',(sign*(X+.09),0,1.095),(.28,1.4,.09),stone,.012)
 box('Entry',(0,-1.79,1.24),(1.08,.14,2),trim,.015)
 for j in range(7):box('Door board',((j-3)*.13,-1.88,1.19),(.128,.055,1.9),m,.006)
 box('Step',(0,-2.10,.12),(1.35,.5,.24),stone,.015)
 if final:
  box('Lower tread',(0,-2.53,.06),(1.5,.36,.12),stone,.015)
  box('Latch',(.32,-1.93,1.18),(.09,.06,.24),roof,.01)
  box('Lever',(.26,-1.99,1.18),(.2,.075,.042),trim,.012)
  box('Chimney',(-.57,.81,H+rise+.07),(.45,.5,1.04),stone,.015)
  box('Crown',(-.57,.81,H+rise+.61),(.56,.61,.09),trim,.012)
 if final:
  for side in (-1,1):
   a=side*X*.6
   box('Rear frame',(a,1.785,1.7),(.96,.1,1.13),trim,.012)
   for j in [-1,1]:
    box('Rear pane',(a+j*.21,1.844,1.7),(.375,.022,.96),glass)
   box('Rear sill',(a,1.85,1.095),(1.12,.27,.09),stone,.012)
   box('Eaves',(side*(X+.22),0,H-.22*rise/X-.085),(.078,4.14,.145),trim,.008)
   for j in [-1,1]:
    box('Corner board',(side*(X-.042),j*1.752,(H+.24)/2),(.09,.036,H-.24),trim,.004)
  for j in range(6):
   box('Vent slat',(0,-1.79,H+.10+.061*j),(.58-.055*j,.072,.038),trim,.005).rotation_euler.x=.38
  box('Vent shadow',(0,-1.753,H+.249),(.36,.016,.37),glass)
  box('Flue',(-.57,.81,H+rise+.74),(.25,.25,.19),stone,.01)
  box('Flue opening',(-.57,.81,H+rise+.836),(.194,.194,.004),mat('Soot',(.008,.009,.01),.97),.001)
