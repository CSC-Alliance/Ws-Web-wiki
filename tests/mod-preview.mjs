import {createRequire} from 'node:module';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {createQuery} from '../examples/unified.mjs';

const {chromium}=createRequire(import.meta.url)('playwright');
const dir=new URL('../.local/desk-review/',import.meta.url);
const bytes=file=>readFile(new URL('../'+file,import.meta.url));
const client=await createQuery('',bytes);
const notes={...JSON.parse(await bytes('data/mod-notes.json')),...JSON.parse(await bytes('data/mod-effects.json'))};
const entries=Object.values(JSON.parse(await bytes('v4/lookup.json')).entries).filter(c=>notes[c.game]);
assert.equal(entries.length,Object.keys(notes).length);
await mkdir(dir,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
const report={version:client.manifest.version,counts:{},errors:[]};
try{
 for(const [width,height] of [[1440,960],[390,844],[320,680],[844,390]]){
  const p=await browser.newPage({viewport:{width,height},isMobile:width<900,hasTouch:width<900,reducedMotion:width===320?'reduce':'no-preference'});
  p.setDefaultTimeout(30000);
  p.on('pageerror',e=>report.errors.push(String(e)));
  if(width===1440){
   // Standalone SDK consumer. The self-contained reader disallows external scripts.
   await p.goto('http://127.0.0.1:18569/v4/manifest.json');
   const readback=await p.evaluate(async ids=>{
    const {createQuery}=await import('/examples/unified.mjs');
    const q=await createQuery(location.origin+'/');
    const blocked=await Promise.all(['/.local/decisions.sqlite','/.local/passages.sqlite','/v4/other.json']
      .map(async path=>(await fetch(path)).status));
    return {version:q.manifest.version,tips:ids.map(id=>q.get(id).tip),blocked};
   },entries.map(c=>c.id));
   assert.equal(readback.version,client.manifest.version);
   assert.deepEqual(readback.tips,entries.map(c=>c.tip));
   assert.deepEqual(readback.blocked,[404,404,404]);
   report.http={tips:readback.tips.length,blocked:readback.blocked};
  }
  await p.goto('http://127.0.0.1:18569/'+(width===844?'?edition=orbit':''));
  const counts=report.counts[width]={checked:0,choose:0};
  for(const row of entries){
   const query=width===1440||width===320?row.zh:row.en;
   const answer=client.resolve(query);
   assert.ok(answer.ids.includes(row.id),query);
   await p.locator('#q').fill(query);
   await p.locator('#q').press('Enter');
   if(answer.ids.length>1){
    const pick=p.locator('#answer [data-link="'+row.id+'"]');
    if(await pick.isVisible())await pick.click();
    else {
     const option=p.locator('#list .listrow').nth(answer.ids.indexOf(row.id));
     const label=await option.innerText();
     assert.ok(label.includes(row.zh)&&(!row.variant||label.includes(row.variant.replace('最高 ',''))),query);
     await option.click();
    }
    counts.choose++;
   }
   await p.waitForURL(u=>u.hash.split('?')[0]===row.path);
   const tip=p.locator('#answer .official').first();
   await tip.waitFor();
   const expected=client.get(row.id).tip;
   assert.ok((await tip.innerText()).includes(expected.text),query);
   assert.equal(await tip.locator('a').first().getAttribute('href'),expected.url);
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),query);
   assert.ok(await tip.evaluate(e=>e.scrollWidth<=e.clientWidth+1),query);
   counts.checked++;
   if(['Piercing Caliber','Argon Plating','Anabolic Pollination','Astral Slash','Intruder','Shrapnel Rounds',
       'Drifting Contact','Hammer Shot','Sure Shot','Catalyzing Shields','Growing Power'].includes(row.en)){
    await p.evaluate(()=>document.fonts.ready);
    await p.screenshot({path:fileURLToPath(new URL('mod-'+row.id+'-'+width+'.png',dir)),fullPage:true,animations:'disabled'});
   }
  }
  await p.reload();
  await p.locator('#answer .official').first().waitFor();
  const sequences={
   'c1c711c931df85e9':[[0.5],[1],[1.5],[2]],
   '3dba7250631bb191':[25,50,75,100].map(n=>[10,n,15]),
   '0ac65a0406ab4010':[[30,10,2.5,25,40],[25,20,5,50,40],[20,30,7.5,75,40],[15,40,10,100,40]],
   'ec174cdc8cf4f805':[35,50,70,100].map(n=>[n,2]),
   '9a983620c2ae665a':[3,5,8,10,13,15].map(n=>[n]),
   'db37efa0aa40bf72':[5,10,15,20,25,30].map(n=>[n,5]),
   'ee9fb2c7bafa4a35':[[500,5,5,2.5],[1000,6,10,3],[1500,7,15,3.5],[2000,8,20,4],[2500,9,25,4.5],[3000,10,30,5]]
  };
  counts.rankChecks=0;
  for(const [key,expected] of Object.entries(sequences)){
   await p.goto('http://127.0.0.1:18569/'+(width===844?'?edition=orbit':'')+client.get(key).path);
   await p.waitForFunction(text=>document.querySelector('#answer h2')?.textContent.includes(text),client.get(key).zh);
   assert.equal(await p.locator('[data-rank]').count(),expected.length);
   for(const [index,values] of expected.entries()){
    await p.locator('[data-rank="'+index+'"]').click();
    const text=await p.locator('.level-panel .effect strong').innerText();
    assert.deepEqual(text.match(/\d+(?:\.\d+)?/g).map(Number),values);
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    counts.rankChecks++;
   }
   if(key==='0ac65a0406ab4010')await p.screenshot({path:fileURLToPath(new URL('mod-'+key+'-'+width+'.png',dir)),fullPage:true,animations:'disabled'});
  }
  await p.close();
 }
 assert.deepEqual(report.errors,[]);
}finally{
 await browser.close();
 await writeFile(new URL('mod-browser.json',dir),JSON.stringify(report,null,2)+'\n');
}
console.log(report);
