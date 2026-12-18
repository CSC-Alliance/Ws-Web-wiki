// Structured game data and local source reading share the existing navigation and history.
function sourceNote(game){
 const note=db.prose[game];
 return note?'<div class="official"><div>国际服简中 · 游戏说明</div><p>'+html(note)+'</p></div>':''
}
function itineraries(t){
 const order=t.id==='perita',cells=t.links.slice(0,order?6:7).filter(k=>db.topics[k]?.origin);
 return '<div class="part"><h3>'+icon('map')+(order?'节点解锁顺序':'星图任务')+'</h3><div class="stations">'+cells.map((k,i)=>{
  const x=db.topics[k];
  return '<button data-link="'+k+'"><i>'+(order?'0'+(i+1):icon('star',16))+'</i><span><b>'+html(order?x.node:x.zh)+'</b><small>'+html(order?x.zh:x.en)+'</small></span>'+icon('next',14)+'</button>'
 }).join('')+'</div></div>'
}
function chart(t){
 const levels=t.parts[0][3];
 return '<div class="part"><h3>'+icon('frame')+'Brysko · 部件与接取地点</h3><div class="hubs">'+t.parts.map(([part,hub],i)=>
  '<div><i>0'+(i+1)+'</i><b>'+html(part)+'</b><span>'+html(hub)+'</span></div>').join('')+'</div></div>'+
  '<div class="part"><h3>'+icon('list')+'最终阶段 · 单件概率</h3><div class="matrix odds"><table><thead><tr><th>原表等级</th>'+t.parts.map(p=>'<th scope="col">'+(p[0]==='头部神经光元'?'头部':html(p[0]))+'</th>').join('')+'</tr></thead><tbody>'+
    levels.map(([label],i)=>'<tr><th scope="row">'+label+'</th>'+t.parts.map(p=>'<td>'+p[3][i][1]+'%</td>').join('')+'</tr>').join('')+'</tbody></table></div></div>'
}
function poolItems(t,stage){
 const rows=t.pools[stage];
 return rows.map(([name,en,p])=>'<div class="prize"><span lang="zh" title="'+html(en)+'">'+html(name)+'</span><strong>'+html(p)+'%</strong></div>').join('')
}
function knownIssueNote(t){
 const issue=t.knownIssue;
 return issue?'<div class="official known-issue"><div>PC '+html(issue.version)+' · 已知问题</div><p>'+
    html(issue.text)+'　'+aLink(issue.source,'查看 DE 当前状态')+'</p></div>':''
}
function prizes(t){
 const stages=Object.keys(t.pools),wanted=norm($('q').value).match(/([abc])轮?$|轮([abc])$/i);
 const prefer=(wanted?.[1]||wanted?.[2]||'').toUpperCase();
 const stage=stages.includes(prefer)?prefer:stages[0];
 return '<div class="part prizes" data-activity="'+html(t.id)+'"><h3>'+icon('box')+'星图奖励<span>单行概率</span></h3>'+
 (stages.length>1?'<div class="pool-tabs" role="group" aria-label="选择奖励池">'+stages.map(x=>'<button data-stage="'+x+'" aria-pressed="'+(x===stage)+'">'+x+' 轮<small>'+t.pools[x].length+' 项</small></button>').join('')+'</div>':'')+
 '<div class="prize-list" aria-live="polite">'+poolItems(t,stage)+'</div><p class="note">DE PC　·　'+dropDateStamp()+(t.blocks.length>1?'　·　相同表块仅列一次':'')+'</p></div>'
}
function dropDateStamp(){
 const [day,month,year]=String(db.version||'').replace(',','').split(/\s+/);
 const index=['January','February','March','April','May','June','July','August','September','October','November','December'].indexOf(month)+1;
 return /^\d{1,2}$/.test(day||'')&&index>0&&/^\d{4}$/.test(year||'')?
  year+'.'+String(index).padStart(2,'0')+'.'+String(Number(day)).padStart(2,'0'):String(db.version||'DE PC');
}
function rotationGuide(rotation,knownSources=[]){
 if(!rotation)return '';
 const steps=rotation.pattern.map((stage,index)=>{
  const point=rotation.milestones[index];
  return '<li class="rotation-step"><span class="rotation-round">'+String(index+1).padStart(2,'0')+'</span>'+
   '<span class="rotation-pool">'+html(stage)+'</span><span class="rotation-copy"><b>'+html(point.when)+'</b><small>'+html(point.label)+'</small></span></li>'
 }).join('');
 const known=new Set(knownSources);
 const sources=rotation.sources.map(key=>{
  const source=book.sources[key];
  return source&&!known.has(source.url)?aLink(source.url,(sourceNames[key]||key)+(source.revision?' · '+source.revision:'')):'';
 }).filter(Boolean).join('　');
 return '<section class="part rotation-guide" aria-label="奖励轮次"><div class="rotation-head"><div><h3>'+icon('box')+'奖励轮次</h3><p>A-A-B-C · 每次结算对应一个奖励池</p></div><span>四次一循环</span></div>'+
  '<ol class="rotation-track">'+steps+'</ol>'+
  (rotation.condition?'<p class="rotation-condition">'+html(rotation.condition)+'</p>':'')+
  '<p class="rotation-evidence">'+html(rotation.basisNote)+' '+html(rotation.cycleNote)+'</p>'+
  (sources?'<div class="rotation-sources" aria-label="轮次依据">'+sources+'</div>':'')+'</section>';
}
function fieldGuide(c,t){
 if(t.type==='敌人'){
  const searchDrop=t.labelSource==='project'?'<div class="links"><button data-location="'+html(t.en)+'" class="minor">检索同名掉落来源'+icon('arrow',14)+'</button></div>':'';
  return '<div class="lex">'+cell('地区',t.zone)+cell('派系',t.faction)+(t.role?cell('类型',t.role):'')+
    (t.scans?cell('资料库扫描',t.scans+' 次'):'')+'</div><p class="note">地区记录不表示该地区所有节点都会出现此敌人。</p>'+
    searchDrop+'<div class="cite">'+(t.labelSource==='project'?'名称采用项目词表 · ':'')+aLink(t.sources[0],'WARFRAME Wiki contributors · '+t.stamp.slice(0,10))+'　'+aLink('https://github.com/420gaming420/wf-wiki-module-data/tree/'+db.modules,'模块快照')+'　'+aLink('https://creativecommons.org/licenses/by-nc-sa/3.0/','CC BY-NC-SA 3.0')+'</div>'+refDetails(c,c.links)
 }
 const map=['fornax','perita'].includes(t.id);
 let text=map?itineraries(t):t.parts?chart(t):'';
 text+='<div class="lex">'+cell(t.id==='tau-fixes'?'玩法变化':'行动要点',t.how)+cell(t.parts?'档位说明':'注意事项',t.note)+'</div>';
 text+=rotationGuide(t.rotation,t.sources);
 text+=knownIssueNote(t);
 if(t.pools)text+=prizes(t);
 if(c.id==='meso-change')text+=['Meso_V21','Meso_V20'].map(k=>db.relics[k]?relicTable(db.relics[k]):'').join('');
 let links=c.links.filter(k=>!map||!db.topics[k]?.origin);
 text+='<div class="cite links">'+t.sources.map(s=>aLink(s,s.endsWith('droptables')?'DE 掉落表':s.startsWith('https://forums.warframe.com/topic/1536391-')?'DE 简中 · 热修 45.0.2':s.endsWith('-0')?'更新 45':'热修 45.0.'+s.slice(-1))).join('')+'</div>';
 if(map){
   const units=Object.values(db.topics).filter(x=>x.zone===t.zh)
   text+=fold('地区敌人 · '+units.length+' 个','<div class="links">'+units.map(u=>jump(u.id)).join('')+'</div>','map')
 }
 return text+refDetails(c,links)
}
function swapPool(btn){
 const parent=btn.closest('.prizes'),p=parent.querySelector('.prize-list'),stage=btn.dataset.stage;
 parent.querySelectorAll('[data-stage]').forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
 p.innerHTML=poolItems(db.topics[parent.dataset.activity],stage);
 if(motion())p.animate([{opacity:.45,transform:'translateY(3px)'},{opacity:1,transform:'none'}],{duration:210,easing:'ease-out'});
}
function chapterButtons(info){
 if(!info.chapters?.length)return '';
 const choices=info.chapters.map(([id,title,,size,tables])=>'<button data-part="'+id+'" aria-pressed="false">'+html(!title?'导言':Object.hasOwn(refTopics,title)?refTopics[title]:title)+(tables?' · 表 '+tables:'')+'</button>');
 return '<div class="part"><h3>'+icon('book')+'按章节阅读</h3><div class="chapter-choose">'+
 choices.slice(0,16).join('')+(choices.length>16?fold('其余 '+(choices.length-16)+' 节','<div class="chapter-choose">'+choices.slice(16).join('')+'</div>'):'')+
 '</div><div class="chapter-text" aria-live="polite"></div></div>'
}
function templateReading(items){
 const cards=[],choices=[],links=new Set(),terms=new Set(),articles=new Map();
 for(const [name,target,kind,ids] of items||[]){
   if(kind==='article'&&Object.hasOwn(pages,ids[0])){
     articles.set(ids[0],refButton(pages[ids[0]][0],ids[1]));continue
   }
   if(kind==='term'&&lookups[1].has(ids[0])){terms.add(ids[0]);continue}
   if(kind==='title'||!ids.length||!ids.every(k=>Object.hasOwn(book.entries,k)))continue;
   if(kind==='card'){
     const c=book.entries[ids[0]];
     cards.push('<section class="bound"><small>'+html(c.type)+'　/　关联词条</small><h4>'+html(c.zh)+'</h4><p>'+html(c.summary)+'</p><button class="minor" data-link="'+html(c.id)+'">查看详情'+icon('arrow',16)+'</button></section>')
   }else if(kind==='choose'){
     choices.push('<div class="bound"><small>同名版本　/　'+html(target)+'</small><div class="links">'+ids.map(jump).join('')+'</div></div>')
   }else links.add(ids[0]);
 }
 const more=[...links].map(jump).concat([...articles.values()],[...terms].map(id=>{
   const [zh,en]=db.terms[lookups[1].get(id)];
   return '<button class="minor" data-term="'+html(id)+'">'+html(zh)+(en===zh?'':' · '+html(en))+icon('arrow',16)+'</button>'
 }));
 return cards.join('')+choices.join('')+(more.length?fold('模板关联 · '+more.length+' 项','<div class="links">'+more.join('')+'</div>','link'):'')
}
async function passage(btn){
 const frame=btn.closest('#reading'),pane=frame.querySelector('.chapter-text'),id=frame.dataset.pid;
 const seq=String(1+Number(frame.dataset.seq||0));frame.dataset.seq=seq;
 const part=btn.dataset.part,start=btn.dataset.start||'0';
 btn.disabled=true;
 try{
   const p=await requestLibrary({id,part,start});
   if(!frame.isConnected||frame.dataset.seq!==seq||p.revision!==pages[id][1])return;
   if(start==='0'){
     frame.querySelectorAll('.chapter-choose button').forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
     pane.innerHTML='<p class="note">英文历史正文　·　'+p.calls+' 处模板调用　·　'+p.tables+' 张表<br>仅显示可提取文字。下列资料按模板名称与 DE 导出匹配，复杂内容请对照源文。</p>'+templateReading(p.bindings)
   }else btn.remove();
   if(p.parallel?.length)pane.insertAdjacentHTML('beforeend',p.parallel.map(([en,zh])=>
     '<div class="official"><div>DE 国际服简中 · 英文原句匹配</div><p>'+html(zh)+'</p><small lang="en">'+html(en)+'</small></div>').join(''));
   if(p.terms.length)pane.insertAdjacentHTML('beforeend','<div class="lexemes">'+p.terms.map(([en,zh])=>'<span>'+html(en)+' · '+html(zh)+'</span>').join('')+'</div>');
   const rest=p.plain.split('\n').filter(line=>!p.parallel?.some(([en])=>en===line.trim())).join('\n');
   if(rest||(!p.parallel?.length&&!p.bindings?.some(x=>x[3].length))){
     const para=document.createElement('p');para.lang='en';para.textContent=rest||'本节没有独立文字，可查看源文。';pane.append(para);
   }
   for(const table of (p.grids||[])){
     const rows=table.map((r,i)=>'<tr>'+r.map((v,j)=>(!i||!j?'<th>'+html(v)+'</th>':'<td>'+html(v)+'</td>')).join('')+'</tr>');
     pane.insertAdjacentHTML('beforeend','<div class="matrix original-table" tabindex="0"><table>'+rows.join('')+'</table></div>')
   }
   if(p.next)pane.insertAdjacentHTML('beforeend','<button class="minor" data-part="'+part+'" data-start="'+p.next+'">继续阅读本节</button>')
 }catch{if(frame.dataset.seq===seq)toast('此章节暂不可用，可查看源文')}
 finally{btn.disabled=false}
}

