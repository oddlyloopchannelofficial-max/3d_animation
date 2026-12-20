from PIL import Image,ImageDraw,ImageFont
import json,glob,pathlib,collections
root=pathlib.Path('../repo-v20/3D_MASTER_LIBRARY_10000'); p=root/'21_Preview_Renders'/'pilot'; r=root/'21_Preview_Renders'/'contact_sheets';r.mkdir(exist_ok=True)
recs=[json.load(open(f)) for f in glob.glob('mint_results/*.json')+glob.glob('poly_results/*.json')]; recs=sorted(recs,key=lambda x:(x['classification'],x['category'],x['asset_name']))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13);header=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
for k in range(0,len(recs),24):
 items=recs[k:k+24];w,h=4*220,((len(items)+3)//4)*245+36;sheet=Image.new('RGB',(w,h),'#eeeff1');d=ImageDraw.Draw(sheet);d.text((12,8),f'V20 pilot — {k+1}–{k+len(items)} / {len(recs)} | offline checks',font=header,fill='#1f2630')
 for j,a in enumerate(items):
  x=(j%4)*220;y=(j//4)*245+36;f=p/(a['asset_id']+'.png')
  if f.exists():
   im=Image.open(f).convert('RGB');im.thumbnail((210,210));sheet.paste(im,(x+(220-im.width)//2,y))
  else:d.text((x+12,y+90),'preview pending',font=font,fill='#a22')
  nm=a['asset_name'];d.text((x+5,y+213),nm[:29],font=font,fill='#182230');d.text((x+5,y+229),f"{a['classification']} • {a['source'].split()[0]}",font=font,fill='#465364')
 sheet.save(r/f'pilot_{k//24+1:02}.jpg',quality=88)
