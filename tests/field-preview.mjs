import {createRequire} from 'node:module';
import {mkdir} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const {chromium}=createRequire(import.meta.url)('playwright');
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
const dir=new URL('../.local/field-review/',import.meta.url);
await mkdir(dir,{recursive:true});
const errors=[];
try{
 for(const width of [1440,390,320,844]){
  const height=width===1440?1000:width===844?390:844;
  const p=await browser.newPage({viewport:{width,height},isMobile:width<900,hasTouch:width<900,reducedMotion:width===320?'reduce':'no-preference'});
  p.setDefaultTimeout(7500);
  p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  async function shot(name){
    await p.evaluate(()=>document.fonts.ready);
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),name);
    await p.screenshot({path:fileURLToPath(new URL(name+'-'+width+'.png',dir)),fullPage:true,animations:'disabled'})
  }
  await p.goto('http://127.0.0.1:18569/#entry/loki');
  await p.waitForSelector('.skill-menu button');
  assert.equal(await p.locator('.skill-menu button').count(),4);
  await shot('loki');
  await p.locator('.skill-menu button').first().click();
  await p.waitForSelector('.ability [data-link]');
  await shot('decoy');
  const key=p.url();
  await p.locator('.ability [data-link]').first().click();
  await p.waitForSelector('[data-rank]');
  await p.goBack();await p.waitForURL(key);
  async function search(q){await p.locator('#q').fill(q);await p.locator('#q').press('Enter')}
  await search('佩里塔叛乱 C 轮');
  await p.waitForSelector('[data-payout=C][aria-pressed=true]');
  assert.equal(await p.locator('.prize').count(),5);
  await p.locator('[data-recall=Dactolyst]').click();
  await p.locator('[data-payout=B]').click();
  await p.reload();
  await p.waitForSelector('.prize:has-text("人格超核")');
  await p.mouse.move(0,0);await shot('perita');
  await p.locator('[data-payout=A]').click();
  assert.equal(await p.locator('.prize').count(),30);
  await p.locator('[data-link=tauron-strike]').click();
  await p.waitForSelector('#answer:has-text("工匠使文物")');
  await shot('tauron');
  await search('Brysko 1 技能');
  await p.waitForSelector('#answer:has-text("所属战甲")');
  await shot('brysko');
  await search('武器扩容');
  await p.waitForSelector('.official:has-text("用于武器")');
  await p.goto('http://127.0.0.1:18569/#wiki/Heat_Sword');
  await p.reload();
  await p.locator('[data-part="0"]').first().click();
  const heat=p.locator('.chapter-text [data-wiki="Damage/Heat_Damage"]').first();
  await heat.waitFor({state:'attached'});
  await heat.evaluate(e=>e.closest('details').open=true);
  await heat.click();
  assert.ok(p.url().endsWith('#wiki/Damage%2FHeat_Damage'));
  await p.goto('http://127.0.0.1:18570/');
  await p.waitForSelector('#edit');
  await p.locator('#q').fill('It is unlocked after completing The Old Peace');await p.locator('#q').press('Enter');
  await p.waitForSelector('.parallel summary');
  await p.locator('.parallel summary').click();
  await shot('memory');
  await p.locator('#q').fill('');
  await p.locator('[data-t=guide]').click();
  await p.selectOption('#flag','patterns');
  await p.waitForFunction(()=>current?.topic==='guide'&&current.memory?.candidate);
  if(await p.evaluate(()=>current.status==='approved')){
    assert.equal(await p.locator('#usePattern').count(),0);
    assert.equal(await p.locator('#edit').inputValue(),await p.evaluate(()=>current.edit))
  }
  assert.ok((await p.locator('#edit').inputValue()).length>4);
  await shot('pattern');
  await p.close();
  console.log(width,'passed');
 }
 assert.deepEqual(errors,[]);
}finally{await browser.close()}
