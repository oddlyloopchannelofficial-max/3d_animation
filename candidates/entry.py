# Existing stairs end 3.895 m from the origin. Fit a flush approach.
for i in range(5):
 for j in range(3):
  box('Paving',((i-2)*.6,-4.195-j*.60,.012),(.595,.595,.024),stone,.004)
rail=mat('Satin bronze',(.48,.26,.11),.31)
rail.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.87
for sign in [-1,1]:
 for y,z in [(2.93,.36),(3.77,.132)]:
  box('Baluster',(sign*1.07,-y,z+.43),(.049,.049,.86),rail,.008)
  box('Flange',(sign*1.07,-y,z+.015),(.11,.11,.03),rail,.005)
 box('Handrail',(sign*1.07,-3.35,1.106),(.072,1.13,.062),rail,.018).rotation_euler.x=math.atan(.228/.84)
s['distance']=2.03
