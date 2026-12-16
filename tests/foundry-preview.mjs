import {createRequire} from 'node:module';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {createQuery} from '../examples/unified.mjs';
import assert from 'node:assert/strict';
const api=await createQuery('',file=>readFile(new URL('../'+file,import.meta.url)));
const {chromium}=createRequire(import.meta.url)('playwright');
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
const output=new URL('../.local/foundry-review/'+api.manifest.version+'/',import.meta.url);
await mkdir(output,{recursive:true});
const home='http://127.0.0.1:18569/',errors=[],tested=[];
try{
 for(const width of [1440,390,320,844]){
  const p=await browser.newPage({viewport:{width,height:width===1440?1050:width===844?390:844},
    isMobile:width<900,hasTouch:width<900,reducedMotion:width===320?'reduce':'no-preference',
    permissions:['clipboard-write','clipboard-read']});
  p.setDefaultTimeout(8000);
  p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  async function fits(){
   const bad=await p.evaluate(()=>[...document.querySelectorAll('.frame-panel button,.frame-panel .origin-row,.atlas-nav button,.atlas-list button,.frame-panel .path-row,.reward-evidence,.reward-evidence a')].filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>e.textContent));
   assert.deepEqual(bad,[]);
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  }
  async function shot(name){
   await p.mouse.move(0,0);
   await p.evaluate(()=>document.fonts.ready);
   await fits();
   await p.locator('#answer').screenshot({path:fileURLToPath(new URL(name+'-'+width+'.png',output)),animations:'disabled'});
  }
  async function search(name){
   await p.locator('#q').fill(name);await p.locator('#q').press('Enter');
   await p.waitForFunction(id=>location.hash.startsWith('#entry/'+id+'?'),api.resolve(name).ids[0])
  }
  await p.goto(home);
  await p.locator('[data-query="战甲图册"]').first().click();
  await p.waitForSelector('.atlas-list button');
  assert.equal(await p.locator('.atlas-list button').count(),67);
  await p.locator('[data-atlas=dojo]').click();
  assert.equal(await p.locator('.atlas-list button').count(),6);
  await shot('dojo');
  await p.locator('[data-atlas=dojo-parts]').click();
  assert.equal(await p.locator('.atlas-list button').count(),1);
  await p.locator('.atlas-list [data-link=yareli]').click();
  await p.waitForSelector('.parts-summary');
  await shot('yareli');
  await p.goBack();await p.waitForSelector('[data-atlas=dojo-parts][aria-pressed=true]');
  await search('Loki 系统蓝图');
  await p.waitForSelector('.origin-row:has-text("Psamathe")');
  await p.locator('[data-piece=loki]').click();
  await p.waitForSelector('.piece-body h4:has-text("Loki 主蓝图")');
  assert.equal(await p.locator('#answer h2').textContent(),'Loki');
  await p.locator('[data-piece=bill]').click();
  await p.locator('#copy').click();
  assert.match(await p.evaluate(()=>navigator.clipboard.readText()),/piece=bill/);
  await p.reload();await p.waitForSelector('.bill-total:has-text("70,000")');
  await shot('loki');
  await search('Brysko 头部蓝图');
  await p.waitForSelector('.caution:has-text("终绽休息室")');
  assert.match(await p.locator('.caution').innerText(),/170–175.*200–205.*普通接取/);
  assert.equal(await p.locator('.reward-evidence a[href*="VTFg8j4ZENs"]').count(),2);
  await shot('brysko-neuroptics');
  await search('Brysko 机体蓝图');
  await p.waitForSelector('.caution:has-text("长者锈园")');
  assert.match(await p.locator('.caution').innerText(),/180–185/);
  assert.match(await p.locator('.reward-evidence a').first().getAttribute('href'),/VpsZTL1yJs8&t=259s/);
  await shot('brysko');
  await search('Cyte-09 Chassis Blueprint');
  await p.waitForSelector('.caution:has-text("65–70")');
  assert.match(await p.locator('.caution').innerText(),/65–70.*55–60/);
  assert.match(await p.locator('.reward-evidence a').first().getAttribute('href'),/MeaQr0peJ0I&t=55s/);
  await shot('cyte');
  await search('Sirius & Orion Blueprint');
  await p.waitForSelector('.caution:has-text("渡界之塔")');
  assert.equal(await p.locator('.origin-row b:has-text("14.29%")').count(),2);
  await shot('sirius');
  await search('Harrow Chassis Blueprint');
  await p.waitForSelector('.origin-row:has-text("3.00%")');
  await shot('harrow');
  await p.locator('#theme').click();
  await search('Equinox');
  await p.waitForSelector('.aspects');
  await shot('equinox');
  await p.locator('[data-piece=bill]').click();
  await fits();
  if(width===1440||width===390){
    for(const id of api.frames()){
     const {parts}=api.blueprints(id);
     await search(api.get(id).en+'怎么获得');
     const count=await p.locator('.parts-summary button').count();
     assert.equal(count,parts.length,id);
     await fits();
     for(const item of parts){
       await p.locator('[data-piece="'+item.entry+'"]').evaluate(b=>b.click());
       const labels=await p.locator('.piece-body h4 span').first().textContent();
       assert.equal(labels,item.reward);
       const checks=await p.locator('.piece-body .origin-row b').evaluateAll(nodes=>nodes.map(n=>n.textContent));
       assert.equal(checks.length,item.drops.length);
       const expected=[...item.drops.filter(x=>!x.archive),...item.drops.filter(x=>x.archive)];
       checks.forEach((s,i)=>assert.ok(s.endsWith(expected[i].percent+'%')));
       assert.deepEqual(await p.locator('.reward-evidence a').evaluateAll(nodes=>nodes.map(a=>a.href)),
                        (item.evidence??[]).map(ref=>ref.url));
       await fits();
       tested.push([width,item.reward,checks.length]);
     }
    }
  }
  console.log(width,tested.length,errors.length);
  await p.close();
 }
 assert.deepEqual(errors,[]);
 await writeFile(new URL('checked.json',output),JSON.stringify(tested));
}finally{await browser.close()}
