from PIL import Image,ImageDraw,ImageFont
import glob,sys
n=sys.argv[1]
im=Image.new('RGB',(1900,80+312*len(glob.glob('out'+n+'/*.glb'))),'#151e28');d=ImageDraw.Draw(im);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24)
for x,t in zip([20,410,805,1190,1510],['01    Source','02    Revised','03    Clay','04    Detail','05    Alternate view / air']):d.text((x,24),t,font=font)
for i,f in enumerate(sorted(glob.glob('out'+n+'/*.glb'))):
 y=80+i*312
 for x,g in zip([0,400,800,1200,1500],[f.replace('out','src',1)+'0.png']+[f+str(k)+'.png' for k in [0,2,1,3]]):im.paste(Image.open(g),(x,y))
 d.text((9,y+265),f.split('/')[-1][4:-4].replace('_',' '),font=font,stroke_width=2,stroke_fill='#151e28')
im.save('sheet'+n+'.jpg',quality=91)
