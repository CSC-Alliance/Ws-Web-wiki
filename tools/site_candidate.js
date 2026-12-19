const $=id=>document.getElementById(id);
const box=$('answer'), input=$('q'), list=$('list');
const escapeText=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const loaded=new Map();
const utf8=new TextDecoder('utf-8',{fatal:true});
let model, words, historyPages, byId, historyById, historyByTitle, historyScope=false, choices=[], shown=40, serial=0, inComposition=false, timer;
let retry;

function appBase(){
 const pathname=location.pathname;
 const marker=pathname.indexOf('/w/');
 if(marker>=0)return pathname.slice(0,marker+1);
 const directory=pathname.replace(/index\.html$/,'');
 return directory.endsWith('/')?directory:directory.slice(0,directory.lastIndexOf('/')+1);
}
function wikiTitlePath(title){
 return title.replaceAll(' ','_').split('/').map(part=>encodeURIComponent(part).replace(/%3A/gi,':')).join('/');
}
function routeFromLocation(){
 const hash=location.hash.slice(1);
 if(/^(?:entry|search|history|wiki)\//.test(hash)){
  if(!hash.startsWith('wiki/')&&location.pathname.includes('/w/'))history.replaceState(history.state,'',appBase()+location.hash);
  return hash;
 }
 const marker=location.pathname.indexOf('/w/');
 if(marker<0)return hash;
 let title;
 try{title=location.pathname.slice(marker+3).split('/').map(decodeURIComponent).join('/')}catch{return 'wiki-path/%';}
 let section='';
 try{section=decodeURIComponent(hash)}catch{section=hash}
 return 'wiki-path/'+encodeURIComponent(title)+(section?'?section='+encodeURIComponent(section):'');
}

async function read(spec,reload=false){
 const [path,bytes,sha]=spec;
 if(loaded.has(path))return loaded.get(path);
 const reading=(async()=>{
  const response=await fetch(appBase()+path,{credentials:'omit',cache:reload?'reload':'default',signal:AbortSignal.timeout(12000)});
  if(!response.ok)throw new Error('HTTP '+response.status);
  const raw=await response.arrayBuffer();
  if(raw.byteLength!==bytes)throw new Error('length');
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),n=>n.toString(16).padStart(2,'0')).join('');
  if(hash!==sha)throw new Error('integrity');
  return JSON.parse(utf8.decode(raw));
 })();
 loaded.set(path,reading);
 try{return await reading}catch(error){loaded.delete(path);throw error}
}

