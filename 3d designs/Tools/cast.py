"""Seeded adult ensemble. Geography controls grouping only. Style and morph dimensions are independent."""
from mesh import *
from numpy import sin,cos,pi
roles=[
 ('Orchard worker','S','Straw','9c6e42','403930','cfa95d'),
 ('Road crew','L','Hardhat','cb592b','30425a','e5ad26'),
 ('Clinic staff','S','Scrub','358790','2f787d','429399'),
 ('Cycling courier','S','Cap','954427','243944','333947'),
 ('Warehouse staff','L','Cap','35455d','414854','b36d42'),
 ('Field biologist','L','Straw','80865e','4d5741','aa8a5b'),
 ('Service crew','L','Beanie','453c48','45404b','993a2b'),
 ('Resident','S','Hair','4f7676','273d50','5c4b31'),
 ('Mechanic','L','Hair','364f65','33445c','a65a24'),
 ('Student','S','Cap','713d4a','474852','e7dcbb'),
 ('Office staff','L','Hair','d8e1e9','303749','5c3924'),
 ('Construction supervisor','S','Hardhat','b5c1c2','554337','f1eaca'),
 ('Walker','L','Beanie','a34832','324b47','466658'),
 ('Gardener','S','Straw','596d43','6f5033','cda064'),
 ('Community volunteer','S','Hair','d3a241','4d4540','934948'),
 ('Teacher','L','Hair','8c485a','514037','634641'),
 ('Fisher','L','Beanie','236a80','2b3948','b97438'),
 ('Shopkeeper','S','Hair','b99273','4c4239','854237'),
 ('Park staff','L','Cap','416252','424138','315944'),
 ('Factory operator','S','Hardhat','2d6979','354558','d39827'),
 ('Farmer','L','Straw','815137','314b60','bc965d'),
 ('Runner','S','Hair','407690','253342','e76136'),
 ('Commuter','L','Hair','5e617b','3f3635','846949'),
 ('Kitchen staff','S','Scrub','d6ddd5','3a3d45','e7e9dd')]
