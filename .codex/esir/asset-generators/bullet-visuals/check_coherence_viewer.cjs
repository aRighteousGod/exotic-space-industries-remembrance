// Exercise the generated viewer's actual shot planner with its embedded atlas data.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync(process.argv[2], 'utf8');
const json = html.match(/<script id="atlas" type="application\/json">([\s\S]*?)<\/script>/)[1];
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
new vm.Script(script);
const context = {document:{getElementById:()=>({textContent:json})}};
vm.runInNewContext(script.split('// UI starts here.')[0]+'\nthis.planner={impact,commands,schedule,data};',context);
const {data,impact,commands,schedule} = context.planner;
const sizes = new Map();
for(const [id,src] of Object.entries(data.images)){
  assert(src.startsWith('data:image/png;base64,'));
  const raw=Buffer.from(src.split(',')[1],'base64');
  assert.equal(require('node:crypto').createHash('sha256').update(raw).digest('hex'),id);
  sizes.set(id,[raw.readUInt32BE(16),raw.readUInt32BE(20)]);
}
let cases=0,draws=0;
for(const family of Object.values(data.families)){
  for(const tier of ['lean','standard'])for(const variant of ['a','b']){
    const options={pattern:'single',travel:12,tier,variant,scale:1};
    for(const design of ['original','previous','candidate']){
      const group=impact(family,design,tier,variant);
      if(!group)continue;
      assert.deepEqual(Array.from(group.layers,s=>s.role),design==='original'?['original']:['base','glow']);
      assert(commands(family,design,11,options).every(e=>e.kind==='flight'));
      assert.equal(commands(family,design,12,options).length,group.layers.length);
      assert(commands(family,design,12,options).every(e=>e.index===0));
      assert.equal(commands(family,design,11+group.count,options).length,group.layers.length);
      assert.equal(commands(family,design,12+group.count,options).length,0);
      for(const pattern of ['single','10','20']){
        const opt={...options,pattern};
        for(const t of [0,11,12,13,35,47,48,120,360]){
          const items=commands(family,design,t,opt);
          for(const {layer:s,index} of items){
            const [width,height]=sizes.get(s.image);
            assert(index%s.columns*s.w+s.w<=width && Math.floor(index/s.columns)*s.h+s.h<=height);
            draws++;
          }
          assert.deepEqual(Array.from(items.filter(i=>i.kind==='flight'),i=>[i.index,i.x,i.y]),
            Array.from(commands(family,'original',t,opt).filter(i=>i.kind==='flight'),i=>[i.index,i.x,i.y]));
          cases++;
        }
        if(pattern!=='single'){
          const events=schedule(family,120,opt);
          assert(events.length>=3);
          for(let i=1;i<events.length;i++)assert.equal(events[i-1].age-events[i].age,60/Number(pattern));
          const expected=Math.min(Math.ceil(group.count/(60/Number(pattern))),Math.floor((120-opt.travel)/(60/Number(pattern)))+1);
          assert.equal(commands(family,design,120,opt).filter(i=>i.kind==='impact').length,expected*group.layers.length);
        }
      }
    }
  }
}
assert(cases>0 && draws>0);
console.log(JSON.stringify({passed:true,cases,draws,embedded_images:sizes.size,overlap_rates:[10,20]}));