function status(title,body='',again){
 retry=again;
 box.setAttribute('aria-busy',String(!body));
 box.innerHTML='<div class="empty"><h2>'+escapeText(title)+'</h2><p>'+escapeText(body)+'</p>'+
  (again?'<button data-retry>重试</button>':'')+'</div>';
}
function href(kind,key,params){
 if(kind==='wiki'&&historyPages?.[key]){
  const [title,revision,,,defaultAnchor]=historyPages[key];
  const section=new URLSearchParams(params).get('section')||defaultAnchor;
  return appBase()+'w/'+wikiTitlePath(title)+'?oldid='+encodeURIComponent(revision)+(section?'#'+encodeURIComponent(section):'');
 }
 const options=new URLSearchParams(params).toString();
 return '#'+kind+'/'+encodeURIComponent(key)+(options?'?'+options:'');
}
function link(kind,key,label,params,current=false){
 return '<a href="'+escapeText(href(kind,key,params))+'"'+(current?' aria-current="page"':'')+'>'+escapeText(label)+'</a>';
}
function heading(title,body){return body?'<section class="candidate-panel"><h3>'+escapeText(title)+'</h3>'+body+'</section>':''}
function cell(name,value){
 return '<div class="cell"><b>'+escapeText(name)+'</b><span>'+escapeText(value)+'</span></div>';
}
function textList(items){
 return '<ul class="fact-list">'+items.map(item=>'<li>'+escapeText(item)+'</li>').join('')+'</ul>';
}
function external(url,label=url){
 if(typeof url!=='string'||!url.startsWith('https://'))return escapeText(label);
 return '<a href="'+escapeText(url)+'" target="_blank" rel="noopener noreferrer">'+escapeText(label)+'</a>';
}
const eventSources={
 '/zh-hans/news/dog-days-2026':'DE · 三伏天 2026',
 '/en/news/kanikuly-2024':'DE · 三伏天击杀与助攻奖励',
 '/topic/1518944/':'DE · 三伏天 2026 档期与警报',
 '/topic/1465469/':'DE · 三伏天 2025 价格调整',
 '/zh-hans/news/operatsiya-aloe-kope-ru':'DE · 猩红之矛简中公告',
 '/topic/1181437-scarlet-spear-1-week-later-top-items/':'DE · 猩红之矛延长日期',
 '/zh-hans/news/operacao-veneno-orphixiano':'DE · 奥影之毒简中公告',
 '/en/news/operation-orphix-venom':'DE · 奥影之毒 PC 档期',
 '/zh-hans/news/operation-gargoyles-cry':'DE · 合成兽像的悲鸣简中公告',
 '/topic/1375452-operation-gargoyles-cry-has-concluded/':'DE · 合成兽像的悲鸣玩法',
 '/topic/1375452-operation-gargoyles-cry-has-concluded/page/7/':'DE · 任务结束与商店关闭',
 '/topic/1405885/':'DE · 兽之腹首期延期',
 '/en/news/operation-belly-of-the-beast':'DE · 兽之腹 2025',
 '/zh-hans/news/torna-loperazione-belly-of-the-beast':'DE · 兽之腹 2026',
 '/zh-hans/news/devstream-193':'DE · 安魂遗物改版（简中）',
 '/zh-hans/news/lich-sistemi-nedir':'DE · 玄骸与安魂遗物（简中）',
};
function sourceTitle(url){
 if(typeof url!=='string'||!url.startsWith('https://'))return url;
 const site=new URL(url);
 if((site.hostname==='www.warframe.com'||site.hostname==='forums.warframe.com')&&eventSources[site.pathname]){
  return eventSources[site.pathname];
 }
 if(site.hostname==='progametalk.com'&&site.pathname==='/warframes/operation-gargoyles-cry-event/')return '同期攻略 · 兽像货单';
 if(site.hostname==='warplantool.com'&&site.pathname==='/activities/belly-of-the-beast')return 'Warplan · 兽之腹 2026 货单';
 if(site.hostname==='www.reddit.com'&&site.pathname.startsWith('/r/Warframe/comments/1ijasjj/'))return '社区存档 · 兽之腹复刻调价';
 if(site.hostname==='github.com'&&site.pathname.startsWith('/420gaming420/wf-wiki-module-data/blob/')&&site.pathname.endsWith('/json/Module-Vendors-data.json'))return '英文 Wiki · 锁定商人模块';
 if(site.hostname==='github.com'&&site.pathname.startsWith('/420gaming420/wf-wiki-module-data/blob/')&&site.pathname.endsWith('/json/Module-Honorias-data.json'))return '英文 Wiki · 锁定称号模块';
 const patch=site.pathname.match(/\/patch-notes\/pc\/(\d+(?:-\d+)+)$/);
 if(site.hostname==='www.warframe.com'&&patch){
  const locale={'zh-hans':'简中',en:'英文'}[site.pathname.split('/')[1]];
  return 'DE PC '+patch[1].replaceAll('-','.')+(locale?' · '+locale:'');
 }
 if(site.hostname==='forums.warframe.com')return 'DE 论坛公告';
 if(site.hostname==='www.warframe.com'&&site.pathname==='/droptables')return 'DE 官方掉落表';
 if(site.hostname==='www.youtube.com'&&site.pathname==='/watch')return '公开游戏实录';
 const exportName=site.pathname.match(/\/Export(Resources|Recipes|Customs|RelicArcane)_(en|zh)\.json!/);
 if(site.hostname==='content.warframe.com'&&exportName){
  const kinds={Resources:'物品',Recipes:'配方',Customs:'外观',RelicArcane:'遗物与赋能'};
  return 'DE '+kinds[exportName[1]]+'导出 · '+(exportName[2]==='zh'?'简中':'英文');
 }
 if(site.hostname==='wiki.warframe.com'){
  const title={'/w/Marie':'玛丽的轮换商店','/w/Tektolyst_Artifact':'工匠使文物',
   '/w/The_Perita_Rebellion':'佩里塔叛乱','/w/The_Guilty':'有罪之人','/w/Dog_Days':'三伏天货单',
   '/w/Redeemer_Abysso_Skin':'救赎者深渊外观','/w/Redeemer_Pyrus_Skin':'救赎者烈焰外观',
   '/w/Operation%3A_Gargoyle%27s_Cry':'兽像货单','/w/Operation%3A_Belly_of_the_Beast':'兽之腹历次档期',
   '/w/Arcane_Healing':'赋能·复原物品页','/w/Arcane_Resistance':'赋能·抗毒物品页',
   '/w/Kuva_Siphon':'赤毒虹吸器与洪潮','/w/Void_Relic':'安魂裂缝与遗物规则',
   '/w/Requiem_Eterna':'安魂永恒遗物','/w/Palladino':'Palladino 商店',
   '/w/Requiem_Ultimatum':'安魂通牒','/w/The_Steel_Path':'钢铁之路指南',
   '/w/Steel_Essence':'钢铁精华与 Teshin 货单','/w/Honoria':'荣誉称号'}[site.pathname];
  return title?'英文 Wiki · '+title:'英文 WARFRAME Wiki';
 }
 return site.hostname;
}
function table(rows){
 return rows.map(([name,percent])=>'<div class="table-row"><span>'+escapeText(name)+'</span><b>'+escapeText(percent)+'%</b></div>').join('');
}
function pools(map,selected){
 return Object.entries(map??{}).map(([stage,rows])=>
  '<details data-pool="'+escapeText(stage)+'"'+(stage===selected||stage==='single'?' open':'')+'><summary>'+escapeText(stage==='single'?'结算奖励':stage+' 池')+'</summary>'+
  table(rows.map(([zh,,rate])=>[zh,rate]))+'</details>').join('');
}
function drops(rows){
 return table(rows.map(r=>{
  const chance=r.gate?.match(/^(?:Mod|Resource|Additional Item) Drop Chance: ([0-9]+(?:\.[0-9]+)?%)$/)?.[1];
  const gate=r.gate?(chance?'进入奖励池 '+chance:'进入奖励池条件 '+r.gate):'';
  return [[r.display??r.origin,r.stageLabel??r.stage,r.quantity>1?'×'+Number(r.quantity).toLocaleString('zh-CN'):'',gate,
   r.gate?'池内概率':''].filter(Boolean).join(' · '),r.percent];
 }));
}
function sourceBlock(entry,sourceIndex){
 const ids=new Set([...(entry.sources??[]),...(entry.details?.sources??[]),...(entry.details?.rotation?.sources??[]),...(entry.reading?.sources??[]),
  ...(entry.rows??[]).flatMap(r=>r.sources??[])]);
 if(entry.details?.knownIssue?.source)ids.add(entry.details.knownIssue.source);
 if(entry.tip?.url)ids.add(entry.tip.url);
 const seen=new Set();
 const body=[...ids].filter(key=>{
  const url=sourceIndex[key]?.url??key;
  if(seen.has(url))return false;
  seen.add(url);return true;
 }).map(key=>{
  const source=sourceIndex[key];
  const wikiLabels={'wiki-mission-rewards':'英文 Wiki · 任务奖励规则','wiki-survival':'英文 Wiki · 生存','wiki-missions-data':'英文 Wiki · 任务数据','wiki-ooid':'英文 Wiki · 卵石','wiki-coral':'英文 Wiki · 珊瑚石','wiki-basalt':'英文 Wiki · 玄武岩','wiki-mayhem':'英文 Wiki · 作乱固定修订'};
  return source?external(source.url,wikiLabels[key]||key)+(source.revision?' <small>修订 '+escapeText(source.revision)+'</small>':''):
   external(key,sourceTitle(key));
 });
 return heading('来源',body.length?'<ul class="fact-list">'+body.map(line=>'<li>'+line+'</li>').join('')+'</ul>':'');
}