tones=['633622','79422a','8b533d','9e6249','aa7351','b17c59','c89168','d19a76','deac86','e1b195']
def details(region,num):
 seed=61100+num+(100 if region=='Indian' else 0);rng=np.random.default_rng(seed)
 k=(num-3)%24;role=list(roles[k])
 if num>=27:
  role[1]='S' if role[1]=='L' else 'L'
  role[2]={'Hair':'Cap','Beanie':'Hair','Cap':'Hair','Scrub':'Scrub','Hardhat':'Hardhat','Straw':'Straw'}[role[2]]
  role[3]=['c08150','cb603a','377b79','405853','377795','807251','65434a','a84d34','5b647b','3d6c83','b9cdd5','b2bc69'][k%12]
  role[4]='4c4851' if k%2 else '39404a'
 if region=='American' and k not in [1,2,11,19]:role[3]=['866f47','546b80','386569','aa6950','b58b50','643b4b','acc1ca'][(num+3)%7]
 gender='male' if ((num-3)//24+k+(region=='Indian'))%2 else 'female'
 age=rng.choice([.01,.12,.23,.37,.52,.66,.84])
 mix=rng.dirichlet([1.35,1.35,1.35]);height=rng.uniform(1.58,1.87) if gender=='male' else rng.uniform(1.54,1.77)
 return seed,gender,age,mix,height,rng.choice(tones),role
def alter(v,d,seed,gender):
 rng=np.random.default_rng(seed)
 for tag in ['nose/nose-scale-depth','nose/nose-width1','nose/nose-point-width','mouth/mouth-upperlip-volume','mouth/mouth-lowerlip-volume','mouth/mouth-scale-horiz','chin/chin-width','chin/chin-prominent','head/head-fat','torso/torso-scale-horiz','torso/torso-vshape']:
  a=rng.uniform(-.32,.32);key='targets/'+tag+('-incr' if a>0 else '-decr')
  if key+'.index' in d:v[d[key+'.index'].astype(int)]+=abs(a)*d[key+'.vector']*.001
 v[:,0]*=rng.uniform(.938,1.087);v[:,2]*=rng.uniform(.965,1.055)
def hat(role,seed,pivot,eye,height,model,part,ell,hair,gender):
 typ=role[2];rng=np.random.default_rng(seed);base=eye[1]+.032
 if typ=='Hair':
  if seed%4==0 or gender=='female':
   length=rng.uniform(.05,.135)
   ell(pivot+[0,-.012,-.056],[.083,length,.064],hair)
   if seed%2:ell(pivot+[0,.071,-.049],[.066,.068,.062],hair)
  if seed%3:
   for k in range(9):
    a=k/8*pi
    ell([.061*cos(a),height-.038+.012*sin(a),eye[2]-.039],[.033,.038,.045],hair)
  return
 mat=model.mat(typ,role[5],.52 if typ=='Hardhat' else .86)
 edge=model.mat('Hat band','4b3931',.68);origin=np.array([0,base,eye[2]-.057])
 a,t=np.meshgrid(np.linspace(0,2*pi,41),np.linspace(0,pi*.499,12))
 r=.109*cos(t);top=height-base+(.064 if typ=='Beanie' else .035)
 v,f=grid(np.stack([sin(a)*r,top*sin(t),cos(a)*r*1.16],2));part(v+origin,f[:,::-1],mat)
 a,t=np.meshgrid(np.linspace(0,2*pi,41),np.linspace(0,1,4))
 r=.111+t*0
 v,f=grid(np.stack([sin(a)*r,t*.024,cos(a)*r*1.16],2));part(v+origin,f[:,::-1],edge if typ in ['Straw','Cap'] else mat)
 if typ in ['Straw','Hardhat','Cap']:
  a,t=np.meshgrid(np.linspace(-1.38,1.38,41) if typ=='Cap' else np.linspace(-pi,pi,41),np.linspace(0,1,5))
  r=.103+t*dict(Straw=.096,Cap=.066,Hardhat=.027)[typ]
  v,f=grid(np.stack([r*sin(a),-.015*t*t+.006*t*cos(3*a)+.008,1.15*r*cos(a)],2));part(v+origin,f,mat)
def outfits(role,upper,top,tights,cloth,part,model,waist,neck,skin):
 # Project rest positions onto a textile panel. Keep the UVs on the skinned vertices.
 f=tights[upper];x=top[:,0];y=top[:,1];frac=(y-waist)/(neck-waist)
 uv=np.stack([x*.87+.5,.91-.785*frac],1)
 v,u=np.mgrid[0:1:256j,0:1:384j];X=(u-.5)/.87;Y=(.91-v)/.785
 tex=255*rgb(role[3])*np.ones(u.shape+(1,))
 keep=abs(Y-.018)<.016
 if role[0] in ['Construction supervisor','Road crew','Factory operator','Warehouse staff','Cycling courier']:
  stripes=(((abs(Y-.27)<.034)|(abs(Y-.395)<.031))&(abs(X)<.216))|((abs(abs(X)-.098)<.023)&(Y>.37))
  tex[stripes]=[225,219,108]
  tex[stripes&(abs(Y-.27)<.014)]=[207,210,192]
 elif role[0] in ['Office staff','Teacher','Mechanic','Shopkeeper','Park staff','Farmer','Field biologist','Orchard worker']:
  keep|=(abs(X)<.009)|((Y>.506)&(Y<.524)&(X>.048)&(X<.129))
  tex[(abs(X)<.004)&(abs((Y*6)%1-.5)<.055)]=[233,222,196]
 elif role[0] in ['Runner','Walker','Student','Community volunteer','Commuter']:
  keep|=(Y>.51)&(Y<.62)
  tex[(Y>.64)&(Y<.665)]=[222,196,141]
 tex[keep]*=.69
 tex*=1+(.021*np.sin(u*518)*np.cos(v*410)+np.random.default_rng(191).normal(0,.016,Y.shape))[:,:,None]
 cloth=model.mat("Fitted textile","ffffff",.78,tex=tex)
 model.part(top,f,cloth,uv,skin)
