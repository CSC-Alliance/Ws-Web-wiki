import {createRequire} from 'node:module';
import {mkdir,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const {chromium}=createRequire(import.meta.url)('playwright');
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
const dir=new URL('../.local/desk-review/',import.meta.url);
await mkdir(dir,{recursive:true});
const errors=[],checks=[];
try{
 for(const width of [1440,390,320,844]){
  const height=width===1440?1000:width===844?390:844;
  const p=await browser.newPage({viewport:{width,height},isMobile:width<900,hasTouch:width<900,reducedMotion:width===320?'reduce':'no-preference'});
  p.on('pageerror',e=>errors.push(e.message));
  const shot=async name=>{
    const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth);
    assert.ok(overflow<=1,name+width+' overflow '+overflow);
    checks.push([width,name,overflow]);
    await p.screenshot({path:fileURLToPath(new URL(name+'-'+width+'.png',dir)),fullPage:true,animations:'disabled'})
  };
  await p.goto('http://127.0.0.1:18570/');
  await p.waitForSelector('#edit');
  await p.locator('#q').fill('Tau System');await p.locator('#q').press('Enter');
  await p.waitForFunction(()=>document.querySelector('#detail h2')?.textContent==='Tau System');
  if(width<800)await p.locator('#theme').click();
  await shot('desk');
  await p.locator('#all').click();
  assert.ok(await p.locator('#hold').isEnabled());
  await p.locator('#all').click();
  assert.ok(await p.locator('#hold').isDisabled());
  await p.goto('http://127.0.0.1:18569/#wiki/Loki');
  await p.locator('[data-part="0"]').first().click();
  await p.waitForSelector('.bound');
  await shot('loki');
  await p.locator('.bound [data-link]').first().click();
  await p.waitForURL('**/#entry/*');
  await p.locator('#q').fill('膛线');await p.locator('#q').press('Enter');
  const results=width<=840?'.listrow:has(.brief)':'.pick';
  await p.waitForSelector(results);
  assert.equal(await p.locator(results).count(),3);await shot('versions');
  await p.locator(results).last().click();await p.goBack();
  await p.waitForSelector(results);
  if(width===1440||width===390){
    for(const [title,label] of [['Cassini','地图'],['Ferrite','材料'],['Rubico','装备'],['Serration','同名版本'],['Arcane_Energize','赋能·充沛']]){
      await p.goto('http://127.0.0.1:18569/?edition=orbit#'+'wiki/'+title);
      await p.waitForFunction(name=>document.querySelector('#answer .title')?.textContent.includes(name),title.replaceAll('_',' '));
      await p.locator('[data-part="0"]').first().click();
      if(title==='Arcane_Energize'){
        const panel=p.locator('.chapter-text details').first();
        await panel.locator('summary').click();await panel.locator('[data-term]').first().waitFor()
      }else await p.locator('.bound').first().waitFor();
      assert.ok((await p.locator('.chapter-text').textContent()).includes(label),title);
      await shot(title)
    }
  }
  await p.close()
 }
 assert.deepEqual(errors,[]);
 await writeFile(new URL('browser.json',dir),JSON.stringify({checks,errors}));
 console.log(checks)
}finally{await browser.close()}
