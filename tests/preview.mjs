// Optional local acceptance using an installed Playwright and the loopback review server.
import {createRequire} from 'node:module';
import {mkdir,readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
const {chromium}=createRequire(import.meta.url)('playwright');
const manifest=JSON.parse(await readFile(new URL('../v4/manifest.json',import.meta.url)));
const target=new URL('../.local/library-review/'+manifest.version+'/',import.meta.url);
await mkdir(target,{recursive:true});
const home='http://127.0.0.1:18569/';
const errors=[];
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
const fresh=async(w,h,path='')=>{
  const p=await browser.newPage({viewport:{width:w,height:h},hasTouch:w<680,isMobile:w<680});
  p.setDefaultTimeout(6000);
  p.on('pageerror',e=>errors.push(e.message));
  await p.goto(home+path);
  await p.waitForSelector('#theme svg');
  return p;
};
const snap=(p,name,fullPage=false)=>p.screenshot({path:fileURLToPath(new URL(name+'.png',target)),animations:'disabled',fullPage});
try{
  const p=await fresh(1440,1030);
  const search=async term=>{
    await p.fill('#q',term);
    await p.keyboard.press('Enter');
    await p.waitForTimeout(340);
  };
  assert.equal(await p.getAttribute('#theme','aria-pressed'),'false');
  assert.equal(await p.innerText('#total'),manifest.entries.toLocaleString('en-US'));
  await snap(p,'dark');
  await search('中断 C 轮');
  assert.equal(await p.locator('.tier-C').count(),3);
  await snap(p,'mode');
  const detail=p.url().slice(home.length);
  const phone=await fresh(390,844,'?edition=orbit'+detail);
  await snap(phone,'guide-mobile',true);
  await phone.click('[data-wiki="Disruption"]');
  await phone.waitForSelector('#reading .chapter-choose');
  assert.match(await phone.innerText('#answer'),/2822995/);
  await snap(phone,'citation-mobile',true);
  await phone.click('button[data-offset="0"]');
  await phone.waitForSelector('.passages pre');
  assert((await phone.innerText('.passages pre')).length>100);
  await phone.goBack();
  assert.equal(await phone.locator('.tier-C').count(),3);
  await p.click('[data-mode="3"]');
  await p.fill('#q','Life Support');
  await p.click('#fulltext');
  await p.waitForSelector('#answer .empty');
  await p.waitForFunction(()=>document.getElementById('heading').textContent.startsWith('英文全文'));
  const count=await p.locator('.listrow').count();
  assert(count>=1);
  await p.click('#r0');
  await p.goBack();
  assert.equal(await p.locator('.listrow').count(),count);
  await p.click('[data-mode="0"]');
  for(const [q,t] of [['Yareli 主蓝图 道场','获取条件不匹配'],['膛线','请选择具体条目'],
                       ['Loki Prime','Loki Prime'],['Gauss Prime','Gauss Prime']]){
    await search(q);
    assert.equal(await p.innerText('#answer h2'),t);
    if(q==='膛线')assert.equal(await p.innerText('#total'),'3');
  }
  const link=p.url().slice(home.length);
  await p.evaluate(()=>scrollTo(0,0));
  await p.focus('#theme');
  await p.keyboard.press('Enter');
  await p.waitForTimeout(350);
  await snap(p,'light');
  await p.locator('details summary').first().click();
  await p.locator('#theme').click();
  assert.equal(await p.locator('details[open]').count(),1);
  assert.equal(await p.inputValue('#q'),'Gauss Prime');
  await p.click('#theme');
  await p.reload();
  assert.equal(await p.getAttribute('#theme','aria-pressed'),'true');
  await p.locator('.recipe button').last().click();
  assert.equal(await p.innerText('#answer h2'),'奥罗金电池');
  await p.goBack();
  await p.waitForSelector('.recipe');
  assert.equal(await p.innerText('#answer h2'),'Gauss Prime');
  await p.locator('[data-mode="2"]').click();
  await search('Forma 蓝图 ×2');
  assert.equal(await p.innerText('#total'),'740');
  await p.click('#r0');
  assert.match(await p.innerText('#answer'),/2X Forma Blueprint/);
  await snap(p,'drop');
  await p.setViewportSize({width:390,height:844});
  await p.evaluate(()=>scrollTo(0,0));
  await p.waitForTimeout(380);
  assert(await p.isVisible('#r0 small'));
  assert.notEqual(await p.innerText('#r0'),await p.innerText('#r1'));
  await snap(p,'mobile-drop',true);
  const m=await fresh(390,844,link);
  await snap(m,'mobile-full',true);
  await m.tap('#theme');
  await m.waitForTimeout(350);
  await snap(m,'reader-full',true);
  await m.emulateMedia({reducedMotion:'reduce'});
  for(const [width,height] of [...[320,344,345,360,361,370,375,389,390,430,580,581,840,841,1081,1161,1440].map(w=>[w,844]),[530,368],[640,360],[844,390]]){
    await m.setViewportSize({width,height});
    await m.waitForTimeout(60);
    const ok=await m.evaluate(()=>{
      const box=s=>document.querySelector(s).getBoundingClientRect();
      return document.body.scrollWidth<=innerWidth&&box('header').height<=104&&
        box('.controls').left-box('#brand').right>=6&&box('.controls').right<=innerWidth&&
        [...document.querySelectorAll('.recipe button,.specs,.title')].every(e=>e.scrollWidth<=e.clientWidth+1);
    });
    assert(ok,'layout '+width+' x '+height);
  }
  const b=await fresh(390,844,'?edition=orbit#entry/loki');
  const mod=await fresh(390,844,'#entry/serration');
  await mod.tap('[data-rank="5"]');
  await mod.waitForURL(/rank=5/);
  assert.match(mod.url(),/rank=5/);
  await mod.reload();
  await mod.waitForSelector('.effect');
  assert.match(await mod.innerText('.effect'),/90%/);
  await snap(mod,'mod',true);
  await mod.tap('[data-rank="10"]');
  await mod.waitForURL(/rank=10/);
  assert.match(await mod.innerText('.effect'),/165%/);
  await mod.goto(home+'#entry/b9c749b67388a229');
  await mod.tap('[data-location]');
  await mod.waitForSelector('#r35');
  assert.equal(await mod.innerText('#total'),'36');
  const weapon=await fresh(1440,1000,'#entry/f3ebb072cb27d98a');
  assert.match(await weapon.innerText('.values'),/26%/);
  await snap(weapon,'equipment');
  assert.equal(await b.getAttribute('#theme','aria-pressed'),'true');
  await b.click('#theme');
  assert.equal(b.url(),home+'#entry/loki');
  await b.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw Error('disabled')}}));
  await b.reload();
  await b.click('#theme');
  assert.equal(await b.getAttribute('#theme','aria-pressed'),'true');
  assert.deepEqual(errors,[]);
  console.log('Browser acceptance passed. 20 viewport pairs, both themes, conflict, variants, history and quantities.');
}finally{
  await browser.close();
}
