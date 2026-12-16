const $=id=>document.getElementById(id), book=db.book, html=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const paths={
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
const types={'任务':'star','蓝图':'paper','战甲':'frame','剧情':'book','装备':'box','更新':'stack','地图':'map','材料':'box','遗物':'box','Mod':'mod','赋能':'mod','公告':'paper'};
const tabs=['知识词条','双语术语','掉落表','维基索引'], modes=['entry','term','drop','wiki'],icons=['book','globe','box','stack'];
const hints=['搜索词条、物品或问题','简中、英文或完整游戏 ID','奖励英文名、任务或轮次','英文 Wiki 标题或章节'];
const tries=[['黑产 C 轮','Loki','膛线','Forma','Tau'],['Serration','Loki','神经元'],['Vondar Stock','Forma Blueprint','Racket'],['Racket','Loki','Brysko']];
const variants=new Map(Object.values(book.entries).filter(a=>a.variant).map(a=>[a.game,a.variant]));
const snapshotKey=book.sources['drops.html'].revision.slice(0,12);
const prepared = [Object.values(book.entries).map(a=>[a.id,a.zh,a.variant||(a.zh===a.en?a.type:a.en),types[a.type],[a.zh,a.en,a.type,...a.alias]]),
 db.terms.map(([zh,en,id,cat,,alt])=>[id,zh,variants.get(id)||en+(db.extra[id]&&cat==='ExportUpgrades'?' · '+(db.extra[id].match(/最高等级为 (\d+ 级)/)?.[1]||''):''),'globe',[zh,en,id,alt||'']]),
 db.drops.map(([name,origin,stage,ch,,gate,block,pos])=>[snapshotKey+'-'+block+'-'+pos,name,[origin,stage,ch+'%'].filter(Boolean).join(' · '),'box',[name,origin,stage]]),
 db.index.map(a=>[a.title,a.title.replaceAll('_',' '),a.sections.join(' · ')||'Wiki','stack',[a.title,a.title.replaceAll('_',' '),...a.sections]])];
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
 Array.from(nav.children).forEach((b,i)=>{if(i===mode)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')});
 indicator();$('q').placeholder=hints[mode];$('quick').innerHTML='<span>试试</span>'+tries[mode].map(x=>'<button data-query="'+x+'">'+x+'</button>').join('');
}
const sourceNames={'wiki-racket':'英文 Wiki · 黑产','loki-market':'英文 Wiki · Loki','de-forum':'DE 官方论坛','drops.html':'DE 国际服 PC 掉落表','pc45.html':'DE · 更新 45','pc305.html':'DE · 更新 30.5','tau.html':'DE · Tau 简中公告'};
function content(c){
 let s='';
 if(c.cycle){
   const cycle=c.cycle;
   s='<div class="timeline"><div class="caption"><b>普通星图 · 奖励轮次</b><span>每 '+cycle.groups+' 组结算一次</span></div><div class="steps">'+cycle.order.map((t,i)=>'<div class="step"><i>'+html(t)+'</i><span>'+(i+1)*cycle.groups+' 组</span><small>'+['可撤离','继续任务','首次 B 轮','首次 C 轮'][i]+'</small></div>').join('')+'</div></div>';
 }
 s+='<div class="part"><h3>'+icon('list')+(c.cycle?'任务说明':'详细资料')+'</h3><div class="lex">'+c.rows.filter((r,i)=>!c.cycle||i>0).map(r=>cell(r.title,r.value)).join('')+'</div></div>';
 if(c.facts.length)s+=fold('奖励记录 · '+c.facts.length,'<p class="note">按原表入口与阶段分列。重复表块不合并概率。</p>'+c.facts.map(k=>{
  const r=book.facts[k];
  return '<div class="cell"><span>'+html(r.reward)+'<small>'+html([r.origin,r.stage].filter(Boolean).join(' · '))+'</small></span><b>'+html(r.percent)+'%</b></div>'
 }).join(''),'box');
 const refs=[...new Set([...c.sources,...c.rows.flatMap(r=>r.sources)])];
 s+=fold('来源与版本',refs.map(k=>{
  const f=book.sources[k];
  return '<div class="cite">'+aLink(f.url,sourceNames[k]||k)+(f.history?'　'+aLink(f.history,'贡献历史'):'')+'<p>'+html([...(c.sources.includes(k)?['摘要']:[]),...c.rows.filter(r=>r.sources.includes(k)).map(r=>r.title)].join(' · '))+'</p></div>'
 }).join('')+'<p class="note">复核于 '+html(c.reviewed)+(c.game?'　 /　'+html(c.game):'')+'</p>','book');
 return s+'<div class="part"><h3>关联阅读</h3><div class="links">'+c.links.map(jump).join('')+'</div></div>';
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
  const prime=normalize($('q').value)==='lokiprime';
  el.innerHTML='<div class="empty"><span class="smallcap">'+icon('lens')+tabs[mode]+'</span><h2>'+(hits.length?'请选择具体条目':reason.reason?'获取条件不匹配':'没有匹配结果')+'</h2><p>'+html(reason.reason||(hits.length?'找到 '+hits.length+' 条记录，请按名称与版本选择。':prime?'当前知识词条未收录 Loki Prime。普通 Loki 的获取规则不适用。':'请检查名称或切换到其他资料范围。'))+'</p>'+(reason.see?jump(reason.see):'')+'</div>';
  return;
 }
 let [,zh,en,ico]=row,k=tabs[mode],lead='',body='';
 if(mode===0){
   const c=book.entries[current];k=c.type;en=c.en;lead=html(c.summary);body=content(c);
   if(c.cycle)lead=lead.replace('第二组可撤离','<span class="together">第二组可撤离</span>').replace('第八组首次结算 C 轮','<strong>第八组首次结算 C&nbsp;轮</strong>');
   if(c.variant)k+='　/　'+c.variant;
 }else if(mode===1){
   const [a,b,id,cat,status,other]=db.terms[index];k=titles[cat]||cat;en=b;lead=html(db.extra[id]||cmp[status]);
   body='<div class="lex">'+cell('DE 简中',a)+cell('英文原名',b)+cell('WFCD 对照',other||'未收录')+cell('核对',cmp[status])+cell('类别',cat)+cell('游戏 ID',id)+'</div>';
   const related=Object.values(book.entries).find(e=>e.game===id);if(related)body+='<div class="links">'+jump(related.id)+'</div>';
 }else if(mode===2){
   const [name,src,stage,ch,sec,gate,block,pos]=db.drops[index];en='';k='原表记录';
   lead=gate?'本行数值只对应奖励池内记录，不能当作单次击杀获得率。':'按原始任务与条件列示，重复记录不叠加。';
   body='<div class="lex">'+cell('来源',src)+cell('轮次或阶段',stage||'原表无此字段')+cell('原表行概率',ch+'%')+(gate?cell('表头原文',gate):'')+cell('分区',sec)+cell('表块 / 行',block+' / '+pos)+'</div>'+aLink(book.sources['drops.html'].url,'DE 国际服 PC 掉落表');
 }else{
   const x=db.index[index];en='';lead='定位历史引用。记录的修订号不代表英文 Wiki 当前版本。';
   body='<div class="lex">'+cell('引用章节',x.sections.join(' · ')||'整页')+cell('历史修订',x.revisions.join(' · ')||'仅页面引用')+'</div>'+aLink(x.url,'在英文 Wiki 查看')+'<div class="links">'+x.revisions.map(r=>aLink(x.url.split('#')[0]+'?oldid='+r,'版本 '+r)).join('')+'</div>';
 }
 document.title=zh+' · 星际战甲知识库';
 el.innerHTML='<article><div class="mast"><span class="smallcap">'+icon(ico)+html(k)+'</span><div class="tools"><button id="copy">'+icon('link',17)+'复制链接</button></div></div><div class="title"><h2>'+html(zh)+'</h2>'+(en&&en!==zh?'<em lang="en">'+html(en)+'</em>':'')+'</div><p class="lead">'+lead+'</p>'+body+'</article>';
 if(animate&&motion())el.animate([{opacity:.36,transform:'translateY(5px)'},{opacity:1,transform:'none'}],{duration:200,easing:'cubic-bezier(.21,.77,.24,1)'});
}
function rows(){
 const list=$('list'),{scrollTop,scrollLeft}=list;
 $('total').textContent=hits.length.toLocaleString('en-US');
 $('heading').textContent=$('q').value?'检索结果':tabs[mode]+'目录';
 list.innerHTML=hits.slice(0,limit).map((index,i)=>{
  const [id,zh,en,ico]=prepared[mode][index];
  const suffix=variants.get(id)||book.entries[id]?.variant;
  return '<button id="r'+i+'" class="listrow" data-i="'+i+'"'+(id===current?' aria-current="true"':'')+'>'+icon(ico)+'<span><b>'+html(zh)+(suffix?'<span class="rank"> · '+html(suffix.split('最高 ')[1])+'</span>':'')+'</b><small>'+html(en)+'</small></span>'+(id===current?icon('next',16):'')+'</button>'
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
 const raw=$('q').value,q=norm(raw),match=mode===0?search(book,raw):null;
 const fixed=match?.ids.length?match.ids.map(k=>lookups[mode].get(k)):null;
 const exact=[],other=[],parts=raw.trim().split(/\s+/).map(norm);
 if(!fixed&&match?.status!=='conflict'&&!(mode===0&&q==='lokiprime')){
  words[mode].forEach((fields,i)=>{
   if(!q||fields.includes(q))exact.push(i);
   else if(fields.some(s=>s.includes(q))||parts.every(p=>fields.some(s=>s.includes(p))))other.push(i);
  });
 }
 hits=fixed||exact.concat(other);
 if(id!==undefined)current=id;
 else current=(!q&&hits.length)||match?.status==='match'||(mode!==0&&(hits.length===1||exact.length===1))?prepared[mode][hits[0]][0]:'';
 const index=lookups[mode].get(current);
 if(index!==undefined&&!hits.includes(index))hits.unshift(index);
 active=-1;limit=Math.max(40,hits.indexOf(index)+1);$('clear').hidden=!raw;
 aside.classList.toggle('choosing',!!q&&(!current||typed)&&hits.length>1);
 rows();$('list').scrollTo(0,0);locate();show(animate)
}
const pathFor=(key,q='')=>'#'+modes[mode]+'/'+encodeURIComponent(key)+(q?'?q='+encodeURIComponent(q):'');
function record(){
 const l=$('list');return {key:current,mode,q:$('q').value,y:scrollY,t:l.scrollTop,x:l.scrollLeft,limit,open:[...document.querySelectorAll('details')].map(x=>x.open),focus:document.activeElement?.id}
}
function save(){if(!typed)history.replaceState(record(),'',location.href)}
function push(){
 history.pushState(record(),'',pathFor(current,$('q').value));typed=false
}
function follow(id){
 save();typed=false;mode=0;navigation();filter(id,true);push();toArticle()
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
 if(b.id==='more'){limit+=40;rows();$('r'+(limit-40))?.focus({preventScroll:true});return}
 if(b.id==='clear'){change(mode);q.focus();return}
 if(b.dataset.mode!==undefined){change(+b.dataset.mode);return}
 if(b.dataset.query){change(mode,b.dataset.query);return}
 if(b.dataset.i!==undefined){save();submit(+b.dataset.i);$('answer').focus({preventScroll:true});return}
 if(b.dataset.link){clearTimeout(timer);follow(b.dataset.link);return}
});
$('answer').addEventListener('toggle',e=>{
 if(e.target.open&&motion())e.target.querySelector('.fold')?.animate([{opacity:.1,transform:'translateY(-4px)'},{opacity:1,transform:'none'}],{duration:180,easing:'ease-out'})
},true);
restore(history.state);
