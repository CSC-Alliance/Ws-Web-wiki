import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {writeFile} from 'node:fs/promises';

const {chromium}=createRequire(import.meta.url)('playwright');
const base=process.env.WIKI_CANDIDATE_URL;
assert.match(base??'',/^http:\/\/127\.0\.0\.1:\d+\/(?:[a-f0-9]{16}\/)?$/);
const pathFor=name=>new URL(name,base).pathname;
const response=await fetch(base);
assert.equal(response.status,200);
const shell=await response.text();
const boot=JSON.parse(shell.split('const boot=')[1].split(';\n')[0]);
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
const headers=[];
const errors=[];
try{
 const page=await browser.newPage({viewport:{width:1440,height:900}});
 page.on('pageerror',err=>errors.push(String(err)));
 page.on('request',r=>headers.push(new URL(r.url()).pathname));
 await page.goto(base);
 await page.locator('#list a').first().waitFor();
 assert.deepEqual(headers.filter(x=>x.endsWith('.json')),[pathFor(boot.index[0])]);

 await page.locator('#q').fill('初代缸体');
 await page.locator('#list a').filter({hasText:'初代缸体'}).first().waitFor();
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'初代缸体',exact:true}).waitFor();
 assert.match(await page.locator('#answer').innerText(),/9 张/);
 assert.ok(headers.some(x=>x.startsWith(pathFor('entry-'))));
 assert.ok(!headers.includes(pathFor(boot.history[0])));

 let corrupt=true;
 await page.route('**/entry-*.json',async route=>{
  if(!corrupt)return route.continue();
  corrupt=false;
  const response=await route.fetch();
  const body=await response.body();
  body[body.length-2]^=1;
  return route.fulfill({response,body});
 });
 await page.getByRole('link',{name:'黑产 C 轮',exact:true}).click();
 await page.getByRole('heading',{name:'暂时无法载入资料',exact:true}).waitFor();
 await page.locator('#answer [data-retry]').click();
 await page.getByRole('heading',{name:'黑产',exact:true}).waitFor();
 assert.match(await page.locator('#answer').innerText(),/第八组/);
 assert.ok(await page.locator('#answer details').count());
 await page.goBack();
 await page.getByRole('heading',{name:'初代缸体',exact:true}).waitFor();
 await page.goForward();
 await page.getByRole('heading',{name:'黑产',exact:true}).waitFor();

 await page.getByRole('button',{name:'维基索引'}).click();
 await page.locator('#q').fill('Dark Split-Sword');
 await page.locator('#q').press('Enter');
 await page.waitForFunction(()=>location.hash.startsWith('#wiki/')||!!document.querySelector('#list a[href^="#wiki/"]'));
 assert.ok(headers.includes(pathFor(boot.history[0])));
 assert.deepEqual(errors,[]);
 await page.close();

 const rows=[];
 for(const profile of [
  {name:'desktop-loopback',width:1440,height:900,rounds:5},
  {name:'mobile-emulation',width:390,height:844,rounds:3,cpu:4,latency:150,down:1250000},
 ]){
  for(let i=0;i<profile.rounds;i++){
   const ctx=await browser.newContext({viewport:{width:profile.width,height:profile.height},isMobile:!!profile.cpu,hasTouch:!!profile.cpu});
   const p=await ctx.newPage();
   let bytes=0;
   p.on('response',res=>{bytes+=Number(res.headers()['content-length']??0)});
   await p.addInitScript(()=>{
    window.sample={lcp:null,shift:0};
    new PerformanceObserver(list=>{
     for(const e of list.getEntries())window.sample.lcp=e.startTime;
    }).observe({type:'largest-contentful-paint',buffered:true});
    new PerformanceObserver(list=>{
     for(const e of list.getEntries())if(!e.hadRecentInput)window.sample.shift+=e.value;
    }).observe({type:'layout-shift',buffered:true});
   });
   if(profile.cpu){
    const cdp=await ctx.newCDPSession(p);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled',{cacheDisabled:true});
    await cdp.send('Network.emulateNetworkConditions',{offline:false,latency:profile.latency,downloadThroughput:profile.down,uploadThroughput:125000});
    await cdp.send('Emulation.setCPUThrottlingRate',{rate:profile.cpu});
   }
   await p.goto(base);
   await p.locator('#list a').first().waitFor();
   const ready=await p.evaluate(()=>performance.now());
   await p.waitForTimeout(300);
   const initial={...await p.evaluate(()=>window.sample),ready,bytes};
   const search=[];
   for(const [name,expected] of [['熔城线报','熔城线报'],['初代缸体','初代缸体'],['穿骨传染','万生巢 90-BF 前注'],['夜游','熔城夜游']]){
    await p.evaluate(()=>performance.mark('input-start'));
    await p.locator('#q').fill(name);
    await p.waitForFunction(v=>document.querySelector('#list')?.textContent.includes(v),expected);
    search.push(await p.evaluate(()=>performance.now()-performance.getEntriesByName('input-start').at(-1).startTime));
   }
   await p.locator('#q').press('Enter');
   await p.getByRole('heading',{name:'熔城夜游',exact:true}).waitFor();
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   if(i===0)await p.screenshot({path:'.local/desk-review/site-candidate-'+profile.name+'.png',fullPage:true});
   rows.push({profile:profile.name,round:i+1,...initial,search});
   await ctx.close();
  }
 }
 const result={version:boot.version,browser:browser.version(),base,
  functional:{homeOnlySearch:true,detailsFetchedOnSelection:true,corruptShardRejectedAndRetried:true,
   browserBackAndForward:true,historyFetchedOnRequest:true},rows};
 await writeFile('.local/desk-review/site-candidate-browser.json',JSON.stringify(result,null,2));
 console.log(JSON.stringify(result));
}finally{await browser.close()}
