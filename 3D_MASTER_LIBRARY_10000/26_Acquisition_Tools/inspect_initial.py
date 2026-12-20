import json,urllib.request,urllib.error,pathlib,concurrent.futures,time
repos=['Papyszoo/CC0-Public-Domain-Models','mintdotgg/free-3d-models','makehumancommunity/makehuman','makehumancommunity/mpfb2','gitfalconhub/surat-diamond-bourse-gujarat-india','project-tirtha/tirtha-public','Smithsonian/OpenAccess','trebeljahr/quaternius-showcase','Ariescar/gobkit-free-assets','Kimbatt/cc0-textures','civ-clone/models-realistic-cc0','ToxSam/open-source-3D-assets','shorepine/kenney','3dassets-dev/3dassets','Papyszoo/CC0-Public-Domain-Textures','ArtChitectModels/Game-Props-3D-Models-Pack-CC0-','Notkeltan/3d-models','petroulacl/fps-buildings-env-kit','Vuena/free-apartment-props-cc0']
providers=['https://quaternius.com/','https://kenney.nl/assets','https://3dassets.dev/packs/indian-bazaar-street-and-temple','https://animalanimator.itch.io/','https://www.si.edu/openaccess','https://ambientcg.com/','https://www.thebasemesh.com/']
folder=pathlib.Path('initial_inspections');folder.mkdir(exist_ok=True)
def get(u):
 req=urllib.request.Request(u,headers={'User-Agent':'MuseMasterLibraryV20/1.0 (research)','Accept':'application/vnd.github+json'})
 with urllib.request.urlopen(req,timeout=35) as r:return r.read()
def repo(r):
 dest=folder/r.replace('/','__'); dest.mkdir(exist_ok=True)
 record={'repo':r,'url':'https://github.com/'+r}
 base='https://api.github.com/repos/'+r
 for name,url in [('metadata',base),('root',base+'/contents'),('license',base+'/license')]:
  try:
   data=get(url);(dest/(name+'.json')).write_bytes(data);record[name]='fetched'
  except Exception as e:record[name]=str(e)
  time.sleep(.3)
 print(r,record['root'],record['license'],flush=True)
 (dest/'status.json').write_text(json.dumps(record,indent=2))
def provider(u):
 n=u.split('://')[1].replace('/','_');dest=folder/n
 try:
  data=get(u);dest.write_bytes(data);print(u,'OK',len(data),flush=True)
 except Exception as e:print(u,str(e),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
 list(ex.map(repo,repos));list(ex.map(provider,providers))
