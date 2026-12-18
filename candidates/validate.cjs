const fs=require('fs'),validator=require('gltf-validator'),crypto=require('crypto');
(async()=>{
 const rows=[];
 const selected=process.argv.slice(2);
 const previous=fs.existsSync('catalogue.json')?require('./catalogue.json'):[];
 for(const item of require('./originals.json').concat(require('./studio_inputs.json'),require('./market_input.json'),require('./bearing7.json'),require('./BLD_002_Market.json'),require('./BLD_003_Market.json'))){
 const id=item.id,file=id+'/'+id+'.glb';
 const prior=previous.find(x=>x.id===id);
 if(selected.length&&!selected.includes(id)){if(prior)rows.push(prior); continue;}
 if(!fs.existsSync(file)||!fs.existsSync(id+'/clay.png'))continue;
 const bytes=fs.readFileSync(file), report=await validator.validateBytes(new Uint8Array(bytes),{uri:file});
 fs.writeFileSync(id+'/validation.json',JSON.stringify(report,null,2));
 console.log(id,report.issues,report.info.totalTriangleCount);
 if(report.issues.numErrors||report.issues.numWarnings)throw Error(id);
 rows.push({...item,builder:id.startsWith('BLD')?'market.py':id.startsWith('MEC')?'bearing.py':(id.startsWith('table')||id.startsWith('cottage'))?'joinery.py':'build.py',mesh:id+'/mesh.json',glb:file,glb_sha256:crypto.createHash('sha256').update(bytes).digest('hex'),validation:id+'/validation.json',previews:['before','draft_close','clay','after','close'].map(x=>id+'/'+x+'.png'),status:'candidate, pending art approval'});
 }
 for(const id of selected)if(!rows.some(x=>x.id===id))throw Error('Incomplete '+id);
 for(const row of rows)for(const path of [...row.previews,row.glb,row.validation,row.mesh,row.builder])if(!fs.existsSync(path))throw Error(path);
 fs.writeFileSync('catalogue.json',JSON.stringify(rows,null,2));
})();
