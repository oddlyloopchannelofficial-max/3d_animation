import json, pathlib, re
C=json.load(open('mint_catalog.json')); D={a['name']:a for a in C if a['style']=='realistic'}
groups={
'01_Humans':['Indian Farmer Character','Indian Village Woman','Indian Old Man in Dhoti','Indian Old Woman in Sari','South Indian Man in Dhoti','Indian Woman in Salwar Kameez','Indian Tea Seller','Auto Rickshaw Driver','Indian Boy Character','Indian Girl Character','Indian Businessman in Suit','Indian Female Police Officer','Sikh Man in Turban','Kathakali Dancer','Indian Classical Dancer','Indian Bride in Red Lehenga'],
'02_Clothing_Accessories':['Indian Anarkali Dress',"Men's Wedding Sherwani",'Red Bridal Lehenga','Red Silk Saree','Sikh Turban','White Kurta Pajama',"Women's Cotton Kurti","Women's Salwar Kameez"],
'03_Animals':['Domestic Water Buffalo','Zebu Cattle','Asian Elephant','Bengal Tiger','Blackbuck','Gaur','Nilgai','King Cobra','Rhesus Macaque','Gharial'],
'04_Birds':['Peacock','Indian Runner Duck'],
'06_Modern_Houses':['Indian Apartment Building','Indian House','Indian Village House','Kerala Style House'],
'07_Historical_Houses':['Indian Haveli Mansion','Traditional Kerala House'],
'08_Buildings_Landmarks':['Indian Bus Stand','Indian Kirana Grocery Shop','Indian Market Shop Row','Indian Railway Station','Indian Tea Stall','Agra Fort','Hawa Mahal','Gateway of India','Charminar Monument','Mysore Palace'],
'09_Temples_Cultural_Architecture':['Brihadeeswara Temple','Meenakshi Temple Madurai','Hampi Stone Chariot','Tirupati Balaji Temple','Konark Sun Temple','Golden Temple','Kedarnath Temple','Jama Masjid Delhi','Sanchi Stupa'],
'10_Trees_Plants':['Banyan Tree','Neem Tree','Mango Tree','Coconut Palm Tree'],
'12_Vehicles_Transportation':['Kerala Houseboat','Indian Auto Rickshaw','Indian Farm Tractor','Indian State Transport Bus','Indian Passenger Train'],
'14_Everyday_Objects':['Clay Diwali Diya Lamp','Sitar','Tabla Drum Set','Indian Street Food Cart']}
international={
'01_Humans':['Realistic Young Indian Man'], # omitted from international allocation; intentionally not relabeled
'03_Animals':['African Elephant','African Lion','Alpaca','Australian Shepherd Dog','Arctic Fox','American Bison'],
'04_Birds':['Bald Eagle','Atlantic Puffin','African Grey Parrot'],
'05_Aquatic_Creatures':['Atlantic Cod','Beluga Whale','American Lobster','Bluefin Tuna'],
'11_Mountains_Terrain':['Granite Cliff Rock','Desert Sand Dune'],
'14_Everyday_Objects':['Adjustable Wrench','Cordless Drill','Digital Multimeter'],
'15_Mechanical_Industrial':['AC Generator Model','Anatomical Human Heart']}
records=[]
for origin, grp in [('Indian',groups),('International',international)]:
 for cat,names in grp.items():
  for name in names:
   if origin=='International' and cat=='01_Humans':continue
   if name not in D: print('missing',name);continue
   a=D[name]
   if origin=='Indian':
    reason='Named Indian region, occupation, garment, landmark, cultural object or locally relevant transport; regional authenticity pending.'
    if cat=='03_Animals' or cat=='04_Birds': reason='Species or domestic breed native to, historically associated with, or commonly present in India; confirm species details during visual review.'
    if cat=='10_Trees_Plants': reason='Tree species commonly present in Indian environments; select only after botanical visual review.'
   else: reason='General-purpose or explicitly non-Indian subject.'
   records.append(dict(asset_id='V20-MINT-'+a['slug'].upper(),asset_name=name,category=cat,classification=origin,classification_evidence=reason,source='Mint',license='CC0-1.0',license_evidence='https://github.com/mintdotgg/free-3d-models/blob/208079d7a393d4f6efa4050d7856588e21d88efa/README.md#license',source_version='208079d7a393d4f6efa4050d7856588e21d88efa',original_asset_url=a['url'],download_url=a['glbUrl'],source_bytes=a['glbBytes'],source_triangles=a['triangles'],source_dimensions_m=a['dimensionsMeters'],description=a['description'],style_claim=a['style'],source_slug=a['slug'],original_creator='Mint AI 3D Modeler (provider-reported)',file_format='GLB',commercial_use=True,modification=True,redistribution=True,attribution_required=False,quality_status='DOWNLOAD_PENDING',muse_status='MUSE_TEST_PENDING'))
from collections import Counter
print(Counter(x['classification'] for x in records),len(records))
# make pilot exactly 70 Indian; prioritize agriculture and Indian culture, two least essential modern buildings omitted
while sum(x['classification']=='Indian' for x in records)>70:
 for name in ['Indian Market Shop Row','Indian Businessman in Suit','Indian Female Police Officer','Indian Girl Character','Indian Boy Character']:
  if sum(x['classification']=='Indian' for x in records)<=70:break
  records=[x for x in records if x['asset_name']!=name]
print(Counter(x['classification'] for x in records))
pathlib.Path('pilot_queue.json').write_text(json.dumps(records,indent=2))
