// Use a trusted HTTPS folder with a fixed commit. No remote code is imported.
const norm=v=>v.normalize('NFKC').toLowerCase().replaceAll('_',' ').trim().replace(/\s+/gu,' ');
const bytes=new TextEncoder(),decoder=new TextDecoder('utf-8',{fatal:true});
const sha=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
const sort=obj=>obj&&typeof obj==='object'?Object.fromEntries(Object.keys(obj).sort().map(k=>[k,sort(obj[k])])):obj;
export async function openReference(base,atlas,read=async name=>{
  const url=new URL(name,base);
  if(url.protocol!=='https:'&&!['localhost','127.0.0.1'].includes(url.hostname))throw Error('HTTPS required');
  const r=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(20000)});
  if(!r.ok)throw Error('HTTP '+r.status);
  return new Uint8Array(await r.arrayBuffer());
}){
  const {version,...m}=JSON.parse(decoder.decode(await read('manifest.json')));
  if(m.schema!==3||version!=='v3-'+(await sha(bytes.encode(JSON.stringify(sort(m))+'\n'))).slice(0,16))throw Error('unknown manifest');
  if(atlas&&m.atlas!==atlas.version)throw Error('incompatible atlas');
  const cache=new Map(),index=new Map();
  async function load(k){
    if(cache.has(k))return cache.get(k);
    const file=k+'.json',meta=m.files[file],data=await read(file);
    if(data.byteLength!==meta.bytes||data.byteLength>4194304||await sha(data)!==meta.sha256)throw Error('integrity mismatch');
    const obj=JSON.parse(decoder.decode(data));
    if(Object.keys(obj).length!==meta.count)throw Error('invalid count');
    cache.set(k,obj);
    return obj;
  }
  const pages=await load('pages'),guides=await load('guides');
  for(const [id,[t,r,dest,zh]] of Object.entries(pages)){
    if(!/^\d+$/.test(id)||!t||!r||dest&&!Object.hasOwn(pages,dest))throw Error('invalid citation');
    for(const value of [t,zh,...(guides[id]?.aliases||[])]){
      const label=norm(value);
      if(!label)continue;
      if(!index.has(label))index.set(label,new Set());
      index.get(label).add(id);
    }
  }
  return {version,manifest:structuredClone(m),ids:Object.keys(pages),search:q=>[...(index.get(norm(q))||[])].sort(),
    page(id){
      if(!Object.hasOwn(pages,id))throw Error('unknown page');
      const [title,revision,target,label,anchor]=pages[id];
      const url='https://wiki.warframe.com/w/'+encodeURIComponent(title).replaceAll('%2F','/').replace(/[!'()*]/g,c=>'%'+c.charCodeAt(0).toString(16).toUpperCase())+'?oldid='+revision;
      return {id:String(id),title,revision,url,label,target,anchor,guide:structuredClone(guides[id]||null),snapshot:m.snapshot,source:m.attribution};
    },
    async heading(title){
      const h=await load('headings');
      return Object.hasOwn(h,title)?h[title]:title;
    },
    async metrics(card){
      const info=await load('metrics');
      return Object.hasOwn(info,card)?structuredClone(info[card]):null;
    },
    async relation(game){
      const lookup=async k=>{const data=await load(k);return Object.hasOwn(data,game)?structuredClone(data[game]):[]};
      return {uses:await lookup('uses'),skills:await lookup('skills')};
    }};
}
