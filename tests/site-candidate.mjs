import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import {mkdir,writeFile} from 'node:fs/promises';

const {chromium}=createRequire(import.meta.url)('playwright');
const base=process.env.WIKI_CANDIDATE_URL;
assert.match(base??'',/^http:\/\/127\.0\.0\.1:\d+\/(?:[a-f0-9]{16}\/)?$/);
const pathFor=name=>new URL(name,base).pathname;
const response=await fetch(base);
assert.equal(response.status,200);
const shell=await response.text();
const boot=JSON.parse(shell.split('const boot=')[1].split(';\n')[0]);
const build=createHash('sha256').update(shell).digest('hex').slice(0,16);
const evidenceRoot='.local/desk-review/site-candidate-evidence/'+build;
await mkdir(evidenceRoot,{recursive:true});
const output=evidenceRoot+'/'+new Date().toISOString().replace(/[:.]/g,'-');
await mkdir(output);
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
 await page.getByRole('link',{name:'黑产 C 轮',exact:true}).click();
 await page.getByRole('heading',{name:'黑产',exact:true}).waitFor();
 assert.equal(await page.locator('details[data-pool="C"]').evaluate(x=>x.open),true);
 await page.goBack();
 await page.reload();
 await page.locator('#list a').first().waitFor();
 assert.equal(await page.locator('.dataset-note time').first().getAttribute('datetime'),boot.dropSnapshot);
 assert.equal(await page.locator('.dataset-note time').last().getAttribute('datetime'),boot.historySnapshot.slice(0,10));

 await page.locator('#q').fill('Forma');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'Forma',exact:true}).waitFor();
 assert.equal(await page.locator('#list a').first().getAttribute('href'),'#entry/forma');
 assert.ok(await page.locator('#list a').filter({hasText:'Umbra Forma'}).count());
 assert.equal(await page.locator('#list a').filter({hasText:'Valence Formation'}).count(),0);
 await page.locator('#q').fill('Yareli 主蓝图 道场');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'获取条件不匹配',exact:true}).waitFor();
 await page.goto(base);
 await page.locator('#list a').first().waitFor();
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

 await page.goto(base+'#wiki/1421156');
 await page.getByText(boot.historySnapshot.slice(0,10)+' UTC 英文历史索引',{exact:true}).waitFor();
 await page.goto(base+'#entry/racket?pool=C');
 const racket=page.locator('details[data-pool="C"]');
 await racket.waitFor();
 assert.equal(await racket.evaluate(x=>x.open),true);
 assert.match(await racket.innerText(),/3500 内融核心/);
 assert.equal(await page.locator('details[data-pool="A"]').evaluate(x=>x.open),false);

 await page.goto(base+'#entry/mayhem');
 await page.getByRole('heading',{name:'作乱',exact:true}).waitFor();
 assert.deepEqual(await page.locator('.rotation-pool').allTextContents(),['A','A','B','C']);
 assert.match(await page.locator('.rotation-track').innerText(),/100,000.*200,000.*300,000.*400,000/s);
 const mayhemWiki=page.getByRole('link',{name:'英文 Wiki · 作乱固定修订'});
 assert.equal(await mayhemWiki.getAttribute('href'),'https://wiki.warframe.com/w/Mayhem?oldid=2834582');

 await page.goto(base+'#entry/bounties');
 await page.getByText('头部神经光元 · 终绽休息室',{exact:true}).waitFor();
 await page.getByText('头部神经光元 · 终绽休息室',{exact:true}).click();
 const casino=page.locator('details[open]').filter({hasText:'Brysko Neuroptics Blueprint'});
 assert.match(await casino.innerText(),/原表等级/);
 assert.equal(await casino.locator('.table-row').count(),4);
 assert.ok((await casino.innerText()).includes('13.16%'));
 await page.screenshot({path:output+'/bounties.png',fullPage:true});

 await page.goto(base+'#entry/perita-rebellion?recall=Dactolyst&pool=B');
 await page.getByRole('heading',{name:'佩里塔叛乱',exact:true}).waitFor();
 assert.match(await page.locator('details[data-pool="B"][open]').innerText(),/人格超核\s+100\.00%/);
 assert.equal(await page.locator('details[data-pool="B"]').count(),1);
 await page.getByRole('link',{name:'先锋',exact:true}).click();
 await page.waitForFunction(()=>document.querySelector('details[data-pool="B"][open]')?.textContent.includes('蛔虫 Prime'));
 assert.doesNotMatch(await page.locator('details[data-pool="B"][open]').innerText(),/人格超核/);
 await page.getByRole('link',{name:'抒情桥',exact:true}).click();
 await page.getByRole('heading',{name:'抒情桥',exact:true}).waitFor();
 const lyroic=page.locator('#answer');
 assert.match(await lyroic.innerText(),/回忆：英魂统使\s*· Rotation B\s+100\.00%/);
 assert.match(await lyroic.innerText(),/《旧日和平》.*75 份/);
 assert.match(await lyroic.innerText(),/玛丽轮换\s+.{0,45}15 份/);
 assert.doesNotMatch(await lyroic.innerText(),/回忆：指节使|回忆：先锋/);
 await page.screenshot({path:output+'/recall-resource.png',fullPage:true});
 await page.getByRole('link',{name:'有罪之人',exact:true}).click();
 await page.getByRole('heading',{name:'有罪之人',exact:true}).waitFor();
 assert.match(await page.locator('#answer').innerText(),/重复通关\s+.{0,20}10 份抒情桥/);
 assert.match(await page.locator('#answer').innerText(),/首次通关\s+.{0,25}Ayatan/);
 assert.equal(await page.locator('#answer details[data-pool]').count(),0);
 assert.match(await page.locator('#answer').innerText(),/独立原表记录[\s\S]*这条 100\.00% 是 DE 表中「有罪之人」[\s\S]*有罪之人 · 抒情桥 · Rotation B/);

 await page.locator('#q').fill('玛丽轮换');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'玛丽·勒鲁',exact:true}).waitFor();
 const marie=page.locator('#answer');
 assert.match(await marie.innerText(),/北京时间 08:00/);
 assert.match(await marie.innerText(),/轮换一种，每包 15 份/);
 assert.equal(await marie.getByRole('link',{name:'DE PC 41.0.0 · 简中',exact:true}).count(),1);
 assert.equal(await marie.getByRole('link',{name:'DE PC 41.0.0 · 英文',exact:true}).count(),1);
 assert.ok(await marie.getByRole('link',{name:'英文 Wiki · 玛丽的轮换商店',exact:true}).count());
 await page.screenshot({path:output+'/marie.png',fullPage:true});
 await marie.getByRole('link',{name:'落书',exact:true}).click();
 await page.getByRole('heading',{name:'落书',exact:true}).waitFor();
 assert.match(await marie.innerText(),/各 150 份/);
 assert.match(await marie.innerText(),/Zenurik/);
 await page.goBack();
 await page.getByRole('heading',{name:'玛丽·勒鲁',exact:true}).waitFor();

 await page.locator('#q').fill('火山石天使号');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'火山石天使号',exact:true}).waitFor();
 const outpost=page.locator('#answer');
 const ordinaryRows=outpost.getByRole('heading',{name:'获取记录',exact:true}).locator('..').locator('.table-row');
 assert.equal(await ordinaryRows.count(),10);
 const outpostRows=(await ordinaryRows.allInnerTexts()).join('\n');
 assert.match(outpostRows,/愤怒主蓝图\s*14.29%/);
 assert.match(outpostRows,/额外赋能池 · 主要·压缩\s*25.00%/);
 assert.doesNotMatch(outpostRows,/Sirius & Orion 主蓝图|骄傲/);
 assert.match(await outpost.innerText(),/独立原表记录[\s\S]*同版 PC Update 43[\s\S]*Sirius & Orion 主蓝图\s+14.29%/);
 await page.screenshot({path:output+'/outpost-desktop.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});
 await outpost.getByRole('link',{name:'猩红天赋',exact:true}).click();
 await page.getByRole('heading',{name:'猩红天赋',exact:true}).waitFor();
 assert.match(await outpost.innerText(),/完成火山石天使号前哨战获得/);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await page.screenshot({path:output+'/outpost-talent-mobile.png',fullPage:true});
 await page.setViewportSize({width:1440,height:900});
 await outpost.getByRole('link',{name:'Hunhow',exact:true}).click();
 await page.getByRole('heading',{name:'Hunhow',exact:true}).waitFor();
 assert.equal(await page.locator('#list [aria-current="page"]').innerText(),'Hunhow');
 assert.match(await outpost.innerText(),/主蓝图 275 个天赋.*各 90 个/);
 assert.match(await outpost.innerText(),/全部兑换需要 270 个天赋/);
 await page.screenshot({path:output+'/pontis-shop-desktop.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});
 await page.locator('#q').fill('赤毒女巫号 密室');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'嗜血头环',exact:true}).waitFor();
 assert.match(await outpost.innerText(),/5 台控制台/);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await page.screenshot({path:output+'/karotic-mobile.png',fullPage:true});
 await outpost.getByRole('link',{name:'赤毒女巫号',exact:true}).click();
 await page.getByRole('heading',{name:'赤毒女巫号',exact:true}).waitFor();
 await page.setViewportSize({width:1440,height:900});

 await page.locator('#q').fill('至日广场 C 轮');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'舞台防御',exact:true}).waitFor();
 const stage=page.locator('#answer');
 assert.match(await stage.innerText(),/第 12 波完成后首次结算 C 轮/);
 const stageRewards=stage.locator('.table-row');
 assert.equal(await stageRewards.count(),24);
 assert.equal(await stageRewards.filter({hasText:/Temple 主蓝图.*Rotation C.*4\.23%/}).count(),1);
 assert.equal(await stageRewards.filter({hasText:/4\.58%|12\.50%/}).count(),0);
 await page.screenshot({path:output+'/stage-defense-desktop.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});
 await stage.getByRole('link',{name:'弗莱尔',exact:true}).click();
 await page.getByRole('heading',{name:'弗莱尔',exact:true}).waitFor();
 assert.match(await stage.innerText(),/195 个律动心弦.*各 65 个/);
 assert.match(await stage.innerText(),/120 个律动心弦.*各 60 个/);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await page.screenshot({path:output+'/flare-memorabilia-mobile.png',fullPage:true});
 await page.goBack();
 await page.getByRole('heading',{name:'舞台防御',exact:true}).waitFor();
 await stage.getByRole('link',{name:'炽蛇军尖啸者',exact:true}).click();
 await page.getByRole('heading',{name:'炽蛇军尖啸者',exact:true}).waitFor();
 assert.equal(await stage.locator('.table-row').filter({hasText:/100\.00%.*12\.50%/}).count(),8);
 await page.setViewportSize({width:1440,height:900});

 await page.locator('#q').fill('布鲁图斯');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'扬升',exact:true}).waitFor();
 const ascension=page.locator('#answer');
 assert.match(await ascension.innerText(),/3 个姐妹信标/);
 const completion=ascension.locator('.table-row');
 assert.equal(await completion.count(),15);
 const rewardText=(await completion.allInnerTexts()).join('\n');
 assert.match(rewardText,/Jade 机体蓝图\s*4.63%/);
 assert.doesNotMatch(rewardText,/次要·筑垒|Jade 主蓝图/);
 await page.screenshot({path:output+'/ascension-desktop.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});
 await ascension.getByRole('link',{name:'次要·筑垒',exact:true}).click();
 await page.getByRole('heading',{name:'次要·筑垒',exact:true}).waitFor();
 assert.match(await ascension.innerText(),/普通.*33\.00%.*池内概率\s+20\.00%/);
 assert.match(await ascension.innerText(),/钢铁之路.*100\.00%.*池内概率\s+20\.00%/);
 assert.doesNotMatch(await ascension.innerText(),/Mod Drop Chance/);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await page.screenshot({path:output+'/ascension-arcane-mobile.png',fullPage:true});
 await page.goBack();
 await page.getByRole('heading',{name:'扬升',exact:true}).waitFor();
 await ascension.getByRole('link',{name:'不稳定微粒',exact:true}).click();
 await page.getByRole('heading',{name:'不稳定微粒',exact:true}).waitFor();
 assert.match(await ascension.innerText(),/兽之腹.*活动货币/);
 await page.setViewportSize({width:1440,height:900});

 await page.locator('#q').fill('护盾门');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'护盾保险',exact:true}).waitFor();
 const shields=page.locator('#answer');
 assert.match(await shields.innerText(),/1,150 点护盾时，达到 2.5 秒上限/);
 assert.match(await shields.innerText(),/满护盾被打空时提供 1.33 秒；破盾前未回满时/);
 assert.match(await shields.innerText(),/腐朽龙钥时，护盾保险的持续时间上限是 0.33 秒/);
 await page.screenshot({path:output+'/shield-gating-desktop.png',fullPage:true});
 await shields.getByRole('link',{name:'催化护盾',exact:true}).click();
 await page.getByRole('heading',{name:'催化护盾',exact:true}).waitFor();
 await page.setViewportSize({width:390,height:844});
 await page.goBack();
 await page.getByRole('heading',{name:'护盾保险',exact:true}).waitFor();
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await page.screenshot({path:output+'/shield-gating-mobile.png',fullPage:true});
 await page.setViewportSize({width:1440,height:900});

 await page.locator('#q').fill('Tau 荣誉称号');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'荣誉称号',exact:true}).waitFor();
 assert.match(await page.locator('#answer').innerText(),/暂停菜单.*个人档案/);
 await page.getByRole('link',{name:'佩里塔昆虫学家',exact:true}).click();
 await page.getByRole('heading',{name:'佩里塔昆虫学家',exact:true}).waitFor();
 assert.match(await page.locator('#answer').innerText(),/世界播种器绿洲.*卡图拉斯特.*裂刃部落声望/);
 await page.screenshot({path:output+'/honoria-desktop.png',fullPage:true});
 await page.goBack();
 await page.getByRole('heading',{name:'荣誉称号',exact:true}).waitFor();
 await page.setViewportSize({width:390,height:844});
 await page.getByRole('link',{name:'打卡了',exact:true}).click();
 await page.getByRole('heading',{name:'打卡了',exact:true}).waitFor();
 assert.match(await page.locator('#answer').innerText(),/万生巢 90-BF.*维亚坦.*熔城联盟声望/);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await page.screenshot({path:output+'/honoria-mobile.png',fullPage:true});
 await page.setViewportSize({width:1440,height:900});

 await page.locator('#q').fill('裂刃部落 5 级');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'裂刃部落',exact:true}).waitFor();
 const tribute=await page.locator('#answer').innerText();
 assert.match(tribute,/4 级声望达到 99,000.*六种珍稀标本各 1 份、75 份提纯拉沙利和 200,000 位元币/);
 assert.match(tribute,/拉沙利鞘翅虫.*拉沙利胡蜂/);
 assert.match(tribute,/完成《Tau》及佩里塔歼灭/);
 await page.screenshot({path:output+'/cleaving-glaive-desktop.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});
 await page.getByRole('link',{name:'卡图拉斯特',exact:true}).click();
 await page.getByRole('heading',{name:'卡图拉斯特',exact:true}).waitFor();
 assert.match(await page.locator('#answer').innerText(),/5、10、15 个/);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await page.screenshot({path:output+'/catulast-mobile.png',fullPage:true});
 await page.getByRole('link',{name:'佩里塔昆虫学家',exact:true}).click();
 await page.getByRole('heading',{name:'佩里塔昆虫学家',exact:true}).waitFor();
 await page.goBack();
 await page.getByRole('heading',{name:'卡图拉斯特',exact:true}).waitFor();
 await page.setViewportSize({width:1440,height:900});

 await page.goto(base+'#entry/frame-atlas?filter=dojo');
 await page.locator('#answer a[aria-current]').filter({hasText:'道场整套'}).waitFor();
 assert.equal(await page.locator('#answer a[href="#entry/loki"]').count(),0);
 await page.goto(base+'#entry/loki?piece=loki');
 const market=page.locator('details[data-piece="loki"][open]');
 await market.waitFor();
 assert.match(await market.innerText(),/\d[\d,]* 现金/);
 await page.getByRole('link',{name:'全部用料',exact:true}).click();
 await page.getByText('制作费及用时',{exact:true}).waitFor({state:'detached'});
 assert.match(await page.locator('#answer').innerText(),/70,000 现金/);

 await page.goto(base);
 await page.locator('#q').fill('Brysko 系统蓝图');
 await page.locator('#q').press('Enter');
 const bryskoPart=page.locator('details[data-piece][open]').filter({hasText:'Brysko Systems Blueprint'});
 await bryskoPart.waitFor();
 const bryskoPiece=await bryskoPart.getAttribute('data-piece');
 const bryskoShare=base+'#entry/brysko?piece='+bryskoPiece;
 assert.equal(page.url(),bryskoShare);
 assert.equal(await bryskoPart.getByRole('link',{name:'万生巢系统奖励预览 · 8 项逐项核对',exact:true}).count(),1);
 await page.reload();
 await bryskoPart.waitFor();
 assert.equal(await page.locator('#q').inputValue(),'');
 assert.equal(page.url(),bryskoShare);
 await page.goto(base);
 await page.locator('#q').fill('Brysko');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'Brysko',exact:true}).waitFor();
 assert.equal(new URL(page.url()).hash,'#entry/brysko');
 assert.equal(await page.locator('details[data-piece][open]').count(),0);

 await page.goto(base+'#entry/3f8de4cd963e3cd7?piece=3f8de4cd963e3cd7');
 const sirius=page.locator('details[data-piece="3f8de4cd963e3cd7"][open]');
 await sirius.waitFor();
 assert.equal(await page.locator('#q').inputValue(),'');
 assert.match(await page.locator('#list [aria-current="page"]').innerText(),/Sirius & Orion/);
 const siriusSources=sirius.locator('.candidate-panel').filter({hasText:'逐条证据'});
 assert.equal(await siriusSources.locator('a').count(),4);
 assert.equal(await siriusSources.getByRole('link',{name:'国际服 PC 官方掉落表 · 2026-12-16',exact:true}).count(),1);
 assert.equal(await siriusSources.getByRole('link',{name:'DE Update 43 · 收件箱奖励与渡界之塔兑换',exact:true}).count(),1);
 assert.equal(await siriusSources.getByRole('link',{name:'DE Hotfix 43.0.3 · 连续任务重复蓝图修复记录',exact:true}).count(),1);
 assert.equal(await siriusSources.getByRole('link',{name:'英文 Wiki 获取条目 · 固定修订 2795770',exact:true}).count(),1);
 assert.match(await sirius.innerText(),/DE 官方 PC 表.*14\.29%/);
 assert.match(await sirius.innerText(),/275 个翠绿天赋或 275 个猩红天赋/);
 assert.equal(await siriusSources.getByRole('link',{name:'渡界之塔双币兑换项实录',exact:true}).count(),0);
 assert.equal(await siriusSources.getByRole('link',{name:'火山石天使号主蓝图 · 首发奖励异常期间的玩家报告',exact:true}).count(),0);
 await page.screenshot({path:output+'/sirius.png',fullPage:true});
 await page.goto(base+'#entry/0bff92f9347b6671');
 const nekros=page.locator('details[data-piece="0bff92f9347b6671"][open]');
 await nekros.waitFor();
 assert.equal(await nekros.locator('details[data-archive]').count(),1);
 assert.equal(await nekros.locator('details[data-archive]').evaluate(x=>x.open),false);

 await page.locator('#q').fill('Yareli 主蓝图 道场');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'获取条件不匹配'}).waitFor();
 assert.match(await page.locator('#answer').innerText(),/主蓝图来自《驭浪者》/);
 await page.locator('#q').fill('id:nightwalk');
 await page.locator('#q').press('Enter');
 await page.getByRole('heading',{name:'熔城夜游',exact:true}).waitFor();

 await page.getByRole('button',{name:'维基索引'}).click();
 await page.locator('#q').fill('Dark Split-Sword');
 await page.locator('#q').press('Enter');
 await page.waitForFunction(()=>location.pathname.endsWith('/w/Dark_Split-Sword')||!!document.querySelector('#list a[href*="/w/Dark_Split-Sword?"]'));
 assert.ok(headers.includes(pathFor(boot.history[0])));
 await page.goto(base+'#wiki/1013823');
 await page.locator('#answer a[href$="/w/Maneuvers?oldid=2760507#Bullet%20Jump"]').waitFor();
 await page.locator('#answer a[href$="/w/Maneuvers?oldid=2760507#Bullet%20Jump"]').click();
 await page.waitForFunction(()=>!!document.querySelector('#answer a[href$="#Bullet%20Jump"]'));
 assert.deepEqual(errors,[]);
 await page.close();

 const recoveryContext=await browser.newContext();
 const recovery=await recoveryContext.newPage();
 await recovery.goto(base+'#entry/artifact-lorak');
 await recovery.getByRole('heading',{name:'落书',exact:true}).waitFor();
 await recovery.getByRole('link',{name:'玛丽·勒鲁',exact:true}).click();
 await recovery.getByRole('heading',{name:'玛丽·勒鲁',exact:true}).waitFor();
 await recoveryContext.setOffline(true);
 await recovery.getByRole('link',{name:'落书',exact:true}).click();
 await recovery.getByRole('heading',{name:'落书',exact:true}).waitFor();
 await recovery.getByRole('link',{name:'Tauron 打击',exact:true}).click();
 await recovery.getByRole('heading',{name:'暂时无法载入资料',exact:true}).waitFor();
 assert.equal(await recovery.getByRole('heading',{name:'落书',exact:true}).count(),0);
 await recoveryContext.setOffline(false);
 await recovery.getByRole('button',{name:'重试',exact:true}).click();
 await recovery.getByRole('heading',{name:'Tauron 打击',exact:true}).waitFor();
 await recoveryContext.close();

 const foundry=await (await fetch(new URL(boot.foundry[0],base))).json();
 const audit=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
 let pieces=0, archivePieces=0, evidenceLinks=0, visibleRows=0;
 await audit.goto(base);
 await audit.locator('#list a').first().waitFor();
 await audit.locator('#q').fill('Ren Hypercore');
 await audit.locator('#q').press('Enter');
 await audit.getByRole('heading',{name:'人格超核',exact:true}).waitFor();
 assert.match(await audit.locator('#answer').innerText(),/回忆：指节使\s*· Rotation B\s+100\.00%/);
 assert.equal(await audit.getByRole('link',{name:'有罪之人',exact:true}).count(),0);
 assert.equal(await audit.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await audit.screenshot({path:output+'/recall-resource-mobile.png',fullPage:true});
 await audit.getByRole('link',{name:'玛丽·勒鲁',exact:true}).click();
 await audit.getByRole('heading',{name:'玛丽·勒鲁',exact:true}).waitFor();
 assert.equal(await audit.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await audit.screenshot({path:output+'/marie-mobile.png',fullPage:true});
 for(const [owner,parts] of Object.entries(foundry.frames)){
  for(const part of parts){
   const route='#entry/'+encodeURIComponent(owner)+'?piece='+encodeURIComponent(part.entry);
   await audit.evaluate(hash=>{location.hash=hash},route);
   const detail=audit.locator('details[data-piece="'+part.entry+'"][open]');
   await detail.waitFor();
   const archive=part.drops.filter(row=>row.archive).length;
   assert.equal(await detail.locator('details[data-archive] .table-row').count(),archive,part.entry);
   assert.equal(await detail.locator('details[data-archive][open]').count(),0,part.entry);
   assert.equal(await detail.locator('.table-row:visible').count(),part.drops.length-archive,part.entry);
   if(archive)archivePieces++;
   if(part.evidence?.length){
    const links=detail.locator('.candidate-panel').filter({hasText:'逐条证据'}).locator('a');
    assert.equal(await links.count(),part.evidence.length,part.entry);
    evidenceLinks+=part.evidence.length;
   }
   visibleRows+=part.drops.length-archive;
   pieces++;
  }
 }
 assert.equal(pieces,273);
 await audit.close();

 const rows=[];
 for(const profile of [
  {name:'desktop-loopback',width:1440,height:900,rounds:5},
  {name:'mobile-emulation',width:390,height:844,rounds:6,cpu:4,latency:150,down:1250000},
 ]){
  for(let i=0;i<profile.rounds;i++){
   const ctx=await browser.newContext({viewport:{width:profile.width,height:profile.height},isMobile:!!profile.cpu,hasTouch:!!profile.cpu});
   const p=await ctx.newPage();
   let bytes=0;
   p.on('response',res=>{bytes+=Number(res.headers()['content-length']??0)});
   await p.addInitScript(()=>{
    window.sample={lcp:null,shift:0};
    const startSearch=e=>{
     if(e.target.id!=='q')return;
     if(e.type==='input'&&e.isComposing)return;
     window.searchProbe={query:e.target.value,start:performance.now(),dom:null,frame:null};
    };
    document.addEventListener('input',startSearch,true);
    document.addEventListener('compositionend',startSearch,true);
    addEventListener('DOMContentLoaded',()=>{
     new MutationObserver(()=>{
      const probe=window.searchProbe;
      if(!probe||probe.dom!==null)return;
      probe.dom=performance.now()-probe.start;
      requestAnimationFrame(()=>requestAnimationFrame(()=>{
       probe.frame=performance.now()-probe.start;
      }));
     }).observe(document.getElementById('list'),{childList:true});
    });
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
   const search=[],domSearch=[],cases=[];
   for(const [name,expected] of [['熔城线报','熔城线报'],['初代缸体','初代缸体'],['穿骨传染','万生巢 90-BF 前注'],['夜游','熔城夜游']]){
    await p.evaluate(()=>performance.mark('input-start'));
    await p.locator('#q').fill(name);
    await p.waitForFunction(v=>document.querySelector('#list')?.textContent.includes(v),expected);
    search.push(await p.evaluate(()=>performance.now()-performance.getEntriesByName('input-start').at(-1).startTime));
    const renderTime=await p.evaluate(()=>window.searchProbe.dom);
    assert.equal(typeof renderTime,'number');
    domSearch.push(renderTime);
   }
   const measure=async (kind,query,target,heading)=>{
    await p.locator('#q').fill(query);
    await p.waitForFunction(({query,target,heading})=>{
     const probe=window.searchProbe;
     if(probe?.query!==query||probe.frame===null)return false;
     if(target&&!document.querySelector('#list a[href="'+target+'"]'))return false;
     return !heading||document.querySelector('#answer h2')?.textContent===heading;
    },{query,target,heading});
    const {dom,frame}=await p.evaluate(()=>window.searchProbe);
    cases.push({kind,dom,frame});
   };
   await measure('mixed-language','Cyte-09 机体蓝图','#entry/f3f057078e254402');
   await measure('substring','熔城夜','#entry/nightwalk');
   await measure('constraint-conflict','Yareli 主蓝图 道场',null,'获取条件不匹配');
   await measure('exact-after-conflict','Loki 主蓝图','#entry/loki');
   await measure('long-empty','不存在的物品'.repeat(25),null,'没有匹配结果');
   await measure('before-clearing','夜游','#entry/nightwalk');
   await measure('clear-input','',null,'搜索 Warframe 词条');
   await p.evaluate(()=>{
    const q=document.getElementById('q');
    q.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));
    q.value='还在拼音输入中';
    q.dispatchEvent(new InputEvent('input',{bubbles:true,isComposing:true}));
   });
   assert.equal(await p.locator('#answer h2').innerText(),'搜索 Warframe 词条');
   await p.evaluate(()=>{
    const q=document.getElementById('q');
    q.value='夜游';
    q.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true,data:'夜游'}));
   });
   await p.waitForFunction(()=>window.searchProbe?.query==='夜游'&&window.searchProbe.frame!==null&&
     !!document.querySelector('#list a[href="#entry/nightwalk"]'));
   const ime=await p.evaluate(()=>window.searchProbe);
   await p.evaluate(()=>{
    const q=document.getElementById('q');
    for(const text of ['熔城夜游以外的短词','']){
     q.value=text;
     q.dispatchEvent(new InputEvent('input',{bubbles:true}));
    }
   });
   await p.waitForFunction(()=>window.searchProbe?.query===''&&window.searchProbe.frame!==null&&
     document.querySelector('#answer h2')?.textContent==='搜索 Warframe 词条');
   const rapidClear=await p.evaluate(()=>window.searchProbe);
   await p.locator('#q').fill('夜游');
   await p.locator('#q').press('Enter');
   await p.getByRole('heading',{name:'熔城夜游',exact:true}).waitFor();
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   if(i===0)await p.screenshot({path:output+'/'+profile.name+'.png',fullPage:true});
   rows.push({profile:profile.name,round:i+1,...initial,search,domSearch,cases,
    simulatedEvents:{composition:{dom:ime.dom,frame:ime.frame},rapidClear:{dom:rapidClear.dom,frame:rapidClear.frame}}});
   await ctx.close();
  }
 }
 const result={version:boot.version,build,evidence:output,browser:browser.version(),base,
  functional:{homeOnlySearch:true,detailsFetchedOnSelection:true,corruptShardRejectedAndRetried:true,
   openSessionOfflineRecovery:true,
   browserBackAndForward:true,historyFetchedOnRequest:true,missionPool:true,bountyParts:true,
   recallEntryAndPool:true,recallMaterialAndGuilty:true,marieAndArtifact:true,honoriaRoutes:true,cleavingGlaiveTribute:true,shieldGating:true,ascension:true,
   outpostPools:true,pontisShopAndSecret:true,stageDefenseEvidence:true,
   foundryFilterAndBill:true,foundryProvenanceAndArchive:true,exactIdAndConflict:true,
   historicalRedirectAnchor:true},foundry:{pieces,archivePieces,evidenceLinks,visibleRows},rows};
 await writeFile(output+'/browser.json',JSON.stringify(result,null,2));
 console.log(JSON.stringify(result));
}finally{await browser.close()}