function rotationView(rotation){
 if(!rotation)return '';
 const steps=rotation.pattern.map((stage,index)=>{
  const point=rotation.milestones[index];
  return '<li class="rotation-step"><span class="rotation-round">'+String(index+1).padStart(2,'0')+'</span>'+
   '<span class="rotation-pool">'+escapeText(stage)+'</span><span class="rotation-copy"><b>'+escapeText(point.when)+'</b><small>'+escapeText(point.label)+'</small></span></li>';
 }).join('');
 return '<ol class="rotation-track" aria-label="A、A、B、C 四次奖励结算">'+steps+'</ol>'+
  (rotation.condition?'<p class="rotation-condition">'+escapeText(rotation.condition)+'</p>':'')+
  '<p class="rotation-evidence">'+escapeText(rotation.basisNote)+' '+escapeText(rotation.cycleNote)+'</p>';
}

function foundryView(entry,foundry,params){
 if(!foundry)return '';
 if(entry.id==='frame-atlas'){
  const requested=params.get('filter');
  const filter=Object.hasOwn(foundry.filters,requested)?requested:'all';
  const filtered=Object.keys(foundry.frames)
   .filter(id=>byId.has(id)&&(filter==='all'||foundry.plans[id].filters.includes(filter)))
   .sort((a,b)=>byId.get(a)[2].localeCompare(byId.get(b)[2],'en'));
  const links=foundry.order.map(k=>link('entry',entry.id,foundry.filters[k],{filter:k},k===filter));
  return heading('战甲与主蓝图','<div class="links" aria-label="获取方式">'+links.join('')+
   '</div><p class="note">'+filtered.length+' 套 · 按英文名排列</p><div class="links">'+
   filtered.map(id=>link('entry',id,byId.get(id)[1])).join('')+'</div>');
 }
 const owner=entry.family;
 const parts=foundry.frames[owner]??[];
 const plan=foundry.plans[owner];
 const requested=params.get('piece')??(entry.id!==owner?entry.id:'overview');
 const piece=requested==='bill'||parts.some(p=>p.entry===requested)?requested:'overview';
 const picker=[['overview','整套'],...parts.map(p=>[p.entry,p.label]),['bill','全部用料']];
 const buttons='<div class="links" aria-label="蓝图与用料">'+
  picker.map(([id,label])=>link('entry',owner,label,{piece:id},piece===id)).join('')+'</div>';
 if(piece==='bill'){
  return heading('蓝图与材料',buttons+cell('整套制作费用',plan.credits.toLocaleString('zh-CN')+' 现金')+
   '<p class="note">含主蓝图和各部件的制作费，未计入蓝图购买及加速。</p>'+
   textList(plan.materials.map(m=>m.zh+' ×'+m.quantity)));
 }
 return heading('蓝图与材料',buttons+parts.map(part=>{
  const name=part.parent?part.label+'蓝图':part.label;
  const rules=part.routes.map(k=>foundry.rules[k]);
  const original=part.drops.filter(row=>!row.archive);
  const past=part.drops.filter(row=>row.archive);
  const conditions=rules.map(r=>cell(foundry.kinds[r.kind],foundryRuleText(r))+
   '<div class="links">'+external(r.source,sourceTitle(r.source))+'</div>');
  return '<details data-piece="'+escapeText(part.entry)+'"'+(piece===part.entry?' open':'')+'><summary>'+escapeText(name)+'</summary>'+
   '<p lang="en">'+escapeText(part.reward)+'</p>'+
   (part.caution?'<p class="caution">'+escapeText(part.caution)+'</p>':'')+conditions.join('')+
   (part.evidence?.length?heading('逐条证据','<div class="links">'+part.evidence.map(e=>external(e.url,e.label)).join('')+'</div>'):'')+
   (original.length?heading('掉落原表',drops(original)): '')+
   (past.length?'<details data-archive><summary>历史及活动记录</summary><p class="note">开放状态以游戏内入口为准。</p>'+drops(past)+'</details>':'')+
   cell('制作费及用时',part.credits.toLocaleString('zh-CN')+' 现金 · '+(part.seconds/3600)+' 小时')+
   textList(part.materials.map(m=>m.zh+' ×'+m.quantity))+'</details>';
 }).join(''));
}
function bounties(rows){
 return rows.map(([part,hub,en,tiers])=>'<details><summary>'+escapeText(part+' · '+hub)+'</summary>'+
  '<p lang="en">'+escapeText(en)+'</p><p class="note">最终阶段 · 原表等级。接取等级请以游戏内面板为准。</p>'+
  table(tiers.map(([level,rate,block,pos])=>[level+' 级 · DE '+block+' 块 '+pos+' 行',rate]))+'</details>').join('');
}
function recalls(entry,paths,params){
 if(!paths.length)return '';
 const expected=params.get('recall');
 const active=paths.find(path=>path.key===expected)??paths[0];
 const stage=params.get('pool');
 const tabs=paths.map(path=>link('entry',entry.id,path.zh,{recall:path.key,pool:stage??'B'},path===active));
 return '<div class="links" aria-label="选择回忆">'+tabs.join('')+'</div>'+
  '<p class="note">DE 原表入口 '+escapeText(active.origin)+'</p>'+pools(active.pools,stage??'B');
}
function article(entry,sourceIndex,foundry,params){
 const d=entry.details??{}, r=entry.reading??{};
 const rows=(r.steps??[]).concat([...(entry.rows??[]).map(x=>[x.title,x.value]),...(d.how?[['玩法',d.how]]:[]),...(d.note?[['说明',d.note]]:[])]);
 const facts=rows.map(([key,value])=>cell(key,value)).join('');
 const related=(entry.links??[]).filter(key=>byId.has(key)).map(key=>link('entry',key,byId.get(key)[1])).join('');
 const issues=d.knownIssue?heading('已知问题',cell(d.knownIssue.version,d.knownIssue.text)):'';
 const rewards=r.drops??[];
 const relicRows=rewards.filter(row=>row.section==='Relics');
 const researchRows=r.eliteUnlockPoints?rewards:[];
 const research=[...new Set(researchRows.map(row=>row.stageLabel))].map((label,index)=>{
  const rows=researchRows.filter(row=>row.stageLabel===label);
  return '<details'+(index===0?' open':'')+'><summary>'+escapeText(label+' · '+rows[0].researchPoints.join('／')+' 点')+
   '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'+
   '<path d="m6 9 6 6 6-6"/></svg></summary>'+drops(rows.map(({stageLabel,...row})=>row))+'</details>';
 }).join('');
 const opening=[...new Set(relicRows.map(row=>row.stageLabel))].map((label,index)=>
  '<details'+(index===0?' open':'')+'><summary>'+escapeText(label)+'</summary>'+
  drops(relicRows.filter(row=>row.stageLabel===label).map(({stageLabel,...row})=>row))+'</details>'
 ).join('');
 return '<article><div class="mast"><span class="smallcap">'+escapeText(entry.type)+'</span><button type="button" id="copy">复制链接</button></div>'+
  '<div class="title"><h2>'+escapeText(entry.zh)+'</h2>'+(entry.en!==entry.zh?'<em lang="en">'+escapeText(entry.en)+'</em>':'')+'</div>'+
  '<p class="lead">'+escapeText(entry.summary)+'</p>'+issues+(facts?'<div class="lex facts">'+facts+'</div>':'')+
  (entry.tip?heading(entry.tip.title,'<p>'+escapeText(entry.tip.text)+'</p>'):'')+
  foundryView(entry,foundry,params)+(d.rotation?heading('奖励轮次',rotationView(d.rotation)):'')+heading('任务结算',pools(d.pools,params.get('pool'))+recalls(entry,r.paths??[],params))+
  heading('据点赏金',bounties(d.parts??[]))+heading('获取记录',research||drops(rewards.filter(row=>row.section!=='Relics')))+
  heading('开启奖励',opening)+
  (r.separateSourceRows?.length?heading('独立原表记录','<p>'+escapeText(r.separateSourceRowsNote||'DE 原表记录独立列出，未与其他来源合并。')+'</p>'+drops(r.separateSourceRows)):'')+
  sourceBlock(entry,sourceIndex)+heading('继续阅读',related?'<div class="links">'+related+'</div>':'')+'</article>';
}

