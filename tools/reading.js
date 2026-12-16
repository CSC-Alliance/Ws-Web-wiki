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
function prizes(t){
 const stages=Object.keys(t.pools),wanted=norm($('q').value).match(/([abc])轮?$|轮([abc])$/i);
 const prefer=(wanted?.[1]||wanted?.[2]||'').toUpperCase();
 const stage=stages.includes(prefer)?prefer:stages[0];
 return '<div class="part prizes" data-activity="'+html(t.id)+'"><h3>'+icon('box')+'星图奖励<span>单行概率</span></h3>'+
 (stages.length>1?'<div class="pool-tabs" role="group" aria-label="选择奖励池">'+stages.map(x=>'<button data-stage="'+x+'" aria-pressed="'+(x===stage)+'">'+x+' 轮<small>'+t.pools[x].length+' 项</small></button>').join('')+'</div>':'')+
 '<div class="prize-list" aria-live="polite">'+poolItems(t,stage)+'</div><p class="note">DE PC　·　2026.12.10'+(t.blocks.length>1?'　·　相同表块仅列一次':'')+'</p></div>'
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
 if(t.pools)text+=prizes(t);
 if(c.id==='meso-change')text+=['Meso_V21','Meso_V20'].map(k=>db.relics[k]?relicTable(db.relics[k]):'').join('');
 let links=c.links.filter(k=>!map||!db.topics[k]?.origin);
 text+='<div class="cite links">'+t.sources.map(s=>aLink(s,s.endsWith('droptables')?'DE 掉落表':s.endsWith('-0')?'更新 45':'热修 45.0.'+s.slice(-1))).join('')+'</div>';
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
 const cards=[],choices=[],links=new Set(),terms=new Set();
 for(const [name,target,kind,ids] of items||[]){
   if(kind==='term'&&lookups[1].has(ids[0])){terms.add(ids[0]);continue}
   if(kind==='title'||!ids.length||!ids.every(k=>Object.hasOwn(book.entries,k)))continue;
   if(kind==='card'){
     const c=book.entries[ids[0]];
     cards.push('<section class="bound"><small>'+html(c.type)+'　/　关联词条</small><h4>'+html(c.zh)+'</h4><p>'+html(c.summary)+'</p><button class="minor" data-link="'+html(c.id)+'">查看详情'+icon('arrow',16)+'</button></section>')
   }else if(kind==='choose'){
     choices.push('<div class="bound"><small>同名版本　/　'+html(target)+'</small><div class="links">'+ids.map(jump).join('')+'</div></div>')
   }else links.add(ids[0]);
 }
 const more=[...links].map(jump).concat([...terms].map(id=>{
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
 '<div class="pool-body" aria-live="polite">'+relicGrade(group,initial)+'</div><p class="note">'+aLink(book.sources['drops.html'].url,'DE PC · 2026.12.10')+'　仅展示开启奖励，获取状态另查。</p></div>'
}
function switchGrade(btn){
 const panel=btn.closest('[data-relic]'),target=panel.querySelector('.pool-body');
 panel.querySelectorAll('[data-grade]').forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
 target.innerHTML=relicGrade(db.relics[panel.dataset.relic],Number(btn.dataset.grade));
 if(motion())target.animate([{opacity:.45,transform:'translateY(3px)'},{opacity:1,transform:'none'}],{duration:210,easing:'ease-out'})
}
