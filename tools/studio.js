'use strict';
const $=id=>document.getElementById(id);
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const flags={alerts:'语义风险提示',modifiers:'属性与数值',patterns:'同类句式',number:'数值',term:'术语',condition:'条件',unit:'单位',language:'语言',length:'截断',markup:'疑似标记',plain:'常规'};
const states={open:'未处理',skip:'已排除',approved:'已校订',hold:'需复核'};
let page,topic='tau',offset=0,epoch=0,current,dirty=false,timer,busy=false;
const picked=new Set();
function say(s){$('message').textContent=s;clearTimeout(timer);timer=setTimeout(()=>$('message').textContent='',4500)}
function leave(){return !busy&&(!dirty||confirm('放弃未保存的编辑？'))}
window.onbeforeunload=e=>{if(dirty||busy){e.preventDefault();e.returnValue=true}};
for(const [k,v] of Object.entries(flags))$('flag').add(new Option(v,k));
$('theme').onclick=()=>{$('theme').textContent=document.body.classList.toggle('light')?'暗金主题':'浅色阅读'};
function buttons(){
 for(const id of ['hold','skip'])$(id).disabled=!picked.size||busy;
 $('all').textContent=picked.size?'取消选择 · '+picked.size:'全选本页';
}
async function read(args){
 const res=await fetch('/queue?'+new URLSearchParams(args));
 if(res.headers.get('X-Desk-Validation')!=='conditions-v7'){
   const message='校订服务仍在使用旧版校验规则。请先重启服务，再重新加载。';
   if(!dirty)$('detail').textContent=message;
   throw Error(message)
 }
 if(!res.ok){
   if((await res.json()).error==='audit')throw Error('请先运行 python tools/concordance.py 更新检查索引');
   throw Error('读取失败，请重新加载')
 }
 return res.json()
}
async function load(keep){
 const seq=++epoch;
 try{
  const data=await read({offset,topic,q:$('q').value,status:$('status').value,method:$('method').value,flag:$('flag').value});
  if(seq!==epoch)return;
  if(!data.total&&offset){offset=0;return load()}
  if(offset&&offset>=data.total){offset=Math.floor((data.total-1)/24)*24;return load()}
  page=data;current=null;dirty=false;picked.clear();buttons();
  const stats=data.stats;
  $('stats').innerHTML=[['总句组',Object.values(stats).reduce((a,b)=>a+b,0)],['已校订',stats.approved],['需复核',stats.hold]].map(([k,n])=>'<span>'+k+'<b>'+Number(n||0).toLocaleString('en-US')+'</b></span>').join('');
  document.querySelectorAll('nav button').forEach(b=>{b.classList.toggle('active',b.dataset.t===topic);b.setAttribute('aria-pressed',b.dataset.t===topic)});
  $('count').textContent=(data.total?offset+1:0)+' – '+(offset+data.rows.length)+'　/　'+data.total.toLocaleString('en-US');
  $('prev').disabled=!offset;$('next').disabled=offset+24>=data.total;
  $('list').innerHTML=data.rows.map((r,i)=>'<div class="row"><input type="checkbox" aria-label="选择第 '+(i+1)+' 组"><button><b>'+esc(r.title)+' · '+states[r.status]+'</b><span>'+esc(r.en)+'</span></button></div>').join('');
  $('list').scrollTop=0;
  document.querySelectorAll('.row').forEach((el,i)=>{
   el.querySelector('input').onchange=e=>{if(e.target.checked)picked.add(i);else picked.delete(i);buttons()};
   el.querySelector('button').onclick=()=>{if(leave())show(i,true)}
  });
  $('detail').textContent=data.total?'正在读取上下文…':'没有匹配的句组，请调整范围或检查项。';
  if(data.total)await show(Math.max(0,data.rows.findIndex(x=>x.stamp===keep)),false)
 }catch(e){say(e.message)}
}
const copy=(label,value,en=false)=>'<section class="copy"><small>'+label+'</small><p '+(en?'class="en" lang="en"':'')+'>'+esc(value)+'</p></section>';
async function show(i,focus){
 const seq=++epoch;
 try{
  const r=await read({stamp:page.rows[i].stamp});
  if(seq!==epoch)return;
  current=r;dirty=false;
  document.querySelectorAll('.row').forEach((row,j)=>row.classList.toggle('active',i===j));
  const x=r.contexts[0],el=$('detail');
  el.innerHTML='<small>EN　/　简体中文　　 <span id="editState">'+states[r.status]+'</span></small><h2>'+esc(r.title)+'</h2>'+
   '<div class="muted">'+esc(x.heading||'导言')+'　·　修订 '+x.rev+'　·　'+r.places+' 处引用</div>'+
   '<div class="tagline">'+r.flags.split(',').map(k=>'<span>'+esc(flags[k])+'</span>').join('')+'</div>'+
   copy('英文原句',r.en,true)+copy('离线初译',r.zh)+
   (r.previousReviews||[]).map(v=>copy('旧版候选的记录 · '+states[v.status]+' · 仅供对照', [v.edit,v.reason].filter(Boolean).join('　'))).join('')+
   (r.method?copy(r.method==='de'?'DE 简中原句匹配':r.method==='rule'?'固定句式 · 候选':'术语保护重译 · 候选',r.alt):'')+
   '<p class="muted">术语候选仅供核对，可能是专名的一部分或存在同名歧义；请结合游戏 ID 和上下文判断。<br>'+[...new Set(JSON.parse(r.terms).map(pair=>pair.join(' · ')))].map(esc).join('　')+'</p>'+
   (r.memory.checks.length?'<p class="review-risk">'+(r.status==='approved'?'校订稿复查':'初译提示')+'　'+esc(r.memory.checks.join(' · '))+'</p>':'')+
   (r.memory.candidate?copy('同类句式 · '+esc(r.memory.candidate[0])+' · 仅供比对',r.memory.candidate[1])+(!r.edit?'<button id="usePattern" type="button">带入编辑框</button>':''):'')+
   (r.memory.examples.length?'<details class="parallel"><summary>相似校订例句　'+r.memory.examples.length+'</summary>'+
   r.memory.examples.map(e=>'<section><small>'+esc(e.title)+' · 修订 '+e.source.rev+' · 第 '+(e.source.line+1)+' 句</small><p lang="en">'+esc(e.en)+'</p><p>'+esc(e.edit)+'</p><small>'+esc(e.reason)+'</small></section>').join('')+'</details>':'')+
   '<details id="references"><summary>查看引用与校订历史</summary>'+r.contexts.map(c=>'<p><a target="_blank" rel="noreferrer" href="http://127.0.0.1:18569/#wiki/'+encodeURIComponent(c.title.replaceAll(' ','_'))+'">'+esc(c.title)+'</a> · '+esc(c.heading||'导言')+' · '+c.rev+' / '+(c.line+1)+'</p>'+(c.before!=null?'<p class="muted">'+esc(c.before)+' <b>'+esc(r.en)+'</b> '+esc(c.after)+'</p>':'')).join('')+
   r.history.map(v=>'<p>'+esc(v.time)+' UTC · '+states[v.status]+'　'+esc(v.reason)+'　'+esc(v.edit)+'</p>').join('')+'</details>'+
   '<section class="copy"><label for="edit">校订稿　·　仅本机保存</label><textarea id="edit" rows="3" maxlength="1600">'+esc(r.edit||r.alt||r.zh)+'</textarea></section>'+
   '<div id="correction" role="alert" hidden></div>'+
   '<input id="reason" aria-label="依据" maxlength="400" placeholder="校订依据或复核原因（必填）"><label><input type="checkbox" id="confirm"> 已核对术语、数字、否定与适用条件</label>'+
   '<div class="actions"><button class="primary" id="approve">保存校订</button><button id="pause">需复核</button><button id="reopen">重新打开</button></div>';
  if(r.places>1){
   $('references').open=true;
   $('references').insertAdjacentHTML('beforeend','<label><input type="checkbox" id="positions"> 已逐处核对，所有引用适用同一译文</label>')
  }
  if(r.flags==='markup'){
   $('approve').disabled=true;
   el.insertAdjacentHTML('beforeend','<p class="muted">疑似页面标记，请单独复核。</p>')
  }
  if($('usePattern'))$('usePattern').onclick=()=>{
    if(dirty&&!confirm('用同类句式替换编辑框里的内容？'))return;
    $('edit').value=r.memory.candidate[1];$('edit').dispatchEvent(new Event('input',{bubbles:true}));$('edit').focus()
  };
  el.oninput=e=>{
    dirty=true;
    if(e.target.id==='edit'){
      $('editState').textContent='编辑中';
      $('confirm').checked=false;
      if($('positions'))$('positions').checked=false;
      $('correction').hidden=true;
      $('edit').removeAttribute('aria-invalid');
      $('edit').removeAttribute('aria-describedby');
    }
  };
  $('approve').onclick=()=>save('approved',[r],$('reason').value);
  $('pause').onclick=()=>{if(leave())save('hold',[r],$('reason').value)};
  $('reopen').onclick=()=>{if(leave())save('open',[r],'')};
  if(focus&&matchMedia('(max-width:800px)').matches)el.scrollIntoView();
  if(focus&&!matchMedia('(prefers-reduced-motion:reduce)').matches)el.animate([{opacity:.5,transform:'translateY(4px)'},{opacity:1,transform:'none'}],{duration:200,easing:'ease-out'})
 }catch(e){say(e.message)}
}
function showCorrection(result){
 const panel=$('correction');
 const message=result.code==='numbers'
   ?'请核对数字、正负号和百分号。'
   :'请将每个属性和对应数值写在同一分句。若涉及多个阶段或条件，可选择「需复核」。';
 const condition=result.code==='condition';
 const comparison=condition
   ?'<p>请在译文中明确保留下列限制。原文有歧义时，可先标记为「需复核」。</p>'+result.details.map(label=>'<p>'+esc(label)+'</p>').join('')
   :result.details.length
   ?'<table><thead><tr><th>核对项</th><th>原文</th><th>校订稿</th></tr></thead><tbody>'+
     result.details.map(([label,expected,actual])=>'<tr><th scope="row">'+esc(label)+'</th><td>'+esc(expected)+'</td><td>'+esc(actual)+'</td></tr>').join('')+
     '</tbody></table>'
   :'<p>'+message+'</p>';
 panel.innerHTML='<strong>未保存 · '+(condition?'请核对适用条件':result.details.length?'数值与对应项不符':'请核对数值')+'</strong>'+comparison;
 panel.hidden=false;
 $('editState').textContent='未保存';
 $('confirm').checked=false;
 $('edit').setAttribute('aria-invalid','true');
 $('edit').setAttribute('aria-describedby','correction');
 panel.scrollIntoView({block:'nearest'});
}
async function save(status,rows,reason){
 if(busy||!rows.length)return;
 if(status!=='open'&&!reason?.trim())return say('请填写依据或原因');
 if(status==='approved'&&!$('confirm').checked)return say('请先核对译文并勾选确认');
 say('');
 busy=true;buttons();
 const controls=Array.from(document.querySelectorAll('main input,main textarea,main select,main button')).filter(el=>!el.disabled);
 controls.forEach(el=>el.disabled=true);
 try{
  const res=await fetch('/queue',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({status,reason,rows:rows.map(({seq,stamp})=>({seq,stamp})),edit:$('edit').value,positions:$('positions')?.checked?current.contexts.map(c=>[c.id,c.rev,c.part,c.line]):null,checked:$('confirm').checked})});
  const result=await res.json();
  if(res.status===422&&result.error==='modifier')return showCorrection(result);
  if(!res.ok)return say(result.error==='stale'?'记录已更新，请刷新后核对':'未保存，请核对数值和译文');
  dirty=false;say('本机已保存 '+result.saved+' 组');await load(current.stamp)
 }catch{say('写入状态未知，请刷新核对')}finally{
  controls.forEach(el=>el.disabled=false);
  busy=false;buttons();
  $('prev').disabled=!offset;
  $('next').disabled=offset+page.rows.length>=page.total;
 }
}
$('all').onclick=()=>{
 const fill=!picked.size;
 document.querySelectorAll('.row input').forEach(x=>{x.checked=fill;x.dispatchEvent(new Event('change'))})
};
for(const k of ['hold','skip'])$(k).onclick=()=>{
 if(!leave())return;
 const rows=[...picked].map(i=>page.rows[i]);
 if(rows.some(r=>r.status==='approved'))return say('已校订的记录请单独重新打开');
 const reason=prompt('将 '+rows.length+' 组改为「'+states[k]+'」，请填写原因');
 if(reason)save(k,rows,reason)
};
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{if(leave()){topic=b.dataset.t;offset=0;load()}});
for(const id of ['status','flag','method'])$(id).onchange=()=>{if(leave()){offset=0;load()}};
$('q').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing&&leave()){offset=0;load()}};
$('q').onsearch=()=>{if(!$('q').value&&leave()){offset=0;load()}};
$('next').onclick=()=>{if(leave()){offset+=24;load()}};
$('prev').onclick=()=>{if(leave()){offset-=24;load()}};
load();
