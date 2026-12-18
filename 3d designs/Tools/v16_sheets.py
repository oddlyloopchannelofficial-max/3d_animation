from PIL import Image,ImageDraw
import json,glob
out={}
for i in range(1,51):
 n='MAT_%03d'%i
 if i%10==1:s=Image.new('RGB',(960,1300),'#172233')
 x=((i-1)%2)*480;y=((i-1)%10//2)*260
 s.paste(Image.open(n+'.jpg'),(x,y+20));ImageDraw.Draw(s).text((x+8,y+3),n)
 out[n]=json.load(open(n+'.json'))
 if i%10==0:s.save('sheet%d.jpg'%(i//10),quality=94)
json.dump(out,open('packs.json','w'))
