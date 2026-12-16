import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {load,search} from "../examples/reader.mjs";
const file=name=>readFile(new URL("../v1/"+name,import.meta.url));
const book=await load(null,null,file);
assert.equal(await load(null,book,file),book);
const cases=JSON.parse(await readFile(new URL("questions.json",import.meta.url)));
let count=0;
for(const [id,questions] of Object.entries(cases))for(const question of questions){
  assert.deepEqual(search(book,question),{status:"match",ids:[id]});count++;
}
assert.equal(count,100);
for(const term of ["Serration","Tau","膛线"])assert.equal(search(book,term).status,"choose");
for(const term of ["__proto__","constructor","Loki Prime","万噩枪管"])assert.equal(search(book,term).status,"missing");
assert.equal(search(book,"Yareli 主蓝图 道场").status,"conflict");
await assert.rejects(()=>load(null,null,async name=>{
  const bytes=await file(name);
  if(name==="catalog.json")bytes[10]^=1;
  return bytes;
}),/integrity/);
for(const [id,entry] of Object.entries(book.entries)){
  assert.equal(id,entry.id);
  for(const k of entry.links)assert.ok(Object.hasOwn(book.entries,k));
}
process.stdout.write('Verified 100 queries, ambiguity, conflicts, cache and tampering.\n');
