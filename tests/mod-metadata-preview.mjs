import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {createQuery} from '../examples/unified.mjs';

const {chromium}=createRequire(import.meta.url)('playwright');
const dir=new URL('../.local/desk-review/',import.meta.url);
const audit=JSON.parse(await readFile(new URL('mod-metadata.json',dir)));
const client=await createQuery('',name=>readFile(new URL('../'+name,import.meta.url)));
assert.equal(audit.sources.version,client.manifest.version);
assert.equal(audit.differences.length,42);
const report={version:client.manifest.version,errors:[],checks:[]};
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
try{
 for(const [width,height] of [[1440,960],[390,844]]){
  const page=await browser.newPage({viewport:{width,height},isMobile:width<500,hasTouch:width<500});
  page.on('pageerror',e=>report.errors.push(String(e)));
  page.setDefaultTimeout(12500);
  await page.goto('http://127.0.0.1:18569/');
  for(const entry of audit.differences){
   const card=client.get(entry.card);
   assert.equal(card.game,entry.game);
   assert.deepEqual(entry.export,entry.wfcd);
   const query=width>500?card.zh:card.en;
   const match=client.resolve(query);
   assert.ok(match.ids.includes(card.id),query);
   await page.locator('#q').fill(query);
   await page.locator('#q').press('Enter');
   if(match.ids.length>1){
    const direct=page.locator('#answer [data-link="'+card.id+'"]');
    const button=await direct.isVisible()?direct:page.locator('#list .listrow').nth(match.ids.indexOf(card.id));
    const label=await button.innerText();
    assert.ok(label.includes(card.zh)&&(!card.variant||label.includes(card.variant.replace('最高 ',''))),label);
    await button.click();
   }
   await page.waitForURL(url=>url.hash.split('?')[0]===card.path);
   await page.locator('#answer .specs').first().waitFor();
   const result=await page.locator('#answer').evaluate(e=>({
    facts:Object.fromEntries([...e.querySelectorAll('.specs > div')].map(n=>[n.querySelector('small').textContent,n.querySelector('strong').textContent])),
    keys:[...e.querySelectorAll('p.note')].map(n=>n.textContent),
    fits:document.documentElement.scrollWidth<=innerWidth+1
   }));
   assert.ok(result.keys.includes(entry.game),entry.name);
   assert.deepEqual([result.facts['最高等级'],result.facts['基础消耗']],entry.export.map(String),query);
   assert.ok(result.fits,query);
   if(width===1440&&card.variant){
    const selected=page.locator('#list [aria-current="true"]');
    assert.equal(await selected.locator('small').first().textContent(),card.en);
    assert.ok((await selected.locator('.rank').textContent()).includes(card.variant.replace('最高 ','')));
   }
   report.checks.push({width,query,id:entry.card,options:match.ids.length,values:entry.export});
   if(['Intruder','Point Strike','Flawed Point Blank'].includes(entry.name)){
    await page.evaluate(()=>document.fonts.ready);
    await page.screenshot({path:fileURLToPath(new URL('metadata-'+entry.card+'-'+width+'.png',dir)),fullPage:true,animations:'disabled'});
   }
  }
  const negative=client.get('00e9cef57539fbc5');
  await page.goto('http://127.0.0.1:18569/'+negative.path);
  await page.waitForFunction(name=>document.querySelector('#answer h2')?.textContent.includes(name),negative.zh);
  assert.equal(await page.locator('.specs > div').filter({hasText:'原表容量消耗'}).locator('strong').innerText(),'-2');
  await page.close();
 }
 assert.deepEqual(report.errors,[]);
}finally{
 await browser.close();
 await writeFile(new URL('metadata-browser.json',dir),JSON.stringify(report,null,2)+'\n');
}
console.log({checked:report.checks.length,choices:report.checks.filter(c=>c.options>1).length});
