from math import sin,pi
import numpy as np
def layout():
 items=[]
 def place(key,x,y,z,scale=1,angle=0):return [(key,x,y,z,scale,angle)]
 for i,x,z in [(1,0,-14),(3,-11,-7),(7,12,-7),(17,-15,5),(5,15,4),(14,-14,31),(9,15,32)]:
  items+=place('HSE_MOD_%03d'%i,x,0,z,1,0 if not x else -np.sign(x)*pi/2)
 for i in range(4):items+=place('TER_00'+str(i+1),-130+87*i,-16,-104,.73)
 for i in range(12):
  side=1 if i%2 else -1;z=-10+1.83*i
  if not(side<0 and z>1) and z<8:
   items+=place('PLT_%03d'%[1,3,12,6,14,7,4][i%7],side*(4.4+1.05*sin(i)),0,z,.82,i)
   items+=place('PLT_%03d'%[24,34,29,44][i%4],side*2.43,0,z,.85)
 for i in range(12):
  if i not in [8,9,10]:items+=place('PLT_029',(-1)**i*1.95,0,-7+i*1.42,.65,i)
 for i in range(9):
  x=(i-4)*13.7;items+=place('BLD_%03d'%[41,16,19,21,1,7,38,5,43][i],x,0,27.8,1,pi)
  items+=place('PLT_002',x+5,0,21.6,.93,i)
 for i in range(6):items+=place('PLT_012',-9.8,0,-2+i*2.35,.76,i)
 items+=place('FUR_009',-2.58,0,5.1,1,pi*.5)+place('FUR_015',-3.63,0,5.1,1,pi*.5)
 items+=place('FUR_024',-4.51,0,4.93,1,pi*.5)+place('FUR_033',-3.71,0,2.62)
 for k,x,z in [(33,-2.62,4.51),(2,-2.28,5.22),(24,-2.84,5.94),(18,-2.73,5.1)]:
  items+=place('OBJ_%03d'%k,x,.76,z)
 for i in range(4):items+=place('OBJ_%03d'%(22+i),-3.13-.36*i,.84,2.63)
 return items
