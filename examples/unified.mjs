// Pass a commit-pinned GitHub raw root URL (trailing slash), or an offline byte reader.
export async function createQuery(root, read=async path=>{
  const response=await fetch(new URL(path,root),{credentials:'omit',cache:'no-cache'});
  if(!response.ok) throw Error('HTTP '+response.status);
  return new Uint8Array(await response.arrayBuffer());
}){
  const decode=bytes=>JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
  const m=decode(await read('v4/manifest.json'));
  if(m.schema!==4||m.version!=='v4-'+m.sha256.slice(0,16))throw Error('schema');
  async function checked(name,length,hash){
    const raw=await read(name);
    if(raw.length!==length||length>8e6)throw Error('length '+name);
    const h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),x=>x.toString(16).padStart(2,'0')).join('');
    if(h!==hash)throw Error('integrity '+name);
    return decode(raw);
  }
  const [book,pages]=await Promise.all([checked('v4/lookup.json',m.bytes,m.sha256),
    checked('v3/pages.json',m.wikiBytes,m.wikiHash)]);
  if(Object.keys(book.entries).length!==m.entries)throw Error('count');
  const norm=s=>s.normalize('NFKC').toLowerCase().replace(/\s+/gu,'').replace(/\?+$/,'');
  const names=new Map();
  for(const [key,row] of Object.entries(pages)){
    for(const name of new Set([row[0].replaceAll('_',' '),row[3]].filter(Boolean))){
      const q=norm(name);
      if(!names.has(q))names.set(q,[]);
      names.get(q).push('wiki:'+key);
    }
  }
  function resolve(query){
    const q=norm(query);
    let ids=[];
    if(q.startsWith('wiki:')){
      const value=q.slice(5);
      ids=Object.hasOwn(pages,value)?[q]:names.get(norm(value.replaceAll('_',' ')))||[];
    }else if(q.startsWith('id:')){
      if(Object.hasOwn(book.entries,q.slice(3)))ids=[q.slice(3)];
    }else if(Object.hasOwn(book.exclusions,q)){
      const [see,reason]=book.exclusions[q];
      return {status:'conflict',ids,see,reason};
    }else if(q){
      ids=Object.hasOwn(book.index,q)?book.index[q]:names.get(q)||[];
    }
    return {status:ids.length===1?'match':ids.length?'choose':'missing',ids};
  }
  function get(id){
    if(!id.startsWith('wiki:'))return Object.hasOwn(book.entries,id)?book.entries[id]:null;
    const k=id.slice(5);
    if(!Object.hasOwn(pages,k))return null;
    const [en,revision,target,zh,anchor]=pages[k];
    return {id,en,revision,target,zh,anchor,type:'维基索引',path:'#wiki/'+encodeURIComponent(en)};
  }
  function lookup(queries,kind=null){
    if(!Array.isArray(queries)||queries.length<1||queries.length>100||
       !Array.from(queries).every(s=>typeof s==='string'&&s.trim()&&[...s].length<=256))throw Error('queries');
    if(kind!==null&&(typeof kind!=='string'||!kind.trim()))throw Error('kind');
    const fields=['id','type','en','zh','variant','summary','path','revision','target','anchor'];
    const results=queries.map(query=>{
      const {ids,status,...notes}=resolve(query);
      const options=ids.map(get).filter(e=>kind===null||e.type===kind)
        .map(e=>Object.fromEntries(fields.filter(f=>Object.hasOwn(e,f)).map(f=>[f,e[f]])));
      return {query,status:status==='conflict'?status:options.length===1?'match':options.length?'choose':'missing',options,...notes};
    });
    return {version:m.version,results};
  }
  function skill(frameId,slot){
    if(typeof frameId!=='string'||!Number.isInteger(slot)||slot<1||slot>4)throw Error('skill');
    const id=get(frameId)?.skillSlots?.[slot];
    return id?get(id):null;
  }
  function recall(key,pool){
    const entry=get('perita-rebellion');
    const path=entry?.reading.paths.find(x=>x.key===key);
    if(!path||!['A','B','C'].includes(pool))throw Error('recall');
    return {origin:path.origin,pool,rows:path.pools[pool],sources:entry.reading.sources,
      path:entry.path+'?recall='+key+'&pool='+pool};
  }
  function frames(filterId='all'){
    const {plans,filters}=book.foundry;
    if(!Object.hasOwn(filters,filterId))throw Error('filter');
    return Object.keys(plans).filter(k=>filterId==='all'||plans[k].filters.includes(filterId))
      .sort((a,b)=>get(a).en<get(b).en?-1:get(a).en>get(b).en?1:0);
  }
  function blueprints(entryId){
    const item=get(entryId),frame=item?.family;
    if(!frame)return null;
    const {rules,plans,frames}=book.foundry;
    const parts=frames[frame].map(p=>({...p,routes:p.routes.map(t=>rules[t]),path:'#entry/'+frame+'?piece='+p.entry}));
    const selected=entryId===frame?null:parts.find(p=>p.entry===entryId||p.recipe===item.game)?.entry??null;
    return {frame,parts,selected,plan:plans[frame]};
  }
  function blueprint(query){
    const match=resolve(query);
    const foundry=match.status==='match'?blueprints(match.ids[0]):null;
    if(foundry){
      const targets=book.foundry.targets,key=norm(query);
      if(Object.hasOwn(targets,key))foundry.selected=targets[key];
      foundry.path='#entry/'+foundry.frame+(foundry.selected?'?piece='+foundry.selected:'');
    }
    return {...match,foundry};
  }
  return {resolve,get,lookup,skill,recall,frames,blueprints,blueprint,skillSource:book.skillSource,manifest:m,sources:book.sources};
}
