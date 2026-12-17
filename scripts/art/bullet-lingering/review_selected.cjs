// Exercise the file-opened viewer, then capture its actual canvases for motion review.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require(path.join(path.dirname(process.execPath), "../node_modules/playwright"));

async function main() {
    const review = path.resolve(process.argv[2]);
    const out = path.join(review, "motion");
    fs.mkdirSync(out, {recursive:true});
    const browser = await chromium.launch({channel:"msedge", headless:true});
    try {
        const page = await browser.newPage({offline:true, reducedMotion:"reduce", viewport:{width:1150,height:850}});
        const errors = [];
        page.on("pageerror", error => errors.push(String(error)));
        await page.goto(pathToFileURL(path.join(review,"index.html")).href);
        await page.waitForFunction(() => document.querySelector("#clock").value === "Tick 0");
        const keys = await page.evaluate(() => Object.keys(panels));
        assert.equal(keys.length,6);
        assert.equal(await page.locator("canvas").count(),6);
        const comparisons=await page.evaluate(()=>Object.entries(data.families).filter(([,f])=>f.previous).map(([k])=>k));
        if(comparisons.length)assert.deepEqual(comparisons.sort(),["compound","hexafluoride","morphium","neutron"]);
        await page.locator("#play").click();
        await page.waitForFunction(() => tick>=3);
        await page.locator("#play").click();
        await page.locator("#host").selectOption("hold");
        for (const key of keys) {
            const frame = t => page.evaluate(([k,i]) => {seek(i);return panels[k].context.canvas.toDataURL()},[key,t]);
            assert.notEqual(await frame(4),await frame(30),key+" motion on a stationary target");
            const version = page.locator("#"+key+" select");
            if(await version.count()){
                const current = await frame(29);
                await version.selectOption("previous");
                assert.notEqual(current,await frame(29),key+" same-tick comparison");
                if(key==="morphium"&&await page.locator("#morphium button:visible").count())await page.locator("#morphium button:visible").first().click();
                await version.selectOption("current");
                assert.equal(current,await frame(29),key+" restored artwork");
                if(await version.locator('option[value="both"]').count()){
                    await version.selectOption("both");
                    assert.equal(await page.locator("#"+key+" canvas").count(),2);
                    await page.evaluate(()=>seek(147));
                    const pair=await page.locator("#"+key+" canvas").evaluateAll(cs=>cs.map(c=>c.toDataURL()));
                    assert.notEqual(pair[0],pair[1],key+" simultaneous versions");
                    await version.selectOption("previous");
                    assert.equal(pair[1],await frame(147),key+" matched tick in both views");
                    await version.selectOption("current");
                    await page.locator("#interval").selectOption("full");
                    await page.locator("#host").selectOption("none");
                    assert.notEqual(await frame(338),await frame(364),key+" repeated puff and expiry");
                    assert.equal(await frame(364),await frame(365),key+" cleared terrain after expiry");
                    await page.locator("#interval").selectOption("study");
                    await page.locator("#host").selectOption("hold");
                }
                const cues=await page.evaluate(k=>data.families[k].cues||[],key);
                for(const [label,t] of cues){
                    await page.locator("#"+key).getByRole("button",{name:label+" · "+t,exact:true}).click();
                    assert.equal(await page.locator("#clock").evaluate(o=>o.value),"Tick "+t);
                }
            }
        }
        await page.evaluate(()=>seek(12));
        const arc=page.locator("#arc canvas");
        const traced=await arc.evaluate(c=>c.toDataURL());
        await page.locator("#arc input").uncheck();
        assert.notEqual(traced,await arc.evaluate(c=>c.toDataURL()),"Trace switch must change the pixels");
        await page.locator("#arc input").check();
        await page.locator("#prev").click();
        assert.equal(await page.locator("#clock").evaluate(output=>output.value),"Tick 11");
        await page.locator("#next").click();
        await page.locator("#terrain").selectOption("grass");
        await page.locator("#zoom").selectOption("1");
        await page.locator("#host").selectOption("none");
        await page.locator("#rate").selectOption(".25");
        await page.setViewportSize({width:390,height:844});
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await page.locator("#host").selectOption("move");
        await page.locator("#zoom").selectOption("2");
        await page.setViewportSize({width:1150,height:850});
        const frames=[];
        const duration=await page.evaluate(()=>studyTicks);
        const compareHex=await page.locator('#hexafluoride option[value="both"]').count()>0;
        const hexDir=path.join(out,"hexafluoride");
        if(compareHex){
            fs.mkdirSync(hexDir,{recursive:true});
            await page.locator("#hexafluoride select").selectOption("both");
        }
        for (let t=0;t<duration;t++) {
            const base64=await page.evaluate(t=>{
                seek(t);
                const board=document.createElement("canvas");board.width=840;board.height=540;
                const ctx=board.getContext("2d");ctx.fillStyle="#15201f";ctx.fillRect(0,0,840,540);
                const names=Object.keys(panels);
                names.forEach((key,i)=>{
                    const x=(i%2)*420,y=Math.floor(i/2)*180;
                    ctx.fillStyle="#eaf2e8";ctx.font="600 18px Segoe UI";ctx.fillText(key[0].toUpperCase()+key.slice(1),x+11,y+24);
                    const c=panels[key].context.canvas;
                    get("terrain").value=i%2?"grass":"sand";draw(key);
                    ctx.drawImage(c,0,22,c.width,166,x+10,y+33,400,144);
                });
                const images=[board.toDataURL("image/png").split(",")[1]];
                const hex=panels.hexafluoride;
                if(hex.previousContext){
                    const passage=Math.floor(t*3/data.families.hexafluoride.period);
                    get("terrain").value=passage===1?"grass":"sand";
                    draw("hexafluoride");draw("hexafluoride",true);
                    const pair=document.createElement("canvas");pair.width=920;pair.height=252;
                    const ink=pair.getContext("2d");ink.fillStyle="#15201f";ink.fillRect(0,0,920,252);
                    ink.fillStyle="#eaf2e8";ink.font="600 18px Segoe UI";
                    ink.fillText("Previous · Peeling vapor fold",12,26);
                    ink.fillText("Current · "+["Sideways roll","Split puffs","Peeling veil"][passage],472,26);
                    ink.drawImage(hex.previousContext.canvas,0,40);ink.drawImage(hex.context.canvas,460,40);
                    images.push(pair.toDataURL("image/png").split(",")[1]);
                }
                return images;
            },t);
            const name=t.toString().padStart(3,"0")+".png";
            fs.writeFileSync(path.join(out,name),Buffer.from(base64[0],"base64"));
            if(compareHex)fs.writeFileSync(path.join(hexDir,name),Buffer.from(base64[1],"base64"));
            frames.push({path:name,sample:t});
        }
        assert.deepEqual(errors,[]);
        const sequence=path.join(out,"sequence.json");
        fs.writeFileSync(sequence,JSON.stringify({fps:60,frames}));
        fs.writeFileSync(path.join(out,"request.json"),JSON.stringify({schema_version:1,action:"prepare",
            name:"Selected exotic lingering effects",sources:[{kind:"sequence",path:sequence}]}));
        console.log("Offline playback, animated comparisons, cues, controls, mobile width and "+duration+" review frames passed.");
    } finally { await browser.close(); }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
