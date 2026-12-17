// Capture the portable file viewer in a real browser with software compositing.
// Run with Playwright available on NODE_PATH and a locally installed Edge.
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {chromium}=require('playwright');

async function inspect(viewer,output,keys){
  const browser=await chromium.launch({channel:'msedge',headless:true,
    args:['--disable-gpu','--disable-background-networking','--disable-component-update']});
  const rows=[],contacts=[],errors=[];
  try {
    const page=await browser.newPage({viewport:{width:1600,height:920},deviceScaleFactor:1});
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto(pathToFileURL(viewer).href);
    await page.waitForFunction(()=>document.getElementById('status').textContent.includes('Playing'));
    for(const key of keys){
      await page.selectOption('#family',key);
      const slots=await page.evaluate(name=>Object.keys(data.families[name].candidate),key);
      for(const tier of ['lean','standard']){
       if(!slots.includes(tier+'-a'))continue;
       await page.selectOption('#tier',tier);
       for(const ground of ['0','1','2','3']){
        await page.selectOption('#ground',ground);
        await page.selectOption('#pattern','single');
        for(const variant of ['a','b'].filter(v=>slots.includes(tier+'-'+v))){
          await page.selectOption('#variant',variant);
          for(const zoom of ['1','4']){
            await page.selectOption('#zoom',zoom);
            // Sample contact after flight has ended. A moving projectile alone
            // must never satisfy the visible-impact playback check.
            const pixels=await page.evaluate(()=>{
              const canvas=byId('stage'),width=canvas.width/3,height=canvas.height-40;
              const centerX=Math.round(width*2.52),centerY=Math.round(40+height*.5);
              const ground=data.backgrounds[Number(controls.ground.value)][1];
              const family=data.families[controls.family.value];
              const group=impact(family,'candidate',controls.tier.value,controls.variant.value);
              const previous=tick;
              function coverage(index){
                tick=Number(controls.travel.value)+index;
                draw();
                const rgba=ctx.getImageData(centerX-40,centerY-36,80,72).data;
                let changed=0;
                for(let i=0;i<rgba.length;i+=4){
                  if(rgba[i]!==ground[0]||rgba[i+1]!==ground[1]||rgba[i+2]!==ground[2])changed++;
                }
                return changed;
              }
              const opening=[0,2,4,6].map(coverage),terminal=coverage(group.count-1);
              tick=previous;
              draw();
              return {opening,terminal};
            });
            assert(Math.max(...pixels.opening)>0 && pixels.terminal===0,key+'/'+tier+'/'+variant+'/'+ground+'/'+zoom);
            contacts.push({family:key,tier,variant,ground,zoom,...pixels});
          }
        }
        await page.selectOption('#zoom','1');
        for(const pattern of ['single','10','20']){
          await page.selectOption('#pattern',pattern);
          const variant=slots.includes(tier+'-b')?(pattern==='single'?(Number(ground)%2?'b':'a'):'alternate'):'a';
          await page.selectOption('#variant',variant);
          const read=await page.evaluate(async()=>{
            const channels=[];
            const start=performance.now();
            const target=document.getElementById('stage');
            while(performance.now()-start<1250){
              await new Promise(resolve=>setTimeout(resolve,70));
              // Only sample the animation area in the candidate column.
              const width=target.width/3,height=target.height-40;
              const w=Math.min(width-6,155),h=Math.min(height-50,88);
              const left=Math.floor(2.5*width-w/2),top=Math.floor(40+height/2-h/2);
              const bytes=target.getContext('2d').getImageData(left,top,w,h).data;
              let hash=2166136261;
              for(let i=0;i<bytes.length;i+=4)hash=Math.imul(hash^bytes[i]^bytes[i+1]<<8^bytes[i+2]<<16,16777619);
              channels.push([Math.floor(tick),hash>>>0]);
            }
            return {samples:channels.length,advancing_ticks:new Set(channels.map(p=>p[0])).size,
              distinct_pixel_samples:new Set(channels.map(p=>p[1])).size};
          });
          assert(read.advancing_ticks>3 && read.distinct_pixel_samples>1,key+'/'+ground+'/'+pattern);
          rows.push({family:key,tier,variant,ground,pattern,...read});
        }
       }
      }
    }
    await page.selectOption('#zoom','4');
    await page.selectOption('#pattern','single');
    await page.selectOption('#speed','.25');
    await page.click('#pause');
    const previous=await page.evaluate(()=>Math.floor(tick));
    await page.click('#step');
    assert.equal(await page.evaluate(()=>Math.floor(tick)),previous+1);
    assert.deepEqual(errors,[]);
    fs.mkdirSync(output,{recursive:true});
    await page.screenshot({path:path.join(output,'browser.png')});
    const report={passed:true,html_sha256:createHash('sha256').update(fs.readFileSync(viewer)).digest('hex'),
      engine:browser.version(),real_browser_playback:true,software_compositing:true,
      native_factorio_validation:false,errors,rows,contacts};
    fs.writeFileSync(path.join(output,'browser-playback.json'),JSON.stringify(report,null,2)+'\n');
    console.log(JSON.stringify({passed:true,rows:rows.length,engine:browser.version()}));
  }finally{await browser.close()}
}
const [viewer,output,...keys]=process.argv.slice(2);
assert(viewer&&output&&keys.length,'Supply viewer path, output directory and family keys.');
inspect(path.resolve(viewer),path.resolve(output),keys).catch(e=>{console.error(e);process.exitCode=1});
