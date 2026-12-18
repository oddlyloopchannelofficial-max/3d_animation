const fs=require('fs'),validator=require('gltf-validator'),crypto=require('crypto');
(async()=>{
 const rows=[];
 for(const item of require('./originals.json')){
 const id=item.id,file=id+'/'+id+'.glb';
 if(!fs.existsSync(file)||!fs.existsSync(id+'/clay.png'))continue;
 const bytes=fs.readFileSync(file), report=await validator.validateBytes(new Uint8Array(bytes),{uri:file});
 fs.writeFileSync(id+'/validation.json',JSON.stringify(report,null,2));
 console.log(id,report.issues,report.info.totalTriangleCount);
 if(report.issues.numErrors||report.issues.numWarnings)throw Error(id);
 rows.push({...item,builder:id.startsWith('table')?'joinery.py':'build.py',mesh:id+'/mesh.json',glb:file,glb_sha256:crypto.createHash('sha256').update(bytes).digest('hex'),validation:id+'/validation.json',previews:['before','draft_close','clay','after','close'].map(x=>id+'/'+x+'.png'),status:'candidate, pending art approval'});
 }
 fs.writeFileSync('catalogue.json',JSON.stringify(rows,null,2));
})();
