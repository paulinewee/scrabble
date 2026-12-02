// Reuse the site's complete ENABLE move search for the following solo turn.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
const ctx=vm.createContext({importScripts(){},fetch:async()=>({ok:true,text:()=>read('runtime/enable1.txt')})});
vm.runInContext(read('viewer/tiles.js')+read('viewer/solo-worker.js'),ctx);
(async()=>{
  await vm.runInContext('loadDictionary()',ctx);
  const cases=JSON.parse(fs.readFileSync(0,'utf8'));
  for(const c of cases){
    c.future.forEach(({board,racks},i)=>{
      const o=c.options[i];
      const totals=racks.map(rack=>{
        ctx.position={board,rack};
        return o.points+(vm.runInContext('search(position)',ctx)[0]?.points||0);
      });
      o.preview=totals.slice(0,8).reduce((a,b)=>a+b,0)/8;
      o.holdout=totals.slice(8);
    });
    delete c.future;
  }
  console.log(JSON.stringify(cases,null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