async function historyIndex(reload=false){
 if(!historyPages){
  const pages=await read(boot.history,reload);
  historyPages=pages;
  historyById=Object.entries(pages).map(([id,[title,revision,,zh]])=>[id,zh||title.replaceAll('_',' '),title,revision]);
  const counts=new Map();
  for(const [id,[title]] of Object.entries(pages))counts.set(title,(counts.get(title)||0)+1);
  historyByTitle=new Map(Object.entries(pages).filter(([,row])=>counts.get(row[0])===1).map(([id,row])=>[row[0],id]));
 }
}
async function openRoute(route,request,reload=false){
 const [path,options]=route.split('?',[2]);
 const params=new URLSearchParams(options);
 const [type,raw]=path.split('/');
 let key;
 try{key=decodeURIComponent(raw??'')}catch{status('无法打开这个链接','请核对链接，或按名称重新查找。');return}
 if(type==='wiki'||type==='wiki-path'){
  await historyIndex(reload);
  if(request!==serial)return;
  const sourceTitle=key.replaceAll(' ','_');
  const firstLetterTitle=sourceTitle?sourceTitle[0].toUpperCase()+sourceTitle.slice(1):sourceTitle;
  const id=type==='wiki-path'?(historyByTitle.get(sourceTitle)||historyByTitle.get(firstLetterTitle)):
   (Object.hasOwn(historyPages,key)?key:historyById.find(row=>row[2].replaceAll('_',' ')===key)?.[0]);
  const row=historyPages[id];
  if(!row){status('历史索引中未找到该标题','此索引基于固定历史快照。');return}
  const [title,revision,target,zh,anchor]=row;
  const requestedRevision=type==='wiki-path'?new URLSearchParams(location.search).get('oldid'):params.get('oldid');
  if(requestedRevision&&requestedRevision!==String(revision)){
   status('此修订未收录','当前公开历史索引只包含修订 '+revision+'。');return;
  }
  const canonical=href('wiki',id,params);
  if(new URL(canonical,location.href).href!==location.href)history.replaceState(history.state,'',canonical);
  selectResult('wiki',[id,zh||title.replaceAll('_',' '),title]);
  const fragment=params.get('section')??anchor;
  const page='https://wiki.warframe.com/w/'+encodeURIComponent(title).replaceAll('%2F','/')+'?oldid='+encodeURIComponent(revision);
  document.title=(zh||title.replaceAll('_',' '))+' · 星际战甲知识库';
  const redirect=target&&historyPages[target];
  box.innerHTML='<article><h2>'+escapeText(zh||title.replaceAll('_',' '))+'</h2><p class="lead">'+escapeText(boot.historySnapshot.slice(0,10))+' UTC 英文历史索引</p>'+
   heading('英文原页',external(page+(fragment?'#'+encodeURIComponent(fragment):''),'修订 '+revision)+' · WARFRAME Wiki contributors')+
   (redirect?heading('当时重定向目标',link('wiki',target,redirect[3]||redirect[0].replaceAll('_',' '),anchor?{section:anchor}:undefined)):
     target===0?heading('重定向说明','<p>固定历史索引中没有解析到目标。</p>'):'')+'</article>';
 }else if(type==='entry'){
  const row=byId.get(key);
  if(!row){status('未找到此词条','请核对来源版本或重新检索。');return}
  const [part,sources]=await Promise.all([read(boot.details[row[4]],reload),read(boot.sources,reload)]);
  const entry=part[key];
  if(!entry||entry.id!==key)throw new Error('entry');
  const foundry=entry.family||key==='frame-atlas'?await read(boot.foundry,reload):null;
  if(request!==serial)return;
  selectResult('entry',row);
  if(foundry&&entry.family===key&&!params.has('piece')){
   const requested=foundry.targets[normalize(input.value)];
   if(requested==='bill'||foundry.frames[key].some(piece=>piece.entry===requested)){
    params.set('piece',requested);
    history.replaceState(history.state,'',href('entry',key,Object.fromEntries(params)));
   }
  }
  document.title=entry.zh+' · 星际战甲知识库';
  box.innerHTML=article(entry,sources,foundry,params);
 }
 box.setAttribute('aria-busy','false');
}

