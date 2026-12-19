const $=id=>document.getElementById(id), book=db.book, html=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const paths={
 moon:'M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z',sun:'M17 12a5 5 0 1 0-10 0 5 5 0 1 0 10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M4 20l1.5-1.5m13-13L20 4',
 book:'M12 6Q7 2 2 4v15q5-2 10 1 5-3 10-1V4q-5-2-10 2v14',
 globe:'M22 12A10 10 0 1 1 2 12a10 10 0 0 1 20 0M2 12h20M12 2q-9 10 0 20 9-10 0-20',
 box:'m12 2 9 5v10l-9 5-9-5V7zm-9 5 9 5 9-5M12 12v10M8 5l9 5',
 stack:'m12 3 10 5-10 5L2 8zm-10 9 10 5 10-5M2 16l10 5 10-5',
 star:'M12 1l3 8 8 3-8 3-3 8-3-8-8-3 8-3ZM12 8v8M8 12h8',
 map:'m3 5 6-2 6 2 6-2v16l-6 2-6-2-6 2zm6-2v16m6-14v16',
 mod:'M7 3H4v18h16V3H7Zm5 3 4 6-4 6-4-6Z',
 frame:'M3 4l6 3 3-5 3 5 6-3-2 11-7 7-7-7Zm5 7 4 5 4-5',
 paper:'M5 2h10l4 4v16H5Zm10 0v5h4M9 11h6m-6 4h6',
 lens:'M18 10A7.5 7.5 0 1 1 3 10a7.5 7.5 0 1 1 15 0M16 16l6 6',
 close:'m6 6 12 12M6 18 18 6', down:'m6 9 6 6 6-6',next:'m9 6 6 6-6 6',
 link:'M10 14a5 5 0 0 0 7 0l4-4a5 5 0 0 0-7-7l-2 2M14 10a5 5 0 0 0-7 0l-4 4a5 5 0 0 0 7 7l2-2',
 arrow:'M4 12h16m-6-6 6 6-6 6',out:'M6 18 18 6M6 6h12v12',
 list:'M9 5h12M9 12h12M9 19h12M3 5h1m-1 7h1m-1 7h1'};
const icon=(k,n=19)=>'<svg width="'+n+'" height="'+n+'" aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="'+paths[k]+'"/></svg>';
const types={'图册':'frame','技能':'star','敌人':'frame','机制':'book','同伴':'frame','道具':'box','钥匙':'link','采集器':'stack','制作品':'box','任务':'star','蓝图':'paper','战甲':'frame','剧情':'book','装备':'box','更新':'stack','地图':'map','材料':'box','遗物':'box','Mod':'mod','赋能':'mod','公告':'paper'};
const tabs=['知识词条','双语术语','掉落表','维基索引'], modes=['entry','term','drop','wiki'],icons=['book','globe','box','stack'];
const hints=['搜索词条、物品或问题','简中、英文或完整游戏 ID','奖励中英文名、任务或轮次','英文 Wiki 标题或章节'];
const tries=[['战甲图册','Tau 入门','熔城','佩里塔','黑产 C 轮','膛线'],['Serration','Loki','神经元'],['Vondar Stock','Forma Blueprint','Racket'],['中断','Loki','Brysko']];
const variants=new Map(Object.values(book.entries).filter(a=>a.variant).map(a=>[a.game,a.variant]));
const snapshotKey=book.sources['drops.html'].revision.slice(0,12);
const {labels,origins,stages,sections}=db.lex;
const {pages,notes}=db.directory,titleToId=new Map(db.directory.rows.map(([t,i])=>[t,i]));
const prepared = [Object.values(book.entries).map(a=>[a.id,a.zh,a.zh===a.en?a.type:a.en,types[a.type],[a.zh,a.en,a.type,...a.alias,...(db.topics[a.id]?['Tau',db.topics[a.id].zone||db.topics[a.id].node||'',db.topics[a.id].faction||'']:[]),...(a.variant?[a.variant]:[])]]),
 db.terms.map(([zh,en,id,cat,,alt])=>[id,zh,[en,!variants.has(id)&&cat==='ExportUpgrades'&&db.extra[id]?.match(/最高等级为 (\d+ 级)/)?.[1]].filter(Boolean).join(' · '),'globe',[zh,en,id,alt||'']]),
 db.drops.map(([name,origin,stage,ch,sec,gate,block,pos])=>[snapshotKey+'-'+block+'-'+pos,labels[name]?.[0]||name,[origins[origin]||origin,stages[stage]||stage,ch+'%'].filter(Boolean).join(' · '),'box',[name,origin,stage,labels[name]?.[0]||'',origins[origin]||'',stages[stage]||'',sections[sec]||'']]),
 db.directory.rows.map(([t,id,refs,heads])=>{
  const r=pages[id],en=t.replaceAll('_',' '),label=db.relics[t]?.zh||r?.[3];
  return [t,label||en,label?en:r?.[2]!=null?'重定向':r?'英文资料':'独立引用','stack',[t,en,label||'',db.relics[t]?.en||'',db.relics[t]?.zh.replace(/ 遗物$/,'')||'',id||'',...refs,...heads]];
 })];