function relicGrade(group,n){
 const rows=group.grades[n][1].map(i=>db.drops[i]);
 const total=rows.reduce((sum,r)=>sum+Number(r[3]),0),duplicates=new Set(rows.map(r=>r[0])).size!==rows.length;
 const warning=Math.abs(total-100)>.05?'原表所列行合计 '+Number(total.toFixed(2))+'%，未列部分不作推算。':duplicates?'同名条目占据不同奖励位置，按原表分列。':'';
 return '<div class="prize-list">'+rows.map(([name,,stage,p])=>'<div class="prize"><span title="'+html(name)+'">'+html(labels[name]?.[0]||name)+'</span><strong>'+html(p)+'%</strong></div>').join('')+'</div>'+
 (warning?'<p class="note">'+html(warning)+'</p>':'')
}
function relicTable(group,initial=0){
 const key=group.en==='Requiem Relic'?'DE:Requiem_Relic':group.en.replace(/ Relic$/,'').replaceAll(' ','_');
 return '<div class="part prizes" data-relic="'+html(key)+'"><h3>'+icon('box')+html(group.zh)+'<span>开启概率</span></h3>'+
 '<div class="pool-tabs" role="group" aria-label="精炼等级">'+group.grades.map(([grade],i)=>'<button aria-pressed="'+(i===initial)+'" data-grade="'+i+'">'+html(grade)+'</button>').join('')+'</div>'+
 '<div class="pool-body" aria-live="polite">'+relicGrade(group,initial)+'</div><p class="note">'+aLink(book.sources['drops.html'].url,'DE PC · '+dropDateStamp())+'　仅展示开启奖励，获取状态另查。</p></div>'
}
function switchGrade(btn){
 const panel=btn.closest('[data-relic]'),target=panel.querySelector('.pool-body');
 panel.querySelectorAll('[data-grade]').forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
 target.innerHTML=relicGrade(db.relics[panel.dataset.relic],Number(btn.dataset.grade));
 if(motion())target.animate([{opacity:.45,transform:'translateY(3px)'},{opacity:1,transform:'none'}],{duration:210,easing:'ease-out'})
}

