// ES modules, modern browsers on HTTPS/localhost and Node 22+. Use a trusted immutable base.
const encoder=new TextEncoder(),decoder=new TextDecoder('utf-8',{fatal:true});
const sort=value=>Array.isArray(value)?value.map(sort):value&&typeof value==='object'?
  Object.fromEntries(Object.keys(value).sort().map(k=>[k,sort(value[k])])):value;
const canon=value=>encoder.encode(JSON.stringify(sort(value))+'\n');
const sha=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),
                             n=>n.toString(16).padStart(2,'0')).join('');
const norm=s=>s.normalize('NFKC').toLowerCase().replace(/\s+/gu,'');
const cache=new WeakMap();
export function changes(old,next){
  return {added:Object.keys(next).filter(k=>!Object.hasOwn(old,k)).sort(),
    removed:Object.keys(old).filter(k=>!Object.hasOwn(next,k)).sort(),
    changed:Object.keys(next).filter(k=>Object.hasOwn(old,k)&&JSON.stringify(old[k])!==JSON.stringify(next[k])).sort()};
}
export async function openAtlas(base,previous,read=async name=>{
  const url=new URL(name,base);
  if(url.protocol!=='https:'&&!['localhost','127.0.0.1'].includes(url.hostname))throw Error('HTTPS required');
  const res=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(20000)});
  if(!res.ok)throw Error('HTTP '+res.status);
  return new Uint8Array(await res.arrayBuffer());
}){
  const raw=await read('manifest.json');
  if(raw.byteLength>65536)throw Error('large manifest');
  const {version,...m}=JSON.parse(decoder.decode(raw));
  if(m.schema!==2||version!=='v2-'+(await sha(canon(m))).slice(0,16))throw Error('unsupported manifest');
  const required=['names.json',...Array.from('0123456789abcdef',x=>'part-'+x+'.json')];
  if(Object.keys(m.files).length!==17||!required.every(k=>Object.hasOwn(m.files,k))||
     Object.values(m.files).reduce((n,v)=>n+v.count,0)!==2*m.count)throw Error('invalid file set');
  const memory=new Map(),prior=cache.get(previous);
  async function file(name){
    const spec=m.files[name];
    if(!memory.has(name)){
      const data=prior?.get(name)?.sha===spec.sha256?prior.get(name).data:await read(name);
      if(data.byteLength!==spec.bytes||data.byteLength>4194304||await sha(data)!==spec.sha256)
        throw Error('integrity mismatch '+name);
      memory.set(name,{sha:spec.sha256,data:data.slice()});
    }
    const obj=JSON.parse(decoder.decode(memory.get(name).data));
    if(Object.keys(obj).length!==spec.count)throw Error('file count');
    return obj;
  }
  const names=await file('names.json'),index=new Map();
  if(Object.keys(names).length!==m.count)throw Error('index size');
  for(const [id,row] of Object.entries(names)){
    if(!/^[a-f0-9]{16}$/.test(id)||row.length!==5||!/^[a-f0-9]{64}$/.test(row[4]))throw Error('bad index');
    Object.freeze(row);
    for(const label of row.slice(0,2)){
      const key=norm(label);
      if(!index.has(key))index.set(key,new Set());
      index.get(key).add(id);
    }
  }
  function search(term){
    const q=norm(term),ids=Object.hasOwn(names,q)?[q]:[...(index.get(q)||[])].sort();
    return {status:ids.length===1?'match':ids.length?'choose':'missing',ids,version};
  }
  async function batch(ids){
    const parts=new Map();
    for(const id of ids){
      if(typeof id!=='string'||!Object.hasOwn(names,id))throw Error('unknown id');
      if(!parts.has(id[0]))parts.set(id[0],await file('part-'+id[0]+'.json'));
    }
    return Promise.all(ids.map(async id=>{
      const c=parts.get(id[0])[id];
      if(c.id!==id||(await sha(encoder.encode(c.game))).slice(0,16)!==id||!c.summary||
        JSON.stringify(names[id])!==JSON.stringify([c.zh,c.en,c.kind,c.variant||'',await sha(canon(c))]))
        throw Error('inconsistent record '+id);
      return c;
    }));
  }
  const api={version,names:Object.freeze(names),manifest:structuredClone({...m,version}),search,batch,
    get:async id=>(await batch([id]))[0],all:()=>batch(Object.keys(names).sort())};
  cache.set(api,memory);
  return api;
}
