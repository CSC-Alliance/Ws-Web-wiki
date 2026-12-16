import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import {createQuery} from '../examples/unified.mjs';

const {chromium}=createRequire(import.meta.url)('playwright');
const root=new URL('../',import.meta.url);
const read=async name=>JSON.parse(await readFile(new URL('data/'+name+'.json',root)));
const notes=[...await read('tau-arcanes'),...await read('reviewed-arcanes')];
const q=await createQuery('',name=>readFile(new URL(name,root)));
const output=new URL('.local/desk-review/arcane-'+q.manifest.version+'/',root);
await mkdir(output,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
const report={version:q.manifest.version,queries:[],links:[],errors:[]};
const home='http://127.0.0.1:18569/';
try{
 for(const width of [1440,390]){
  const page=await browser.newPage({viewport:{width,height:960},isMobile:width<500,hasTouch:width<500});
  page.on('pageerror',error=>report.errors.push(error.message));
  await page.goto(home);
  await page.locator('#theme svg').waitFor();
  const answer=page.locator('#answer');
  async function search(term){
   const [id]=q.resolve(term).ids;
   assert.ok(id,term);
   const card=q.get(id);
   await page.fill('#q',term);
   await page.press('#q','Enter');
   await page.waitForURL(url=>url.hash.split('?')[0]===card.path);
   await page.waitForFunction(s=>document.querySelector('#answer')?.textContent.includes(s),card.summary);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),term);
   return card;
  }
  for(const note of notes){
   for(const term of [note.zh,note.en]){
    const card=await search(term);
    assert.equal(await answer.locator('h2').innerText(),note.zh);
    assert.equal(card.game,note.game);
    assert.deepEqual(await answer.locator('.cite.links a').evaluateAll(as=>as.map(a=>a.getAttribute('href'))),card.reading.sources);
    for(const [,body] of card.reading.steps)assert.ok((await answer.innerText()).includes(body),note.en);
    report.queries.push({width,term,path:card.path});
   }
   if(['Arcane Excision','Shotgun Chipflip','Arcane Battery','Primary Frostbite'].includes(note.en)){
    await page.evaluate(()=>document.fonts.ready);
    await page.screenshot({path:fileURLToPath(new URL('tau-arcane-'+note.en.toLowerCase().replaceAll(' ','-')+'-'+width+'.png',output)),animations:'disabled',fullPage:true});
   }
  }
  const excision=await search('赋能·剔除');
  assert.match(await answer.innerText(),/每秒恢复最大生命值的 12%.*持续 6 秒/);
  await answer.locator('[data-link="garnet"]').click();
  await page.waitForURL(url=>url.hash.startsWith('#entry/garnet'));
  assert.match(await answer.innerText(),/固定给 5 份.*固定给 10 份/);
  await page.goBack();
  await page.waitForURL(url=>url.hash.startsWith(excision.path));
  report.links.push({width,arcane:excision.id,destination:'garnet'});
  await search('Brysko 2 技能');
  assert.match(await answer.innerText(),/护甲重复减免/);
  await search('提纯拉沙利 固定获取');
  assert.match(await answer.innerText(),/普通难度固定掉落 5 份.*钢铁之路固定掉落 10 份/);
  await page.fill('#q','无情赋能');
  await page.press('#q','Enter');
  const options=width<500?page.locator('#list .listrow'):answer.locator('.pick');
  await options.filter({hasText:'次要·无情'}).click();
  assert.equal(await answer.locator('h2').innerText(),'次要·无情');
  await page.goBack();
  await options.filter({hasText:'主要·无情'}).click();
  assert.equal(await answer.locator('h2').innerText(),'主要·无情');
  report.links.push({width,query:'无情赋能',choices:2});
  await page.close();
 }
 assert.deepEqual(report.errors,[]);
 await writeFile(new URL('browser.json',output),JSON.stringify(report,null,2));
 console.log(report.version,report.queries.length,report.links.length);
}finally{await browser.close()}
