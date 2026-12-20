import urllib.request,urllib.parse,urllib.error,concurrent.futures,json,pathlib,time
p=pathlib.Path('.')
h={'User-Agent':'MuseMasterLibraryV20/1.0 (asset research and validation)','Accept':'application/vnd.github+json'}
urls={
'mint_tree':'https://api.github.com/repos/mintdotgg/free-3d-models/git/trees/main?recursive=1',
'papyszoo_tree':'https://api.github.com/repos/Papyszoo/CC0-Public-Domain-Models/git/trees/main?recursive=1',
'mint_readme':'https://raw.githubusercontent.com/mintdotgg/free-3d-models/main/README.md',
'mint_license':'https://raw.githubusercontent.com/mintdotgg/free-3d-models/main/LICENSE',
'poly_models':'https://api.polyhaven.com/assets?type=models',
'poly_license':'https://polyhaven.com/license',
'basemesh':'https://www.thebasemesh.com/',
'ambient_api':'https://ambientcg.com/api/v2/full_json?limit=30',
'smithsonian_3d':'https://github.com/Smithsonian/OpenAccess',
'github_lfs_billing':'https://docs.github.com/en/billing/concepts/product-billing/git-lfs',
'india_collection':'https://mint.gg/free-3d-models/collection/india',
'india_architecture':'https://mint.gg/free-3d-models/collection/indian-cultural-architecture',
}
qs=['CC0 3d models','CC0 blender assets','CC0 gltf models','india 3d models blender','indian architecture 3d glb','open source 3d assets models','public domain 3d models','rigged animals blender models','CC0 HDRI textures','CC0 PBR textures','3d heritage india photogrammetry','3d models assets blender CC-BY']
for i,q in enumerate(qs): urls[f'search_{i:02}']='https://api.github.com/search/repositories?q='+urllib.parse.quote(q)+'&per_page=20'
def fetch(item):
 k,url=item
 try:
  r=urllib.request.urlopen(urllib.request.Request(url,headers=h),timeout=35); data=r.read(); (p/(k+'.data')).write_bytes(data); print(k,r.status,len(data),flush=True); return k,{'url':url,'status':r.status,'bytes':len(data)}
 except Exception as e: print(k,type(e).__name__,str(e)[:180],flush=True);return k,{'url':url,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: results=dict(ex.map(fetch, urls.items()))
(p/'research_fetch_status.json').write_text(json.dumps(results,indent=2))