function skillMenu(c){
 if(!c.skillSlots)return '';
 return '<div class="part"><h3>'+icon('star')+'技能与强化</h3><div class="stations skill-menu">'+Object.entries(c.skillSlots).map(([slot,k])=>{
  const skill=book.entries[k];
  return '<button data-link="'+k+'"><i>0'+slot+'</i><span><b>'+html(skill.zh)+'</b><small>'+html(skill.en)+'</small></span>'+icon('next',14)+'</button>'
 }).join('')+'</div></div>'
}
function skillDetails(c){
 const {owners,augments,slot}=c.skill,frame=book.entries[owners[0]];
 const text=db.detail[frame.game]?.abilities?.[slot-1];
 const mods=augments.map(k=>{
  const m=book.entries[k],r=db.detail[m.game]?.ranks;
  return '<section class="ability">'+jump(k)+(r?.length?'<p><small>等级 '+(r.length-1)+'</small>　'+html(r.at(-1))+'</p>':'')+'</section>'
 }).join('');
 return (text?'<div class="official"><div>国际服简中 · 技能说明</div><p>'+html(text)+'</p></div>':'')+
 '<div class="part"><h3>'+icon('frame')+'所属战甲</h3><div class="links">'+owners.map(jump).join('')+'</div></div>'+
 (mods?'<div class="part"><h3>'+icon('mod')+'技能强化</h3>'+mods+'</div><div class="cite">DE 游戏导出 · '+aLink('https://github.com/420gaming420/wf-wiki-module-data/tree/'+db.modules,'WARFRAME Wiki contributors · 模块快照')+'　'+aLink('https://creativecommons.org/licenses/by-nc-sa/3.0/','CC BY-NC-SA 3.0')+'</div>':'')+refDetails(c)
}
function readingCard(c){
 const {sources,steps,paths,drops,separateSourceRows,separateSourceRowsNote,eliteUnlockPoints}=c.reading;
 const pool=norm($('q').value).match(/([abc])轮?$/i)?.[1].toUpperCase()||'B';
 const tabs=paths?'<div class="part recall"><h3>'+icon('map')+'选择回忆</h3><div class="pool-tabs" role="group" aria-label="回忆">'+paths.map((x,i)=>
 '<button aria-pressed="'+(i===0)+'" data-recall="'+x.key+'">'+html(x.zh)+'<small>'+html(x.pools.B[0][0])+'</small></button>').join('')+
 '</div><div class="pool-tabs" role="group" aria-label="结算条件">'+['B','A','C'].map((s,i)=>'<button aria-pressed="'+(pool===s)+'" data-payout="'+s+'">'+s+' 池<small>'+['每次遭遇战','每满 3 次','任务完成'][i]+'</small></button>').join('')+'</div><div aria-live="polite" class="prize-list">'+poolItems(paths[0],pool)+'</div><p class="note">DE 国际服 PC · 单行概率 · '+dropDateStamp()+'</p></div>':'';
 const announcements=sources.filter(u=>u.includes('/patch-notes/')||u.startsWith('https://forums.warframe.com/'));
 const references=sources.map(u=>{
  const pc=/^https:\/\/www\.warframe\.com\/en\/patch-notes\/pc\/(\d+(?:-\d+)+)$/.exec(u);
  let label='出处';
  if(u.endsWith('/droptables'))label='DE 官方掉落表';
  else if(u.startsWith('https://wiki.warframe.com/'))label='英文 Wiki · 机制与结算';
  else if(u.endsWith('/pc/41-0-0'))label='DE 简中 · 旧日和平';
  else if(u.startsWith('https://forums.warframe.com/topic/1536391-'))label='DE 简中 · 热修 45.0.2';
  else if(pc)label='DE PC · '+pc[1].replaceAll('-','.');
  else if(announcements.includes(u))label='DE 更新说明'+(announcements.length>1?' '+(announcements.indexOf(u)+1):'');
  return aLink(u,label)
 }).join('');
 const research=eliteUnlockPoints?[...new Set(drops.map(row=>row.stageLabel))].map((label,index)=>{
  const rows=drops.filter(row=>row.stageLabel===label);
  return '<details'+(index===0?' open':'')+'><summary>'+icon('box')+
   html(label+' · '+rows[0].researchPoints.join('／')+' 点')+icon('down',14)+'</summary><div class="fold">'+
   rewardRows(rows.map(row=>({...row,stageLabel:''})))+'</div></details>';
 }).join(''):'';
 const verified=research?'<section class="part"><h3>'+icon('list')+'科研奖励</h3>'+research+'</section>':drops?.length?[
  ['任务结算',drops.filter(r=>r.section==='Missions')],
  ['熔城赏金',drops.filter(r=>r.section==='Tau Fornax Bounty Rewards')],
  ['动态地点奖励',drops.filter(r=>r.section==='Dynamic Location Rewards')],
  ['六人组赏金',drops.filter(r=>r.section==='Hex Bounty Rewards')],
  ['开启奖励 · 完整档',drops.filter(r=>r.section==='Relics'&&c.type!=='遗物')],
  ['虚空余货',drops.filter(r=>r.origin==='Void Surplus')],
  ['敌人掉落',drops.filter(r=>r.origin!=='Void Surplus'&&
   !['Missions','Tau Fornax Bounty Rewards','Dynamic Location Rewards','Hex Bounty Rewards','Relics'].includes(r.section))]
 ].filter(([,rows])=>rows.length).map(([label,rows])=>
  '<section class="part"><div class="origin-header"><span>'+label+'</span><span>原表概率</span></div>'+rewardRows(rows)+'</section>'
 ).join(''):'';
 const caveats=separateSourceRows?.length?'<section class="part"><div class="origin-header"><span>独立原表记录</span><span>原表概率</span></div>'+
  '<p class="note">'+html(separateSourceRowsNote||'DE 原表记录独立列出，未与其他来源合并。')+'</p>'+rewardRows(separateSourceRows)+'</section>':'';
 const relic=c.type==='遗物'&&drops?.some(r=>r.section==='Relics')?db.relics[c.en.replace(/ Relic$/,'').replaceAll(' ','_')]:null;
 return tabs+(steps.length?'<div class="lex">'+steps.map(([k,v])=>cell(k,v)).join('')+'</div>':'')+verified+(relic?relicTable(relic):'')+caveats+
    '<div class="cite links">'+references+'</div>'+refDetails(c,c.links)
}
function recallValue(k){
 return document.querySelector('.recall [data-'+k+'][aria-pressed=true]')?.dataset[k]
}
function chooseRecall(key,pool,animate){
 const panel=document.querySelector('.recall');
 if(!panel)return;
 const paths=book.entries[current].reading.paths;
 const path=paths.find(x=>x.key===key)||paths[0];
 if(!['A','B','C'].includes(pool))pool=recallValue('payout');
 for(const b of panel.querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.recall===path.key||b.dataset.payout===pool));
 const results=panel.querySelector('.prize-list');
 results.innerHTML=poolItems(path,pool);
 if(animate&&motion())results.animate([{opacity:.5,transform:'translateY(3px)'},{opacity:1,transform:'none'}],{duration:210,easing:'ease-out'})
}