const lookups=prepared.map(rows=>new Map(rows.map((r,i)=>[r[0],i])));
const norm=s=>normalize(s).replaceAll('×','x');
const words=prepared.map(rows=>rows.map(r=>r[4].map(norm)));
const titles={ExportWarframes:'战甲',ExportRegions:'区域',ExportKeys:'任务与钥匙',ExportUpgrades:'升级与 Mod',ExportResources:'资源',ExportRelicArcane:'遗物与赋能',ExportWeapons:'装备',Ability:'技能'};
const cmp={'same':'DE 与 WFCD 名称一致','short-label':'WFCD 使用短名，展示 DE 全名','different':'译名有差异，保留 DE 简中','no-reference':'仅有 DE 双语对照'};
const motion=()=>!matchMedia('(prefers-reduced-motion: reduce)').matches,compact=()=>matchMedia('(max-width:840px)').matches;
let mode=0,current='',hits=[],limit=40,typed=false,composing=false,active=-1,timer;
const aLink=(url,label)=>/^https:\/\//.test(url)?'<a href="'+html(url)+'" target="_blank" rel="noopener noreferrer">'+html(label)+icon('out',14)+'</a>':html(label);
const cell=(k,v)=>'<div class="cell"><b>'+html(k)+'</b><span>'+html(v)+'</span></div>';
const fold=(title,body,ico='stack')=>'<details><summary>'+icon(ico)+html(title)+icon('down',17)+'</summary><div class="fold">'+body+'</div></details>';
const jump=id=>'<button class="minor" data-link="'+html(id)+'">'+html(book.entries[id].zh)+(book.entries[id].variant?' · '+html(book.entries[id].variant):'')+icon('arrow',16)+'</button>';
const nav=$('nav'),aside=document.querySelector('aside');
nav.innerHTML=tabs.map((t,i)=>'<button data-mode="'+i+'">'+icon(icons[i],17)+t+'</button>').join('')+'<i></i>';
$('lens').innerHTML=icon('lens',21);$('down').innerHTML=icon('down',14);$('clear').innerHTML=icon('close');
function indicator(){
 const b=nav.children[mode],bar=nav.lastElementChild;
 bar.style.width=b.offsetWidth+'px';bar.style.transform='translateX('+b.offsetLeft+'px)';
}
function navigation(){
 aside.dataset.range=modes[mode];
 Array.from(nav.children).forEach((b,i)=>{if(i===mode)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')});
 indicator();$('q').placeholder=hints[mode];$('quick').innerHTML='<span>试试</span>'+tries[mode].map(x=>'<button data-query="'+x+'">'+x+'</button>').join('');
 if(mode===3&&localLibrary)$('quick').insertAdjacentHTML('beforeend','<button id="fulltext">搜英文全文</button>');
}
const sourceNames={'wiki-racket':'英文 Wiki · 黑产','wiki-mission-rewards':'英文 Wiki · 任务奖励规则','wiki-survival':'英文 Wiki · 生存','wiki-missions-data':'英文 Wiki · 任务数据','wiki-ooid':'英文 Wiki · 卵石','wiki-coral':'英文 Wiki · 珊瑚石','wiki-basalt':'英文 Wiki · 玄武岩','wiki-mayhem':'英文 Wiki · 作乱固定修订','loki-market':'英文 Wiki · Loki','de-forum':'DE 官方论坛','drops.html':'DE 国际服 PC 掉落表','pc45.html':'DE · 更新 45','pc305.html':'DE · 更新 30.5','tau.html':'DE · Tau 简中公告'};
const byProduct=new Map(),uses=new Map();
const addTo=(map,k,v)=>{if(!map.has(k))map.set(k,[]);map.get(k).push(v)};
for(const recipe of Object.values(db.recipes)){
 addTo(byProduct,recipe.product,recipe);
 const amount=new Map();
 for(const [key,qty] of recipe.materials)amount.set(key,(amount.get(key)||0)+qty);
 for(const [key,qty] of amount)addTo(uses,key,[recipe.product,qty]);
}
function craft(key,hideRecipe=false){
 const fmt=n=>Number(n).toLocaleString('zh-CN'),material=([k,n])=>'<button data-term="'+html(k)+'"><span>'+html(db.terms[lookups[1].get(k)][0])+'</span><b>× '+fmt(n)+'</b></button>';
 const recipes=byProduct.get(key),used=uses.get(key);
 const time=n=>[Math.floor(n/3600)+' 小时',Math.floor(n%3600/60)+' 分钟',n%60+' 秒'].filter(x=>!x.startsWith('0 ')).join(' ')||'0 秒';
 let out='';
 if(recipes&&!hideRecipe)out+='<div class="part"><h3>'+icon('box')+'制作配方</h3>'+recipes.map((r,i)=>
   '<div class="recipe"><p>'+(recipes.length>1?'<span>配方 '+(i+1)+'</span>':'')+
   '<span><small>产量</small>'+fmt(r.count)+'</span><span><small>现金</small>'+fmt(r.credits)+'</span><span><small>用时</small>'+time(r.seconds)+'</span></p>'+
   '<div class="materials">'+r.materials.map(material).join('')+'</div></div>').join('')+'</div>';
 if(used)out+=fold('材料用途 · '+used.length+' 条配方','<p class="note">选择成品查看配方。数量为每次制作所需的当前材料。</p><div class="materials">'+used.map(material).join('')+'</div>','box');
 return out;
}
function detailsFor(c){
 const data=db.detail[c.game];if(!data)return '';
 let s='';
 if(data.values){
   const f=data.values,fmt=n=>Number(n.toFixed(4)),values='health' in f?
    [['生命值',f.health],['护盾',f.shield],['护甲',f.armor],['能量',f.power]]:
    [['暴击几率',fmt(f.criticalChance*100)+'%'],['暴击倍率',fmt(f.criticalMultiplier)+'×'],['触发几率',fmt(f.procChance*100)+'%']];
   s+='<div class="part"><h3>'+icon('list')+'基础资料</h3><div class="specs values">'+values.map(([k,v])=>'<div><small>'+k+'</small><strong>'+v+'</strong></div>').join('')+'</div><p class="note">DE 导出值 · '+('health' in f?'未计入配装与增益':'不同攻击模式的属性可能有差异')+'</p></div>';
 }
 if(data.abilities&&c.profile?.skills){
   s+=fold('技能说明',data.abilities.map((v,i)=>'<section class="ability"><h4>'+html(c.profile.skills[i])+'</h4><p>'+html(v)+'</p><button class="minor" data-term="'+html(c.profile.abilityIds[i])+'">技能术语'+icon('arrow',15)+'</button></section>').join(''),'star');
 }
 if(data.ranks){
   const n=data.ranks.length-1;
   s+='<div class="part"><h3>'+icon('mod')+'等级效果</h3><div class="level-panel"><div role="group" aria-label="选择 Mod 等级">'+data.ranks.map((_,i)=>'<button data-rank="'+i+'" aria-label="'+i+' 级" aria-pressed="'+(i===n)+'">'+i+'</button>').join('')+'</div><div class="effect" aria-live="polite"><small>'+html(data.compat)+'　·　'+n+' 级</small><strong>'+html(data.ranks[n])+'</strong></div></div>'+(data.rankEvidence?'<p class="note">'+html(data.rankEvidence.note)+' '+data.rankEvidence.links.map(([label,url])=>aLink(url,label)).join('　')+'</p>':'')+'</div>';
 }
 if(data.locations){
   s+='<div class="part"><h3>'+icon('map')+'查看任务掉落</h3><div class="links">'+data.locations.map(t=>'<button class="minor" data-location="'+html(t)+'">'+html(origins[t]||t)+icon('arrow',15)+'</button>').join('')+'</div></div>';
 }
 return s;
}
function facts(c){
 const p=c.profile,values=[];
 if(!p)return craft(c.game);
 if(!c.skillSlots&&p.skills)p.skills.forEach((name,i)=>values.push(['技能 0'+(i+1),name]));
 if(p.levels)values.push(['所属区域',p.region],['敌人等级',[...new Set(p.levels)].join(' – ')]);
 if(p.visibleRecipeCount!==p.recipeCount)values.push(['全部关联配方',p.recipeCount],['可展开配方',p.visibleRecipeCount]);
 if('maxRank' in p)values.push(['最高等级',p.maxRank]);
 if('baseDrain' in p)values.push([p.baseDrain<0?'原表容量消耗':'基础消耗',p.baseDrain]);
 if('mastery' in p)values.push(['段位要求',p.mastery],['装备分类',({Pistols:'次要武器',LongGuns:'主要武器',Melee:'近战武器',SentinelWeapons:'守护武器',SpaceGuns:'曲翼枪械',SpaceMelee:'曲翼近战武器'})[p.category]||p.category]);
 const rows=values.map(([a,b])=>'<div><small>'+html(a)+'</small><strong>'+html(b)+'</strong></div>').join('');
 const files=[c.source,...(byProduct.has(c.game)||p.recipeCount?['ExportRecipes']:[])];
 return (rows?'<div class="specs">'+rows+'</div>':'')+skillMenu(c)+detailsFor(c)+craft(c.game,!!c.family)+fold('数据依据 · DE 公开导出',
   '<p class="note">'+html(c.game)+'</p>'+files.map(f=>'<div class="cite">'+['zh','en'].map(lang=>{
     const file=f+'_'+lang+'.json',ref=db.atlas.sources[file];
     return aLink(ref.url,file)+' <small>'+html(ref.sha256.slice(0,12))+'</small>'
   }).join('<br>')+'</div>').join('')+'<p class="note">'+html(db.atlas.version)+'</p>','book');
}
const theme=$('theme');
function themeIcon(){
 const light=document.body.classList.contains('orbit');
 theme.setAttribute('aria-pressed',String(light));
 theme.title=light?'切换至暗金主题':'切换至浅色阅读主题';
 theme.innerHTML=icon(light?'moon':'sun',18)+'<span>'+(light?'暗金':'浅色')+'</span>';
}
themeIcon();
theme.onclick=()=>{
 const light=document.body.classList.toggle('orbit');
 themeIcon();indicator();
 try{localStorage.setItem(themeKey,light?'orbit':'folio')}catch{}
 const url=new URL(location.href);
 if(url.searchParams.has('edition')){
   url.searchParams.delete('edition');
   try{history.replaceState(history.state,'',url)}catch{}
 }
};
const refBase=t=>'https://wiki.warframe.com/w/'+encodeURIComponent(t).replaceAll('%2F','/');
const localLibrary=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);
const refButton=(t,label)=>'<button class="minor" data-wiki="'+html(t)+'">'+html(label||t.replaceAll('_',' '))+icon('arrow',15)+'</button>';
const refTopics=db.directory.headings;
function guide(c){
 const g=notes[c.guide],t=pages[c.guide][0];
 let out='';
 if(g.matrix&&g.page==='Disruption'){
   out='<div class="matrix"><table><caption>本轮守住的导管数</caption><thead><tr><th scope="col">轮数</th>'+[1,2,3,4].map(n=>'<th scope="col">'+n+' 个</th>').join('')+'</tr></thead><tbody>'+g.matrix.map((r,i)=>'<tr><th scope="row">'+(i===3?'4+':i+1)+'</th>'+[...r].map(v=>'<td class="tier-'+v+'">'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 }else if(g.matrix){
   out='<div class="timeline"><div class="caption"><b>普通星图 · 首次循环</b></div><div class="steps">'+g.matrix.map((v,i)=>'<div class="step"><i>'+'AABC'[i]+'</i><span>'+html(v)+'</span></div>').join('')+'</div></div>';
 }
 return out+'<div class="lex">'+cell('操作要点',g.how)+cell('适用范围',g.note)+'</div>'+
   '<div class="cite">'+aLink(refBase(t)+'?oldid='+g.revision,'英文 Wiki · 依据版本 '+g.revision)+'<p>历史快照 '+html(db.directory.version)+'　·　WARFRAME Wiki contributors</p></div>'+
   '<div class="part"><h3>'+icon('book')+'关联阅读</h3><div class="links">'+[...new Set([...g.links.map(i=>'guide-'+i),...(c.links||[])])].map(jump).join('')+refButton(t,'核对页面版本')+'</div></div>';
}
function refDetails(c,related=[]){
 const title=c.en.replaceAll(' ','_'),pid=titleToId.get(title);
 const actions=related.map(id=>{
   const next=book.entries[id];
   const k=next.type==='地图'&&next.zh===c.zh?'节点资料':next.type==='任务'&&next.zh===c.zh?'任务攻略':'';
   return k?'<button class="minor" data-link="'+html(id)+'">'+k+icon('arrow',16)+'</button>':jump(id)
 });
 if(pid)actions.push(refButton(title,'英文资料索引'));
 if(c.game&&lookups[1].has(c.game))actions.push('<button class="minor" data-term="'+html(c.game)+'">双语术语'+icon('arrow',16)+'</button>');
 if(notes[pid])actions.push(jump('guide-'+pid));
 return actions.length?'<div class="part"><h3>'+icon('book')+'关联阅读</h3><div class="links">'+actions.join('')+'</div></div>':'';
}
function refView(index){
 const [t,pid,refs,sections]=db.directory.rows[index],p=pages[pid],dst=p?.[2],url=refBase(t);
 const matches=Object.values(book.entries).filter(c=>c.en.replaceAll(' ','_')===t);
 const revisions=[...new Set([...refs.map(Number),...(p?[p[1]]:[])])].sort((a,b)=>b-a);
 const lead=notes[pid]?.summary||(dst?'这个名称会跳转到「'+pages[dst][0].replaceAll('_',' ')+'」。':dst===0?'此跳转未在当前主条目索引中解析，请查看原始页面。':p?'这份历史快照记录于 '+db.directory.version+'。查看新机制时，请对照页面修订记录。':'收录自较新的独立引用，当前离线快照未包含此标题。');
 let body='<div class="links">'+matches.map(c=>c.guide?'<button class="minor" data-link="'+html(c.id)+'">阅读中文说明'+icon('arrow',16)+'</button>':jump(c.id)).join('')+(dst?refButton(pages[dst][0],'前往 '+pages[dst][0].replaceAll('_',' ')):'')+'</div>';
 if(db.relics[t])body+=relicTable(db.relics[t]);
 if(dst&&p[4])body+='<p class="note">目标章节　'+html(p[4])+'</p>';
 if(sections.length)body+='<div class="lex">'+cell('引用章节',sections.join(' · '))+'</div>';
 if(p&&dst===null&&localLibrary)body+='<div id="reading" data-pid="'+pid+'"></div>';
 body+='<div class="part"><h3>'+icon('stack')+'修订记录</h3><div class="links">'+revisions.map(r=>aLink(url+'?oldid='+r,(r===p?.[1]?'快照 ':'独立引用 ')+r)).join('')+'</div></div><div class="cite">'+aLink(url,'打开英文 Wiki')+'　'+aLink(url+'?action=history','贡献历史')+'<p>WARFRAME Wiki contributors · '+(pid?'页面 ID '+pid:'历史引用')+'</p></div>';
 return {body,lead:html(lead),zh:db.relics[t]?.zh||p?.[3]||t.replaceAll('_',' '),en:db.relics[t]?.en||(p?.[3]?t.replaceAll('_',' '):''),k:dst!==null&&p?'重定向':'维基索引'};
}
async function requestLibrary(params){
 const res=await fetch('/library?'+new URLSearchParams(params),{credentials:'omit'});
 if(!res.ok)throw Error('unavailable');
 const obj=await res.json();
 if(obj.error)throw Error(obj.error);
 return obj;
}
async function readSection(box,offset){
 const id=box.dataset.pid,ref=pages[id];
 try{
   const info=await requestLibrary(offset===undefined?{id}:{id,offset});
   if(!box.isConnected||info.revision!==ref[1])return;
   if(offset!==undefined){
     const pane=box.querySelector('.passages');
     const text=document.createElement('pre');text.textContent=info.text;pane.append(text);
     box.querySelector('[data-offset]')?.remove();
     if(info.more)pane.insertAdjacentHTML('afterend','<button class="minor" data-offset="'+info.more+'">继续阅读</button>');
     return
   }
   const url=refBase(ref[0])+'?oldid='+ref[1];
   const heads=info.sections.slice(0,24).map(h=>aLink(url+'#'+encodeURIComponent(h.replaceAll(' ','_')),Object.hasOwn(refTopics,h)?refTopics[h]:h));
   box.innerHTML=chapterButtons(info)+(heads.length?fold('打开英文 Wiki 历史章节','<div class="links chapter">'+heads.join('')+'</div>','link'):'')+
     (info.bytes?'<div class="part"><div class="passages"></div><button class="minor" data-offset="0">查阅本地英文源文'+icon('down')+'</button></div>':'<p class="note">快照正文为空。</p>')+
     (info.links.length?fold('文内关联 · 前 '+info.links.length+' 项','<div class="links">'+info.links.map(i=>refButton(pages[i][0])).join('')+'</div>','book'):'');
 }catch{if(box.isConnected)box.innerHTML='<p class="note">本地正文暂不可用，可使用下方修订链接。</p>'}
}
let fullMatches=null,libraryRequest=0;
function displayMatches(items,key=''){
 fullMatches=items;
 hits=items.filter(i=>pages[i]).map(i=>lookups[3].get(pages[i][0]));
 current=key;limit=40;active=-1;aside.classList.toggle('choosing',!key);rows();
 $('heading').textContent='英文全文 · 最多 40 条';
 if(key){show();locate();return}
 $('answer').innerHTML='<div class="empty"><h2>'+(hits.length?'选择正文匹配的页面':'未找到相同短语')+'</h2><p>按英文连续词组检索本地历史快照，含模板标记。</p></div>';
}
async function fullText(){
 const raw=$('q').value.trim();
 if(raw.length<2){toast('请先输入至少两个英文字符');$('q').focus();return}
 clearTimeout(timer);
 const stamp=location.href,request=++libraryRequest;
 try{
  const result=await requestLibrary({q:raw});
  if(request!==libraryRequest||mode!==3||raw!==$('q').value.trim()||stamp!==location.href)return;
  displayMatches(result.hits);push();
 }catch{toast('本地全文检索暂不可用')}
}
function content(c){
 if(c.id==='frame-atlas')return atlasPage();
 if(c.reading)return (c.profile?sourceNote(c.game)+facts(c):'')+readingCard(c);
 if(c.skill)return skillDetails(c);
 if(c.guide)return guide(c);
 const topic=db.topics[c.id];
 if(topic&&!c.cycle)return fieldGuide(c,topic);
 if(c.auto)return sourceNote(c.game)+facts(c)+refDetails(c,c.links);
 let s='';
 if(c.cycle){
   const cycle=c.cycle;
   s='<div class="timeline"><div class="caption"><b>普通星图 · 奖励轮次</b><span>每 '+cycle.groups+' 组结算一次</span></div><div class="steps">'+cycle.order.map((t,i)=>'<div class="step"><i>'+html(t)+'</i><span>'+(i+1)*cycle.groups+' 组</span><small>'+['可撤离','继续任务','首次 B 轮','首次 C 轮'][i]+'</small></div>').join('')+'</div></div>';
 }
 s+='<div class="part"><h3>'+icon('list')+(c.cycle?'任务说明':'详细资料')+'</h3><div class="lex">'+c.rows.filter((r,i)=>!c.cycle||i>0).map(r=>cell(r.title,r.value)).join('')+'</div></div>';
 if(c.cycle&&topic)s+='<div class="official"><div>热修 45.0.3</div><p>'+html(topic.note)+'　'+aLink(topic.sources[1],'查看热修')+'</p></div>'+knownIssueNote(topic)+prizes(topic);
 if(c.game)s+=facts(c);
 if(c.facts.length&&!topic)s+=fold('奖励记录 · '+c.facts.length,'<p class="note">按原表入口与阶段分列。重复表块不合并概率。</p>'+c.facts.map(k=>{
  const r=book.facts[k];
  return '<div class="cell"><span>'+html(r.reward)+'<small>'+html([r.origin,r.stage].filter(Boolean).join(' · '))+'</small></span><b>'+html(r.percent)+'%</b></div>'
 }).join(''),'box');
 const refs=[...new Set([...c.sources,...c.rows.flatMap(r=>r.sources)])];
 s+=fold('来源与版本',refs.map(k=>{
  const f=book.sources[k];
  return '<div class="cite">'+aLink(f.url,sourceNames[k]||k)+(f.history?'　'+aLink(f.history,'贡献历史'):'')+'<p>'+html([...(c.sources.includes(k)?['摘要']:[]),...c.rows.filter(r=>r.sources.includes(k)).map(r=>r.title)].join(' · '))+'</p></div>'
 }).join('')+'<p class="note">复核于 '+html(c.reviewed)+(c.game?'　 /　'+html(c.game):'')+'</p>','book');
 return s+refDetails(c,c.links);
}
function compareMatches(){
 if(mode!==0||!hits.length)return '';
 const groups=new Map();
 for(const i of hits.slice(0,12)){
   const c=book.entries[prepared[0][i][0]],name=c.type;
   if(!groups.has(name))groups.set(name,[]);
   groups.get(name).push('<button class="pick" data-link="'+html(c.id)+'">'+icon(types[name]||'book')+'<span><b>'+html(c.zh)+(c.variant?' · '+html(c.variant):'')+'</b><small>'+html(c.summary)+'</small></span>'+icon('next',16)+'</button>');
 }
 return '<div class="picks">'+[...groups].map(([k,buttons])=>'<h3>'+html(k)+'</h3>'+buttons.join('')).join('')+(hits.length>12?'<p class="note">这里列出前 12 项，完整结果见检索列表。</p>':'')+'</div>'
}
function show(animate=false){
 const el=$('answer'),index=lookups[mode].get(current),row=prepared[mode][index];
 $('state').textContent='';
 if(!row){
  document.title=tabs[mode]+' · 星际战甲知识库';
  if(current){
   el.innerHTML='<div class="empty"><h2>链接对应的记录不可用</h2><p>请核对版本或重新检索。没有自动替换为其他记录。</p></div>';return
  }
  const reason=mode===0?search(book,$('q').value):{};
  const alternative=mode===0&&!hits.length&&!reason.see&&$('q').value.trim()?
    '<div class="links">'+[1,2,3].map(n=>'<button class="minor" data-scope="'+n+'">查'+tabs[n]+icon('arrow',15)+'</button>').join('')+'</div>':'';
  el.innerHTML='<div class="empty"><span class="smallcap">'+icon('lens')+tabs[mode]+'</span><h2>'+(hits.length?'请选择具体条目':reason.reason?'获取条件不匹配':'没有匹配结果')+'</h2><p>'+html(reason.reason||(hits.length?'找到 '+hits.length+' 条记录，请按名称与版本选择。':'请检查名称或切换到其他资料范围。'))+'</p>'+(reason.see?jump(reason.see):alternative)+'</div>'+compareMatches();
  return;
 }
 let [,zh,en,ico]=row,k=tabs[mode],lead='',body='';
 if(mode===0){
   const c=book.entries[current];k=c.type;en=c.en;lead=html(c.summary);body=(c.family?framePanel(c):'')+(c.tip?'<div class="official"><div>'+html(c.tip.title)+'</div><p>'+html(c.tip.text)+'　'+aLink(c.tip.url,c.tip.url.startsWith('https://content.warframe.com/PublicExport/')?'DE 英文导出 · JSON':'查看依据')+'</p></div>':'')+content(c);
   if(c.auto&&c.family&&c.family!==c.id)lead=html(book.entries[c.family].zh)+' 的制作部件。可切换蓝图查看对应获取途径。';
   if(c.auto)lead=lead.replace(/[0-9][0-9,]* (?:现金|小时|项材料|张配方|级|段)/g,v=>'<span class="together">'+v+'</span>');
   if(c.cycle)lead=lead.replace('第二组可撤离','<span class="together">第二组可撤离</span>').replace('第八组首次结算 C 轮','<strong>第八组首次结算 <span class="together">C 轮</span></strong>');
   if(c.variant)k+='　/　'+c.variant;
   const topic=db.topics[c.id];if(topic?.origin)k+='　/　'+(topic.node==='熔城'?'熔城':'佩里塔 · '+topic.node);
 }else if(mode===1){
   const [a,b,id,cat,status,other]=db.terms[index];k=titles[cat]||cat;en=b;lead=html(db.extra[id]||cmp[status]);
   body='<div class="lex">'+cell('DE 简中',a)+cell('英文原名',b)+cell('WFCD 对照',other||'未收录')+cell('核对',cmp[status])+cell('类别',cat)+cell('游戏 ID',id)+'</div>';
   body+=sourceNote(id)+craft(id);
   const related=Object.values(book.entries).find(e=>e.game===id);if(related)body+='<div class="links">'+jump(related.id)+'</div>';
 }else if(mode===2){
   const [name,src,stage,ch,sec,gate,block,pos]=db.drops[index];en=name;k=sections[sec]||'原表记录';
   lead=gate?'本行数值只对应奖励池内记录，不能当作单次击杀获得率。':'按原始任务与条件列示，重复记录不叠加。';
   const method=labels[name]?.[1];
   body='<div class="reward-row"><strong><small>来源</small>'+html(origins[src]||src)+'</strong><b><small>'+(gate?'池内行概率':'原表行概率')+'</small>'+html(ch)+'%</b></div>';
   body+='<div class="lex">'+(stage?cell('轮次或阶段',stages[stage]||stage):'')+(gate?cell('表头原文',gate):'')+(origins[src]||stages[stage]?cell('英文原文',[src,stage].filter(Boolean).join(' · ')):'')+(['project','market'].includes(method)?cell('名称对照',method==='project'?'项目术语表':'Warframe Market'):'')+cell('快照位置',sec+'　 /　第 '+block+' 块 · 第 '+pos+' 行')+'</div>'+aLink(book.sources['drops.html'].url,'DE 国际服 PC 掉落表');
   if(sec==='Relics'){
     const group=Object.values(db.relics).find(r=>r.grades.some(([,ids])=>ids.includes(index)));
     if(group)body+=relicTable(group,group.grades.findIndex(([,ids])=>ids.includes(index)));
   }
 }else{
   ({zh,en,k,lead,body}=refView(index));
 }
 document.title=zh+' · 星际战甲知识库';
 el.innerHTML='<article><div class="mast"><span class="smallcap">'+icon(ico)+html(k)+'</span><div class="tools"><button id="copy">'+icon('link',17)+'复制链接</button></div></div><div class="title"><h2>'+html(zh)+'</h2>'+(en&&en!==zh?'<em lang="en">'+html(en)+'</em>':'')+'</div><p class="lead">'+lead+'</p>'+body+'</article>';
 if($('reading'))readSection($('reading'));
 if(animate&&motion())el.animate([{opacity:.36,transform:'translateY(5px)'},{opacity:1,transform:'none'}],{duration:200,easing:'cubic-bezier(.21,.77,.24,1)'});
}
function rows(){
 const list=$('list'),{scrollTop,scrollLeft}=list;
 $('total').textContent=hits.length.toLocaleString('en-US');
 $('heading').textContent=$('q').value?'检索结果':tabs[mode]+'目录';
 list.innerHTML=hits.slice(0,limit).map((index,i)=>{
  const [id,zh,en,ico]=prepared[mode][index];
  const suffix=variants.get(id)||book.entries[id]?.variant||(mode===0&&hits.length>1&&$('q').value?book.entries[id]?.type:'');
  const brief=mode===0&&hits.length<=12&&!current?'<small class="brief">'+html(book.entries[id].summary)+'</small>':'';
  return '<button id="r'+i+'" class="listrow" data-i="'+i+'"'+(id===current?' aria-current="true"':'')+'>'+icon(ico)+'<span><b>'+html(zh)+(suffix?'<span class="rank"> · '+html(suffix.replace('最高 ',''))+'</span>':'')+'</b>'+(en&&en!==zh?'<small>'+html(en)+'</small>':'')+brief+'</span>'+(id===current?icon('next',16):'')+'</button>'
 }).join('')+(hits.length>limit?'<button id="more">更多结果</button>':'');
 list.scrollTop=scrollTop;list.scrollLeft=scrollLeft;
}
function locate(){
 const list=$('list'),b=list.querySelector('[aria-current]');
 if(!b)return;
 const r=b.getBoundingClientRect(),l=list.getBoundingClientRect();
 if(r.top<l.top||r.bottom>l.bottom)list.scrollTop+=r.top-l.top-10;
 if(r.left<l.left||r.right>l.right)list.scrollLeft+=r.left-l.left-6;
}
function filter(id,animate=false){
 fullMatches=null;libraryRequest++;
 const raw=$('q').value,q=norm(raw),match=mode===0?search(book,raw):null;
 const fixed=match?.ids.length?match.ids.map(k=>lookups[mode].get(k)):null;
 const exact=[],other=[],parts=raw.trim().split(/\s+/).map(norm);
 if(!fixed&&match?.status!=='conflict'){
  words[mode].forEach((fields,i)=>{
   if(!q||fields.includes(q))exact.push(i);
   else if(fields.some(s=>s.includes(q))||parts.every(p=>fields.some(s=>s.includes(p))))other.push(i);
  });
 }
 hits=fixed||exact.concat(other);
 if(mode===0&&!fixed&&q)hits.sort((a,b)=>{
   const score=i=>words[0][i].includes(q)?0:words[0][i].slice(0,2).some(s=>s.startsWith(q))?1:db.topics[prepared[0][i][0]]?2:3;
   return score(a)-score(b)
 });
 if(id!==undefined)current=id;
 else if(fixed?.length>1&&db.topics[match.ids[0]]?.origin&&match.ids.slice(1).every(k=>book.entries[k].type==='地图'))current=match.ids[0];
 else current=(!q&&hits.length)||match?.status==='match'||(hits.length===1||(mode!==0&&exact.length===1))?prepared[mode][hits[0]][0]:'';
 const index=lookups[mode].get(current);
 if(index!==undefined&&(!hits.includes(index)||id!==undefined&&hits.indexOf(index)>=40)){
   hits=[index,...hits.filter(i=>i!==index)];
 }
 active=-1;limit=Math.max(40,hits.indexOf(index)+1);$('clear').hidden=!raw;
 aside.classList.toggle('choosing',!!q&&(!current||typed)&&hits.length>1);
 rows();$('list').scrollTo(0,0);locate();show(animate)
}
function pathFor(key,q=''){
 const args=[];
 if(q)args.push('q='+encodeURIComponent(q));
 const rank=document.querySelector('.level-panel [aria-pressed=true]');
 const stage=document.querySelector('.prizes [data-stage][aria-pressed=true]');
 if(key===current){
   const group=document.querySelector('[data-atlas][aria-pressed=true]'),piece=document.querySelector('[data-piece][aria-pressed=true]');
   if(group)args.push('filter='+group.dataset.atlas);
   if(piece)args.push('piece='+piece.dataset.piece)
 }
 if(key===current&&recallValue('recall'))args.push('recall='+recallValue('recall'),'pool='+recallValue('payout'));
 if(stage&&key===current)args.push('pool='+stage.dataset.stage);
 if(rank&&key===current)args.push('rank='+rank.dataset.rank);
 return '#'+modes[mode]+'/'+encodeURIComponent(key)+(args.length?'?'+args.join('&'):'');
}
function record(){
 const l=$('list');return {key:current,mode,fullMatches,q:$('q').value,y:scrollY,t:l.scrollTop,x:l.scrollLeft,limit,open:[...document.querySelectorAll('details')].map(x=>x.open),focus:document.activeElement?.id}
}
function save(){if(!typed)history.replaceState(record(),'',location.href)}
function push(){
 history.pushState(record(),'',pathFor(current,$('q').value));typed=false
}
function follow(id){
 save();typed=false;mode=0;$('q').value='';navigation();filter(id,true);push();toArticle()
}
function toArticle(){
 const y=$('right').getBoundingClientRect().top;
 if(y<0||y>innerHeight*.65)window.scrollTo({top:Math.max(0,scrollY+y-16),behavior:motion()?'smooth':'instant'});
}
function submit(index){
 clearTimeout(timer);typed=false;
 if(index!==undefined)current=prepared[mode][hits[index]][0];
 if(!current&&hits.length===1&&mode!==0)current=prepared[mode][hits[0]][0];
 aside.classList.toggle('choosing',!current&&hits.length>1);
 rows();locate();show(true);push();
 if(current){$('q').blur();toArticle()}
}
function change(n,q=''){
 save();clearTimeout(timer);mode=n;$('q').value=q;typed=false;navigation();filter(undefined,true);push()
}
function restore(state){
 clearTimeout(timer);typed=false;
 const [route,query]=location.hash.slice(1).split('?'),[type,raw]=route.split('/');
 mode=Math.max(0,modes.indexOf(type));$('q').value=new URLSearchParams(query).get('q')||'';
 let id;
 try{id=type&&!modes.includes(type)?'invalid':raw?decodeURIComponent(raw):undefined}catch{id='invalid'}
 navigation();filter(id);
 const params=new URLSearchParams(query);
 if(mode===0&&params.has('filter'))setAtlas(params.get('filter'));
 if(mode===0&&params.has('piece'))setPiece(params.get('piece'));
 const pool=params.get('pool');
 if(mode===0)chooseRecall(new URLSearchParams(query).get('recall'),pool,false);
 if(mode===0&&pool&&/^[ABC]$/.test(pool)){
   const b=document.querySelector('.prizes [data-stage="'+pool+'"]');
   if(b)swapPool(b)
 }
 const rank=new URLSearchParams(query).get('rank');
 if(mode===0&&/^(0|[1-9][0-9]?)$/.test(rank)){
   const b=document.querySelector('[data-rank="'+rank+'"]');
   if(b)selectRank(b,false);
 }
 if(mode===3&&state?.fullMatches&&state.q===$('q').value)displayMatches(state.fullMatches,state.key);
 if(state?.mode===mode&&state.key===current&&state.q===$('q').value){
  limit=Math.max(limit,state.limit);rows();$('list').scrollTo(state.x,state.t);
  document.querySelectorAll('details').forEach((d,i)=>d.open=!!state.open[i]);
  if(state.focus)$(state.focus)?.focus({preventScroll:true});
  window.scrollTo(0,state.y)
 }else if(location.hash)window.scrollTo(0,0)
}
history.scrollRestoration='manual';addEventListener('popstate',e=>restore(e.state));
addEventListener('resize',indicator);
const q=$('q');
function input(){
 if(composing)return;
 if(!typed){
  const value=q.value,prev=new URLSearchParams(location.hash.split('?')[1]).get('q')||'';
  q.value=prev;save();q.value=value
 }
 typed=true;clearTimeout(timer);$('clear').hidden=!q.value;
 timer=setTimeout(()=>filter(undefined,true),mode===2?65:25)
}
q.addEventListener('compositionstart',()=>{composing=true;clearTimeout(timer)});
q.addEventListener('compositionend',()=>{composing=false;input()});
q.oninput=input;
q.onkeydown=e=>{
 if(e.isComposing||composing)return;
 if(e.key==='Escape'){e.preventDefault();restore(history.state);q.focus();return}
 if(e.key==='ArrowDown'||e.key==='ArrowUp'){
  e.preventDefault();clearTimeout(timer);
  if(active<0&&typed)filter();
  if(!hits.length)return;
  active=(active+(e.key==='ArrowDown'?1:-1)+Math.min(limit,hits.length))%Math.min(limit,hits.length);
  $('r'+active)?.focus({preventScroll:true});$('r'+active)?.scrollIntoView({block:'nearest',inline:'nearest'})
 }
};
$('list').onkeydown=e=>{
 if(e.key==='Escape'){q.focus();return}
 if(!['ArrowDown','ArrowUp'].includes(e.key))return;
 const idx=Number(e.target.closest('[data-i]')?.dataset.i);
 if(!Number.isInteger(idx))return;e.preventDefault();
 active=(idx+(e.key==='ArrowDown'?1:-1)+Math.min(limit,hits.length))%Math.min(limit,hits.length);
 $('r'+active).focus()
};
$('form').onsubmit=e=>{
 e.preventDefault();if(composing)return;
 clearTimeout(timer);filter();submit()
};
let noteTimer;
function toast(s){$('state').textContent=s;clearTimeout(noteTimer);noteTimer=setTimeout(()=>$('state').textContent='',2300)}
document.addEventListener('keydown',e=>{if(e.key==='Escape')toggleMeta(false)});
function selectRank(b,animate){
   const data=db.detail[book.entries[current].game],i=Number(b.dataset.rank),panel=b.closest('.level-panel');
   panel.querySelectorAll('[data-rank]').forEach(btn=>btn.setAttribute('aria-pressed',String(btn===b)));
   const el=panel.querySelector('.effect');
   el.querySelector('small').textContent=data.compat+'　·　'+i+' 级';
   el.querySelector('strong').textContent=data.ranks[i];
   if(animate&&motion())el.animate([{opacity:.45,transform:'translateY(4px)'},{opacity:1,transform:'none'}],{duration:170,easing:'ease-out'});
}
function toggleMeta(open){$('meta').hidden=!open;$('snapshot').setAttribute('aria-expanded',String(open))}
document.addEventListener('click',async e=>{
 const b=e.target.closest('button');
 if(b?.id==='snapshot'){toggleMeta($('meta').hidden);return}
 toggleMeta(false);
 if(!b)return;
 if(b.id==='copy'){
   const dest=location.href.split('#')[0]+pathFor(current);
   try{await navigator.clipboard.writeText(dest);toast(location.protocol==='file:'?'本机链接已复制':'链接已复制')}catch{toast('未能写入剪贴板，链接已显示');const value=document.createElement('input');value.value=dest;value.readOnly=true;value.setAttribute('aria-label','当前词条链接');value.className='manual';$('answer').querySelector('.manual')?.remove();$('answer').querySelector('article').prepend(value);value.select()}
   return;
 }
 if(b.dataset.grade!==undefined){switchGrade(b);return}
 if(b.dataset.part!==undefined){await passage(b);return}
 if(b.dataset.recall||b.dataset.payout){
   chooseRecall(b.dataset.recall||recallValue('recall'),b.dataset.payout||recallValue('payout'),true);
   if(b.dataset.payout&&/^(佩里塔叛乱|The Perita Rebellion)\s*[abc]\s*轮?$/i.test(q.value)){
     q.value='佩里塔叛乱 '+b.dataset.payout+' 轮'
   }
   history.replaceState(record(),'',pathFor(current,q.value));return
 }
 if(b.dataset.stage){swapPool(b);history.replaceState(record(),'',pathFor(current,q.value));return}
 if(b.id==='more'){limit+=40;rows();$('r'+(limit-40))?.focus({preventScroll:true});return}
 if(b.id==='clear'){change(mode);q.focus();return}
 if(b.dataset.scope){change(Number(b.dataset.scope),q.value);return}
 if(b.dataset.mode!==undefined){change(+b.dataset.mode);return}
 if(b.dataset.atlas||b.dataset.piece||b.dataset.view){
   if(b.dataset.atlas)setAtlas(b.dataset.atlas);
   else setPiece(b.dataset.piece||b.dataset.view);
   if(b.dataset.view){
     const active=document.querySelector('[data-piece][aria-pressed=true]');
     active.focus({preventScroll:true});
     if(active.getBoundingClientRect().top<84)active.scrollIntoView({block:'center',behavior:motion()?'smooth':'instant'})
   }
   history.replaceState(record(),'',pathFor(current,q.value));return
 }
 if(b.dataset.query){change(mode,b.dataset.query);return}
 if(b.dataset.i!==undefined){save();submit(+b.dataset.i);$('answer').focus({preventScroll:true});return}
 if(b.dataset.location){change(2,b.dataset.location);return}
 if(b.dataset.rank!==undefined){
   selectRank(b,true);
   if(!typed)history.replaceState(record(),'',pathFor(current,q.value));
   return
 }
 if(b.dataset.wiki){clearTimeout(timer);save();typed=false;mode=3;q.value='';navigation();filter(b.dataset.wiki,true);push();toArticle();return}
 if(b.dataset.offset!==undefined){b.disabled=true;await readSection(b.closest('#reading'),Number(b.dataset.offset));return}
 if(b.id==='fulltext'){await fullText();return}
 if(b.dataset.term){
   clearTimeout(timer);save();typed=false;mode=1;q.value='';navigation();filter(b.dataset.term,true);push();toArticle();$('answer').focus({preventScroll:true});return
 }
 if(b.dataset.link){clearTimeout(timer);follow(b.dataset.link);return}
});
$('answer').addEventListener('toggle',e=>{
 if(e.target.open&&motion())e.target.querySelector('.fold')?.animate([{opacity:.1,transform:'translateY(-4px)'},{opacity:1,transform:'none'}],{duration:180,easing:'ease-out'})
},true);
restore(history.state);
