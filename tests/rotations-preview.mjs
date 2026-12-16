import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createQuery} from '../examples/unified.mjs';

const {chromium}=createRequire(import.meta.url)('playwright');
const bytes=name=>readFile(new URL('../'+name,import.meta.url));
const q=await createQuery('',bytes);
const notes=JSON.parse(await bytes('v3/guides.json'));
const dir=new URL('../.local/desk-review/',import.meta.url);
await mkdir(dir,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
const report={version:q.manifest.version,guides:[],missionNotes:[],pools:[],links:[],errors:[]};
try{
 for(const [width,height] of [[1440,960],[390,844]]){
  const page=await browser.newPage({viewport:{width,height},isMobile:width<500,hasTouch:width<500});
  page.on('pageerror',e=>report.errors.push(String(e)));
  page.setDefaultTimeout(9000);
  const answer=page.locator('#answer');
  await page.goto('http://127.0.0.1:18569/');
  await page.locator('#theme svg').waitFor();
  async function ready(key){
   await page.waitForURL(u=>u.hash.split('?')[0]===q.get(key).path).catch(e=>{throw new Error([key,page.url(),...report.errors,e.message].join(' '))});
   await page.waitForFunction(s=>document.querySelector('#answer')?.textContent.includes(s),q.get(key).summary);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),key);
  }
  async function search(name,key){
   assert.ok(q.resolve(name).ids.includes(key),name);
   await page.fill('#q',name);
   await page.press('#q','Enter');
   await ready(key);
  }
  async function snap(name){
   await page.evaluate(()=>document.fonts.ready);
   await page.waitForTimeout(420);
   await page.screenshot({path:fileURLToPath(new URL('rotation-'+name+'-'+width+'.png',dir)),fullPage:true,animations:'disabled'});
  }
  for(const [pid,g] of Object.entries(notes)){
   const key='guide-'+pid;
   const term=[...g.aliases,g.zh,g.page].find(s=>q.resolve(s).ids.length===1&&q.resolve(s).ids[0]===key);
   assert.ok(term,g.page);
   await search(term,key);
   const text=await answer.innerText();
   assert.ok(text.includes(g.how)&&text.includes(g.note),g.page);
   if(g.page==='Disruption'){
    assert.deepEqual(await answer.locator('.matrix tbody tr').evaluateAll(rows=>rows.map(r=>[...r.cells].map(x=>x.textContent).join(''))),['1AAAB','2AABB','3ABBC','4+BBCC']);
   }else if(g.matrix){
    assert.deepEqual(await answer.locator('.timeline .step').allTextContents(),g.matrix.map((s,i)=>'AABC'[i]+s));
   }
   if(['Disruption','Excavation','Survival'].includes(g.page))await snap(g.page);
   report.guides.push({width,key});
  }
  for(const [term,key] of [
   ['元素转换 C 轮','mission-alchemy'],
   ['仲裁 C 轮','mission-arbitrations'],
   ['Harrow 系统 叛逃','mission-defection'],
   ['墓垒 镜像防御','mission-mirror-defense'],
   ['涂沃主厅 C 轮','mission-zariman-cascade']
  ]){
   await search(term,key);
   const card=q.get(key);
   for(const [label,body] of card.reading.steps){
    const text=await answer.innerText();
    assert.ok(text.includes(label)&&text.includes(body),key);
   }
   const source=answer.getByRole('link',{name:'DE 官方掉落表'});
   assert.equal(await source.getAttribute('href'),'https://www.warframe.com/droptables');
   assert.deepEqual(await answer.locator('.cite.links a').evaluateAll(a=>a.map(l=>l.getAttribute('href'))),card.reading.sources);
   if(['mission-alchemy','mission-zariman-cascade'].includes(key))await snap(key);
   report.missionNotes.push({width,key,term});
  }
  await page.fill('#q','虚空覆涌');
  await page.press('#q','Enter');
  const byLocation=width<500?page.locator('#list .listrow'):answer.locator('.pick');
  await byLocation.filter({hasText:'扎里曼虚空覆涌'}).click();
  await ready('mission-zariman-cascade');
  for(const [key,card] of Object.entries(JSON.parse(await bytes('v4/lookup.json')).entries)){
   const pools=card.details?.pools;
   if(!pools?.A)continue;
   for(const stage of ['A','B','C']){
    const term=width<500?card.zh+stage+'轮':card.en+' Rotation '+stage;
    await search(term,key);
    await answer.locator('.pool-tabs [data-stage="'+stage+'"][aria-pressed=true]').waitFor();
    const rows=await answer.locator('.prize').evaluateAll(items=>items.map(r=>[r.firstChild.textContent,r.firstChild.title,r.lastChild.textContent]));
    assert.deepEqual(rows,pools[stage].map(([a,b,p])=>[a,b,p+'%']),term);
    report.pools.push({width,key,term,stage,rows:rows.length});
    if(key==='fornax-survival'&&stage==='C')await snap('Fornax');
   }
  }
  for(const [term,left,right] of [['普通生存','guide-180619','fornax-survival'],['永冻晶矿怎么刷','0c63ca0f8dc1f67e','guide-534729']]){
   await search(term,left);
   for(const to of [right,left]){
    await answer.locator('[data-link="'+to+'"]').first().click();
    await ready(to);
    report.links.push({width,term,to});
   }
   await page.goBack();
   await ready(right);
   await page.goForward();
   await ready(left);
  }
  await page.fill('#q','安保速通装置');
  await page.press('#q','Enter');
  const matches=q.resolve('安保速通装置').ids;
  for(const [i,key] of matches.entries()){
   const option=width<500?page.locator('#list .listrow').nth(i):answer.locator('.pick[data-link="'+key+'"]');
   await option.waitFor();
   assert.ok((await option.innerText()).includes(q.get(key).zh),key);
   if(i===0)await snap('Bypass');
   await option.click();
   await ready(key);
   if(i+1<matches.length){
    await page.fill('#q','安保速通装置');
    await page.press('#q','Enter');
   }
  }
  await page.close();
 }
 assert.deepEqual(report.errors,[]);
 await writeFile(new URL('rotation-browser.json',dir),JSON.stringify(report,null,2));
 console.log(report.version,report.guides.length,report.pools.length,report.pools.reduce((a,b)=>a+b.rows,0),report.links.length);
}finally{await browser.close()}
