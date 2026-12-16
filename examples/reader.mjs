// Import in modern browsers over HTTPS or Node 20+. For local files pass a byte reader.
export async function load(base, previous=null, read=async file=>{
  const res=await fetch(new URL(file,base),{cache:"no-cache",credentials:"omit"});
  if (!res.ok) throw Error("HTTP "+res.status);
  return new Uint8Array(await res.arrayBuffer());
}) {
  const decode=bytes=>JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
  const m=decode(await read("manifest.json"));
  if(m.schema!==1||m.path!=="catalog.json"||m.update!=="full"||m.bytes>4194304||
     m.version!=="v1-"+m.sha256.slice(0,16))throw Error("unsupported manifest");
  if(previous&&JSON.stringify(previous.manifest)===JSON.stringify(m))return previous;
  const raw=await read(m.path);
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",raw)),
                        n=>n.toString(16).padStart(2,"0")).join("");
  if(raw.length!==m.bytes||hash!==m.sha256)throw Error("catalog integrity mismatch");
  const book=decode(raw);
  if(book.schema!==1||Object.keys(book.entries).length!==m.entries)throw Error("incompatible catalog");
  for(const [id,e] of Object.entries(book.entries)){
    if(id!==e.id||m.removed.includes(id)||!e.summary)throw Error("invalid entry");
  }
  return {...book,manifest:m};
}

export function normalize(s){
  return s.normalize("NFKC").toLowerCase().replace(/\s+/gu,"").replace(/\?+$/,"");
}
export function search(book,term){
  const q=normalize(term);
  if(Object.hasOwn(book.exclusions,q)){
    const [see,reason]=book.exclusions[q];
    return {status:"conflict",ids:[],reason,see};
  }
  const ids=Object.hasOwn(book.index,q)?book.index[q]:[];
  return {status:ids.length===1?"match":ids.length?"choose":"missing",ids};
}
