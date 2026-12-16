import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createQuery} from '../examples/unified.mjs';
const {chromium}=createRequire(import.meta.url)('playwright');
const bytes=file=>readFile(new URL('../'+file,import.meta.url));
const api=await createQuery('',bytes);
const base='http://127.0.0.1:18569/';
const root=new URL('../.local/tau-review/'+api.manifest.version+'/',import.meta.url);
await mkdir(root,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
let checked=0,pools=0,rows=0,modCards=0,modRows=0,weaponCards=0,weaponRows=0,resourceViews=0,resourceRows=0,activityViews=0;
const errors=[];
async function visit(w,h,url){
 const p=await browser.newPage({viewport:{width:w,height:h},isMobile:w<600,hasTouch:w<600});
 p.on('pageerror',e=>errors.push(String(e)));
 p.setDefaultTimeout(20000);
 await p.goto(base+url);
 await p.waitForSelector('#theme svg');
 return p;
}
const snap=async(p,name,fullPage=true)=>{
 await p.waitForTimeout(360);
 await p.screenshot({path:fileURLToPath(new URL(name+'.png',root)),fullPage,animations:'disabled'});
};
async function search(p,s){
 await p.fill('#q',s);
 await p.keyboard.press('Enter');
 await p.waitForTimeout(110);
}
async function fits(p,key){
 const result=await p.evaluate(()=>[innerWidth,document.body.scrollWidth,
   [...document.querySelectorAll('#answer h2,.stations button,.prize,.pool-tabs button,.hubs>div,.odds, .lex .cell,.links button,.known-issue,.origin-row')]
      .filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.textContent.slice(0,30))]);
 assert(result[0]>=result[1]&&!result[2].length,key+' '+JSON.stringify(result));
 checked++;
}
try{
 const p=await visit(1440,1020,'');
 await search(p,'佩里塔顺序');
 assert.equal(await p.locator('.stations button').count(),6);
 await snap(p,'perita',false);
 await p.click('[data-link="convoy"]');
 await p.locator('button[data-stage="C"]').click();
 assert.match(p.url(),/pool=C/);
 await p.reload();
 await p.waitForSelector('[data-stage="C"][aria-pressed=true]');
 assert.match(await p.innerText('.prize-list'),/后纪 F6/);
 await snap(p,'convoy');
 await p.goBack();
 await p.waitForSelector('.stations');
 await p.goForward();
 await p.waitForSelector('[data-stage="C"][aria-pressed=true]');
 await search(p,'熔城');await snap(p,'fornax');
 await search(p,'黑产 C 轮');await snap(p,'racket');
 await search(p,'溺亡帮蛛行使');await snap(p,'enemy');
 await search(p,'Brysko');await snap(p,'brysko');
 await search(p,'Tau 热修');await snap(p,'hotfix');
 await p.click('[data-mode="3"]');await search(p,'Disruption');
 if(!await p.locator('#reading').count())await p.click('#r0');
 await p.click('[data-part="6"]');
 await p.waitForSelector('.original-table');
 assert.equal(await p.locator('.original-table tr').count(),5);
 await p.locator('.chapter-text').scrollIntoViewIfNeeded();
 await snap(p,'chapter',false);
 await search(p,'Cipher');
 if(!await p.locator('#reading').count())await p.click('#r0');
 await p.click('[data-part="0"]');
 await p.waitForSelector('.chapter-text .official');
 assert.match(await p.innerText('.chapter-text .official'),/自动入侵/);
 await snap(p,'parallel');
 await search(p,'前纪 D1');
 await p.waitForSelector('[data-relic="Meso_D1"]');
 assert.equal(await p.locator('[data-relic] .prize').filter({hasText:'×2'}).count(),2);
 await p.click('[data-grade="3"]');
 await snap(p,'meso-d1');
 await search(p,'Requiem Eterna');
 await p.waitForSelector('[data-relic="Requiem_Eterna"]');
 assert.match(await p.innerText('[data-relic]'),/76%/);
 await p.click('[data-mode="0"]');
 await search(p,'前纪 V21');
 assert.equal(await p.locator('[data-relic]').count(),2);
 await p.locator('[data-relic="Meso_V21"] [data-grade="2"]').click();
 assert.equal(await p.locator('[data-relic="Meso_V20"] [data-grade="0"]').getAttribute('aria-pressed'),'true');
 await snap(p,'meso-v21');
 await search(p,'作乱 C 轮');
 assert.equal(await p.getAttribute('[data-stage=C]','aria-pressed'),'true');
 assert.match(await p.innerText('.known-issue'),/非房主/);
 await snap(p,'mayhem-desktop');
 await search(p,'裂刃部落声望');
 await p.waitForSelector('#answer h2:has-text("佩里塔珍稀标本")');
 assert.match(await p.innerText('#answer .lex'),/5、10 和 15/);
 await fits(p,'specimen-guide');
 await snap(p,'specimen-guide-desktop');
 await search(p,'佩里塔腐蚀 Mod');
 await p.waitForSelector('#answer h2:has-text("佩里塔腐蚀 Mod")');
 assert.match(await p.innerText('#answer .lex'),/卵石.*硅石/s);
 await snap(p,'caustic-guide-desktop');
 await p.close();
 const m=await visit(390,844,'?edition=orbit#entry/bounties');
 await fits(m,'bounties');
 assert.equal(await m.locator('.odds tbody td').count(),12);
 assert.match(await m.innerText('.known-issue'),/未生成敌人/);
 await snap(m,'bounties');
 await search(m,'护送车队 C 轮');
 assert.match(await m.innerText('.prize-list'),/后纪 F6/);
 await snap(m,'convoy-mobile');
 await search(m,'玄武岩 B 轮');
 assert.equal(await m.getAttribute('[data-stage=B]','aria-pressed'),'true');
 assert.match(m.url(),/pool=B/);
 await m.tap('#theme');
 await search(m,'作乱');
 assert.equal(await m.innerText('#answer h2'),'作乱');
 assert.match(await m.innerText('.known-issue'),/45\.0\.3.*非房主/s);
 assert.match(await m.getAttribute('.known-issue a','href'),/1534579-known-issues-tau/);
 await m.tap('[data-stage=C]');
 await snap(m,'mayhem-mobile');
 await search(m,'熔城任务');
 assert.match(await m.innerText('.known-issue'),/单独撤离.*全队/);
 await search(m,'佩里塔');await snap(m,'perita-mobile');
 await m.locator('#answer [data-link=perita-specimens]').click();
 await m.locator('#answer button:has-text("蜚蠊疾行者")').click();
 await m.waitForSelector('#answer h2:has-text("蜚蠊疾行者")');
 assert.match(await m.innerText('#answer .origin-row:has-text("远古重击者") b'),/池内 50\.00%/);
 assert.match(await m.innerText('#answer .origin-row:has-text("石榴石") b'),/12\.50%/);
 await snap(m,'specimen-item-mobile');
 await search(m,'拉沙利胡蜂');
 await m.waitForSelector('#answer h2:has-text("拉沙利胡蜂")');
 assert.match(await m.innerText('#answer .lex'),/钢铁之路.*固定掉 1 份拉沙利胡蜂/s);
 assert.equal(await m.locator('.origin-row:has-text("远古重击者")').count(),0);
 await snap(m,'vespidae-mobile');
 await search(m,'Caustic Trigger');
 await m.waitForSelector('#answer h2:has-text("腐蚀扳机")');
 assert.equal(await m.getByRole('link',{name:'DE PC · 45.0.2'}).getAttribute('href'),
              'https://www.warframe.com/en/patch-notes/pc/45-0-2');
 await snap(m,'caustic-item-mobile');
 await m.emulateMedia({reducedMotion:'reduce'});
 const topics=JSON.parse(await bytes('data/tau.json'));
 const registry=JSON.parse(await bytes('data/tau-mods.json'));
 const damage=JSON.parse(await bytes('data/tau-damage.json'));
 const specimens=['拉沙利鞘翅虫','食粪饕客','蜚蠊疾行者','螳螂女皇','顶级开膛手','拉沙利胡蜂'];
 for(const width of [320,390,844,1440]){
  await m.setViewportSize({width,height:850});
  for(const t of topics){
   await m.click('[data-mode="0"]');
   await m.evaluate(id=>{
     const a=document.createElement('a');
     a.href='#entry/'+id;
     a.click();
   },t.id);
   await m.waitForFunction(t=>document.querySelector('#answer h2')?.textContent===t.zh,t);
   const item=api.get(t.id);
   assert.equal(await m.innerText('#answer .lead'),item.summary);
   if(t.origin){
    for(const [stage,values] of Object.entries(item.details.pools)){
     if(stage!=='single')await m.locator('[data-stage="'+stage+'"]').click();
     const data=await m.locator('.prize').evaluateAll(a=>a.map(e=>[e.firstChild.textContent,e.firstChild.title,e.lastChild.textContent]));
     assert.deepEqual(data,values.map(([zh,en,p])=>[zh,en,p+'%']));
     pools++;rows+=data.length;
    }
   }
   await fits(m,t.id);
  }
  for(const name of specimens){
   const {ids:[id]}=api.resolve(name);
   const item=api.get(id);
   await m.goto(base+item.path);
   await m.waitForFunction(name=>document.querySelector('#answer h2')?.textContent===name,name);
   assert.equal(await m.locator('.origin-row').count(),item.reading.drops.length);
   await fits(m,name);
  }
  for(const mod of registry.mods){
   const {ids:[id]}=api.resolve(mod.en);
   const item=api.get(id);
   await m.goto(base+item.path);
   await m.waitForFunction(name=>document.querySelector('#answer h2')?.textContent===name,item.zh);
   assert.equal(await m.locator('.specs > div:has-text("最高等级") strong').innerText(),String(mod.maxRank));
   assert.equal(await m.locator('[data-rank]').count(),mod.maxRank+1);
   const rendered=await m.locator('.origin-row').evaluateAll(nodes=>
    nodes.map(n=>[n.querySelector('span').title,n.querySelector('b').textContent]));
   assert.deepEqual(rendered,item.reading.drops.map(r=>
    [r.origin,'进入奖励池 '+r.gate.split(': ')[1]+'池内 '+r.percent+'%']));
   await fits(m,item.zh);
   modCards++;modRows+=rendered.length;
  }
  for(const entry of damage){
   const query=entry.aliases.find(name=>name.startsWith('Tau + '))||entry.zh;
   await search(m,query);
   await m.waitForFunction(name=>document.querySelector('#answer h2')?.textContent===name,entry.zh);
   const card=api.get(entry.id);
   assert.equal(await m.innerText('#answer .lead'),card.summary);
   for(const [,body] of card.reading.steps){
    assert.ok((await m.innerText('#answer .lex')).includes(body),entry.id);
   }
   await fits(m,entry.id);
   if(entry.id==='tau-marrow'&&[390,1440].includes(width))await snap(m,'marrow-'+width);
   if(entry.id==='tau-damage'&&[390,1440].includes(width))await snap(m,'tau-damage-'+width);
  }
  for(const name of ['万噩','阴晴','达博姆']){
   const {ids:[weapon]}=api.resolve(name);
   const parent=api.get(weapon);
   const {main,parts}=parent.reading.blueprints;
   await m.goto(base+parent.path);
   await m.waitForFunction(name=>document.querySelector('#answer h2')?.textContent===name,name);
   assert.match(await m.innerText('#answer .specs'),/14/);
   if(name==='达博姆'){
    assert.match(await m.innerText('#answer .lex'),/刀刃 ×2、握柄 ×2/);
    if([390,1440].includes(width))await snap(m,'dabormu-'+width);
   }
   await fits(m,weapon);
   for(const key of [main,...parts.map(p=>p[0])]){
    const card=api.get(key);
    await search(m,card.zh);
    await m.waitForFunction(name=>document.querySelector('#answer h2')?.textContent===name,card.zh);
    const rendered=await m.locator('#answer .origin-row').evaluateAll(nodes=>
     nodes.map(n=>[n.querySelector('span').title,n.querySelector('b').textContent]));
    assert.deepEqual(rendered,card.reading.drops.map(r=>[r.origin,r.percent+'%']));
    await fits(m,key);
    weaponCards++;weaponRows+=rendered.length;
    if(key==='stock'&&[390,1440].includes(width))await snap(m,'stock-'+width);
   }
  }
  for(const name of ['熔城联盟声望','筹码','巢溺核心','嵌合蒸馏液','Sentient 活化剂','通用羊水',
      '终绽图章','液压流体','熔城联盟小丑牌','熔城联盟 J 牌','熔城联盟 Q 牌','熔城联盟 K 牌','熔城联盟 A 牌']){
   await search(m,name);
   await m.waitForFunction(name=>document.querySelector('#answer h2')?.textContent===name,name);
   const {ids:[id]}=api.resolve(name);
   const raw=api.get(id).reading.drops||[];
   assert.equal(await m.locator('#answer .origin-row').count(),raw.length);
   resourceRows+=raw.length;
   resourceViews++;
   await fits(m,id);
   if(name==='筹码'){
    assert.equal(await m.locator('.origin-header:has-text("熔城赏金")').count(),1);
    assert.match(await m.innerText('.origin-row:has-text("黑产"):has-text("C 轮")'),/× 4,000.*10\.00%/s);
    assert.equal(await m.locator('.origin-row:has-text("270,000")').count(),0);
    if([390,1440].includes(width))await snap(m,'fornax-chips-'+width);
   }
   if(name==='熔城联盟 J 牌'){
    assert.equal(await m.locator('.origin-row:has-text("× 4"):has-text("15.79%")').count(),3);
    if([390,1440].includes(width))await snap(m,'fornax-jack-'+width);
   }
  }
  const activities=[
   ['熔城线报','08:00'],['终绽谜案','10 张'],['运输队的债务','10 张'],['初代缸体','9 张'],
   ['夜游','首次抵达'],['洛科达场景','以长者锈园为终点'],
   ['娜塔喀萨','5 级'],['熔城前注','三个据点各 5 项'],
   ['血腥撕裂','能量球的几率翻倍'],['穿骨传染','7 米'],['大束缚','上限增加 2 层'],
  ];
  for(const [query,expected] of activities){
   const {ids:[id]}=api.resolve(query);
   const c=api.get(id);
   await search(m,query);
   await m.waitForFunction(name=>document.querySelector('#answer h2')?.textContent===name,c.zh);
   assert.ok((await m.innerText('#answer')).includes(expected),query);
   await fits(m,id);
   activityViews++;
   if([390,1440].includes(width)&&['informer','nightwalk','ante-manifold'].includes(id))await snap(m,id+'-'+width);
  }
 }
 await m.close();
 assert.deepEqual(errors,[]);
 const result={checked,pools,rows,modCards,modRows,weaponCards,weaponRows,resourceViews,resourceRows,activityViews,errors};
 await writeFile(new URL('browser.json',root),JSON.stringify(result));
 console.log(result);
}finally{await browser.close()}