function showChoices(items,kind){
 choices=items.map(([id,zh,en])=>[kind,id,zh,en]);
 shown=40;
 $('total').textContent=items.length.toLocaleString('en-US');
 paintChoices();
}
function selectResult(mode,row){
 const [id]=row;
 if(!choices.some(choice=>choice[0]===mode&&choice[1]===id)){
  input.value='';
  showChoices([row],mode);
 }
 const target=new URL(href(mode,id),location.href).href;
 for(const result of list.querySelectorAll('a')){
  if(result.href===target)result.setAttribute('aria-current','page');
  else result.removeAttribute('aria-current');
 }
}
function paintChoices(){
 list.innerHTML=choices.slice(0,shown).map(([mode,id,zh,en])=>
  '<a class="listrow" href="'+escapeText(href(mode,id))+'"><span><b>'+escapeText(zh)+'</b>'+(en&&en!==zh?'<small>'+escapeText(en)+'</small>':'')+'</span></a>').join('')+
  (choices.length>shown?'<button type="button" id="more">更多结果</button>':'');
}
async function results(query,request,reload=false,openSingle=true){
 const n=normalize(query);
 if(historyScope){
  await historyIndex(reload);
  if(request!==serial)return;
  const exact=[], partial=[];
  for(const row of historyById){
   const names=[normalize(row[1]),normalize(row[2].replaceAll('_',' ')),row[0]];
   if(names.includes(n))exact.push(row);
   else if(names.some(s=>s.includes(n)))partial.push(row);
  }
  showChoices(exact.concat(partial),'wiki');
  if(openSingle&&itemsCount()===1)location.assign(href('wiki',choices[0][1]));
  else status(itemsCount()?'选择历史页面':'未找到标题','基于固定历史快照。');
  return;
 }
 let aliases=model.aliases;
 if(n.startsWith('id:')){
  const entry=byId.get(n.slice(3));
  showChoices(entry?[entry]:[],'entry');
  if(entry&&openSingle)location.hash=href('entry',entry[0]);
  else status(entry?'请选择词条':'未找到此词条','按词条 ID 查找。');
  return;
 }
 if(n.startsWith('/lotus/'))aliases=await read(boot.game,reload);
 if(request!==serial)return;
 const ids=search({index:aliases,exclusions:model.exclusions},query);
 if(ids.status==='conflict'){
  showChoices([],'entry');
  status('获取条件不匹配',ids.reason);
  if(ids.see&&byId.has(ids.see))box.querySelector('.empty').insertAdjacentHTML('beforeend',link('entry',ids.see,byId.get(ids.see)[1]));
  return;
 }
 const terms=query.trim().split(/\s+/).map(normalize);
 const exact=ids.ids.map(i=>model.titles[i]);
 // Exact aliases keep their priority and automatic navigation, but must not hide
 // distinct titles containing the query (for example Umbra Forma and Forma).
 const exactKeys=new Set(exact.map(row=>row[0]));
 // Once a whole Latin name is known, avoid treating the start of another word
 // (Forma / Formation) as the same term. Prefix search still works without an exact hit.
 const wholeWord=exact.length&&/^[a-z0-9]+$/.test(n)?new RegExp('(^|[^a-z0-9])'+n+'([^a-z0-9]|$)'):null;
 const partial=n.startsWith('/lotus/')?[]:model.titles.filter((row,i)=>
   !exactKeys.has(row[0])&&(wholeWord?
    [row[1],row[2],row[3],row[5]].some(value=>wholeWord.test((value??'').normalize('NFKC').toLowerCase())):
    terms.every(term=>words[i].some(text=>text.includes(term)))));
 const matches=exact.concat(partial);
 showChoices(matches,'entry');
 if(openSingle&&n&&(exact.length===1||(!exact.length&&matches.length===1)))
  location.hash=href('entry',(exact[0]??matches[0])[0]);
 else status(n?(matches.length?'请选择词条':'没有匹配结果'):'搜索 Warframe 词条',
  n?(matches.length?'按名称与版本选择。':'也可以切换到维基索引。'):'世界状态和奖励记录以词条标注的游戏版本为准。');
}
const itemsCount=()=>choices.length;
async function activate(reload=false){
 clearTimeout(timer);
 const request=++serial;
 const route=routeFromLocation();
 try{
  historyScope=route.startsWith('history/')||route.startsWith('wiki/')||route.startsWith('wiki-path/');
  $('scope').setAttribute('aria-pressed',String(historyScope));
  if(!historyScope&&!model){
   model=await read(boot.index,reload);
   byId=new Map(model.titles.map(row=>[row[0],row]));
   words=model.titles.map(row=>[row[1],row[2],row[3],row[5]].map(normalize));
  }
  if(request!==serial)return;
  if(route.startsWith('entry/')||route.startsWith('wiki/')||route.startsWith('wiki-path/')){
   status('正在载入词条');
   await openRoute(route,request,reload);
  }else{
   if(route.startsWith('search/'))input.value=decodeURIComponent(route.slice(7));
   if(route.startsWith('history/'))input.value=decodeURIComponent(route.slice(8));
   await results(input.value,request,reload);
  }
 }catch{
  if(request===serial)status('暂时无法载入资料','请重试。若问题持续，请检查当前版本的文件是否齐全。',()=>activate(true));
 }
}
function submit(){
 clearTimeout(timer);
 let query=input.value.trim();
 if(/^wiki:/i.test(query)){historyScope=true;query=query.slice(5)}
 const next=query?href(historyScope?'history':'search',query):historyScope?'#history/':'#';
 if(next!==location.hash&&(location.hash||next!=='#'))history.pushState(null,'',next);
 activate();
}
function onInput(){
 if(!model||inComposition)return;
 clearTimeout(timer);
 const request=++serial;
 const preview=async()=>{
  try{await results(input.value,request,false,false)}
  catch{if(request===serial)status('暂时无法载入索引','请重试检索。',submit)}
 };
 const key=normalize(input.value);
 if(!historyScope&&(Object.hasOwn(model.aliases,key)||Object.hasOwn(model.exclusions,key)))preview();
 else timer=setTimeout(preview,25);
}
input.addEventListener('input',onInput);
input.addEventListener('compositionstart',()=>{inComposition=true;clearTimeout(timer);serial++});
input.addEventListener('compositionend',()=>{inComposition=false;onInput()});
input.addEventListener('keydown',event=>{
 if(event.key==='ArrowDown'&&list.querySelector('a')){event.preventDefault();list.querySelector('a').focus()}
});
$('form').addEventListener('submit',event=>{event.preventDefault();if(!inComposition)submit()});
$('scope').addEventListener('click',()=>{historyScope=!historyScope;submit()});
list.addEventListener('click',event=>{
 if(!event.target.closest('#more'))return;
 const old=shown;
 shown+=40;
 paintChoices();
 list.querySelectorAll('a')[old]?.focus({preventScroll:true});
});
$('answer').addEventListener('click',async event=>{
 if(event.target.closest('[data-retry]'))retry?.();
 if(event.target.closest('#copy')){
  try{await navigator.clipboard.writeText(location.href);$('state').textContent='链接已复制'}
  catch{$('state').textContent='未能复制，可从地址栏复制当前链接。'}
 }
});
document.addEventListener('click',event=>{
 if(event.defaultPrevented||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
 const anchor=event.target.closest('a[href]');
 if(!anchor||anchor.target||anchor.hasAttribute('download'))return;
 const target=new URL(anchor.href,location.href);
 if(target.origin!==location.origin||!target.pathname.startsWith(appBase()+'w/'))return;
 event.preventDefault();
 history.pushState(null,'',target.pathname+target.search+target.hash);
 activate();
});
function appearance(light){
 document.body.classList.toggle('orbit',light);
 $('theme').setAttribute('aria-pressed',String(light));
 $('theme').textContent=light?'暗金':'浅色';
}
let light=new URLSearchParams(location.search).get('edition')==='orbit';
try{light=light||localStorage.getItem('wswiki.theme.v1')==='orbit'}catch{}
appearance(light);
$('theme').addEventListener('click',()=>{
 light=!light;
 appearance(light);
 try{localStorage.setItem('wswiki.theme.v1',light?'orbit':'classic')}catch{}
});
addEventListener('hashchange',()=>activate());
addEventListener('popstate',()=>activate());
 $('brand').href=appBase();
 for(const anchor of document.querySelectorAll('#quick a[href^="#"]'))anchor.href=appBase()+anchor.getAttribute('href');
 for(const anchor of document.querySelectorAll('a[href="../NOTICE.html"]'))anchor.href=appBase()+'../NOTICE.md';
activate();
