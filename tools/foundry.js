// The public foundry package supplies all labels, references and counts.
function atlasFilter(){
 const q=norm($('q').value);
 return q.includes('道场研究')?'research':q.includes('道场')?(q.includes('部件')?'dojo-parts':'dojo'):q.includes('商城')?'market':
        q.includes('系列任务')?'quest':q.includes('回廊')?'circuit':'all'
}
function atlasList(filter){
 const {plans,filters}=book.foundry;
 const ids=Object.keys(plans).filter(k=>filter==='all'||plans[k].filters.includes(filter))
    .sort((a,b)=>book.entries[a].en.localeCompare(book.entries[b].en,'en'));
 return '<div class="atlas-count"><span>'+html(filters[filter])+'　·　'+ids.length+' 套</span><small>按英文名排列</small></div><div class="atlas-list">'+ids.map(k=>{
   const paths=plans[k].filters.filter(f=>!['replacement','research'].includes(f));
   const hint=filter==='dojo'||filter==='research'?mainRoute(book.foundry.frames[k][filter==='research'&&paths.includes('dojo-parts')?1:0]):paths.slice(0,2).map(f=>filters[f]).join(' · ');
   const name=book.entries[k].en;
   return '<button data-link="'+k+'"><strong>'+html(name)+'</strong><small>'+html(hint)+'</small>'+icon('next',15)+'</button>'
 }).join('')+'</div>'
}
function atlasPage(){
 const {filters,plans}=book.foundry,active=atlasFilter();
 return '<div class="atlas-nav" role="group" aria-label="获取方式">'+book.foundry.order.map(k=>
   '<button aria-pressed="'+(k===active)+'" data-atlas="'+k+'">'+html(filters[k])+'<small>'+Object.values(plans).filter(p=>k==='all'||p.filters.includes(k)).length+'</small></button>').join('')+
   '</div><div class="atlas-results" aria-live="polite">'+atlasList(active)+'</div>'
}
function setAtlas(filter){
 const area=document.querySelector('.atlas-results');
 if(!area||!Object.hasOwn(book.foundry.filters,filter))return;
 document.querySelectorAll('[data-atlas]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.atlas===filter)));
 area.innerHTML=atlasList(filter);revealPage(area)
}
function revealPage(el){
 if(motion())el.animate([{opacity:.48,transform:'translateY(4px)'},{opacity:1,transform:'none'}],{duration:225,easing:'cubic-bezier(.22,.75,.26,1)'})
}
function blueprintStart(c){
 const family=book.foundry.frames[c.family],q=norm($('q').value);
 if(c.id!==c.family)return family.find(p=>p.entry===c.id||p.recipe===c.game)?.entry||'overview';
 const target=book.foundry.targets[q];
 return target==='bill'||family.some(p=>p.entry===target)?target:'overview'
}
function framePanel(c){
 const owner=c.family,parts=book.foundry.frames[owner],start=blueprintStart(c);
 const tabs=[['overview','整套'],...parts.map(p=>[p.entry,p.label.replace('头部神经光元','头部')]),['bill','用料']];
 return '<section class="frame-panel" data-owner="'+owner+'"><div class="frame-heading"><h3>'+icon('frame')+html(book.entries[owner].zh)+' · 获取</h3><button data-link="frame-atlas">全图册'+icon('arrow',15)+'</button></div>'+
 '<div class="frame-tabs'+(parts.length>4?' aspects':'')+'" role="group" aria-label="选择蓝图">'+tabs.map(([k,label])=>'<button data-piece="'+k+'" aria-pressed="'+(k===start)+'">'+html(label)+'</button>').join('')+
 '</div><div class="piece-body" aria-live="polite">'+pieceBody(owner,start)+'</div></section>'
}
const amountCN=n=>n.toLocaleString('zh-CN');
function ruleLabel(r,short){
 const v=html(r.value),k=r.kind;
 const body=({market:v+' 现金',quest:'《'+v+'》',circuit:'当周可选时 · 第 '+v+' 阶',
   dojo:v+(short?'':v==='Dagath 的空阁'?' · 在祭台复制':' · 研究完成后复制'),
   replacement:'完成任务后 · '+v,mission:'欧罗巴 · '+v+' · 需对应定位器'})[k]||v;
 return (k==='market'?amountCN(r.value)+' 现金':body)+(r.rank?' · 集团 '+r.rank+' 级':'')
}
function shortDrop(p){
 const d=p.drops.find(x=>!x.archive);
 if(!d||p.caution&&p.label==='主蓝图')return '';
 if(d.gate)return html(d.display);
 if(d.section.includes('Bounty'))return html(sections[d.section]||d.section);
 return html(d.display)+(p.drops.some(x=>!x.archive&&x.origin!==d.origin)?' 等':'')
}
function mainRoute(p){
 const r=p.routes.map(id=>book.foundry.rules[id]).find(r=>!['circuit','replacement','condition'].includes(r.kind));
 return r?book.foundry.kinds[r.kind]+' · '+ruleLabel(r,true):shortDrop(p)
}
function materialsList(items){
 return '<div class="supply">'+items.map(v=>'<button '+(v.entry?'data-link="'+v.entry+'"':'data-term="'+html(v.game)+'"')+'><span>'+html(v.zh)+'</span><b>× '+amountCN(v.quantity)+'</b></button>').join('')+'</div>'
}
function rewardRows(rows){
 return rows.map(d=>{
  const pct=d.gate?.match(/([\d.]+)%/)?.[1];
  const stage=[stages[d.stage]||d.stage,d.quantity>1?'× '+amountCN(d.quantity):''].filter(Boolean).join(' · ');
  return '<div class="origin-row"><span title="'+html(d.origin)+'">'+html(d.display)+(stage?'<small>'+html(stage)+'</small>':'')+'</span>'+
    '<b>'+(d.gate?'<small>进入奖励池 '+html(pct?pct+'%':d.gate)+'</small>池内 ':'')+html(d.percent)+'%</b></div>'
 }).join('')
}
function pieceBody(owner,key){
 const {frames,plans,rules,kinds}=book.foundry,parts=frames[owner],plan=plans[owner];
 if(key==='overview'){
   return '<div class="parts-summary">'+parts.map(p=>{
    const warning=p.caution?' <small>原表注记</small>':'';
    return '<button data-view="'+p.entry+'"><strong>'+html(p.label)+'</strong><span>'+mainRoute(p)+warning+'</span>'+icon('next',14)+'</button>'
   }).join('')+'</div><div class="foundry-foot"><span>'+parts.length+' 张蓝图 · 各制作一次</span><button data-view="bill">查看全部用料'+icon('arrow',14)+'</button></div>'
 }
 if(key==='bill')return '<div class="bill-total"><span>制作费用合计</span><b>'+amountCN(plan.credits)+' 现金</b></div>'+
    '<p class="note">含整套和各部件的制作费，未计蓝图购买与加速。外部成品按件列出，可点开查其配方。</p>'+materialsList(plan.materials);
 const p=parts.find(x=>x.entry===key);
 const routes=p.routes.map(t=>rules[t]),live=p.drops.filter(d=>!d.archive),past=p.drops.filter(d=>d.archive);
 const line=r=>'<div class="path-row"><strong>'+kinds[r.kind]+'</strong><span>'+ruleLabel(r,false)+'</span>'+aLink(r.source,r.source.includes('wiki.warframe.com')?'Wiki':'DE')+'</div>';
 const primary=routes.filter(r=>!['replacement','circuit'].includes(r.kind)),alt=routes.filter(r=>['replacement','circuit'].includes(r.kind));
 return '<h4><strong>'+html(book.entries[owner].zh+' '+p.label+(p.parent?'蓝图':''))+'</strong><span lang="en">'+html(p.reward)+'</span></h4>'+primary.map(line).join('')+
    (p.caution?'<p class="caution">'+html(p.caution)+'</p>':'')+
    (p.evidence?.length?'<div class="cite source-line reward-evidence">'+p.evidence.map(r=>aLink(r.url,r.label)).join('')+'</div>':'')+
    (live.length?'<div class="origin-header"><span>掉落来源 · '+live.length+' 条</span><span>原表概率</span></div>'+rewardRows(live):'')+
    alt.map(line).join('')+
    (past.length?fold('历史及活动记录 · '+past.length,'<p class="note">仅供查阅，不据此判断当前开放状态。</p>'+rewardRows(past)):'')+
    (p.drops.length?'<div class="cite source-line">'+aLink('https://www.warframe.com/droptables','DE 国际服 PC · '+db.version)+'<span>按原表分行，概率不相加</span></div>':'')+
    '<div class="foundry-foot"><span>'+amountCN(p.credits)+' 现金 · '+(p.seconds/3600)+' 小时</span>'+(key!==current?jump(key):'')+'</div>'+materialsList(p.materials)
}
function setPiece(key){
 const panel=document.querySelector('.frame-panel');
 if(!panel||![...panel.querySelectorAll('[data-piece]')].some(b=>b.dataset.piece===key))return;
 const owner=panel.dataset.owner;
 if(current!==owner&&key!==blueprintStart(book.entries[current])){
   const stateY=panel.getBoundingClientRect().top;
   $('q').value='';filter(owner);
   setPiece(key);
   window.scrollBy(0,document.querySelector('.frame-panel').getBoundingClientRect().top-stateY);
   return
 }
 const el=panel.querySelector('.piece-body');
 panel.querySelectorAll('[data-piece]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.piece===key)));
 el.innerHTML=pieceBody(owner,key);revealPage(el)
}
