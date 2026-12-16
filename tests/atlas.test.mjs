import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {openAtlas,changes} from '../examples/atlas_reader.mjs';

const calls=[];
const read=async name=>{
  calls.push(name);
  return readFile(new URL('../v2/'+name,import.meta.url));
};
const a=await openAtlas(null,null,read);
assert.deepEqual(calls,['manifest.json','names.json']);
assert.equal(a.search('__proto__').status,'missing');
assert.equal(a.search('Loki Prime').status,'match');
assert.notDeepEqual(a.search('Loki'),a.search('Loki Prime'));
assert.equal(a.search(' 膛线 ').status,'choose');
const ids=a.search('Serration').ids;
assert.deepEqual((await a.batch(ids)).map(c=>c.facts.maxRank).sort((x,y)=>x-y),[3,5,10]);
const all=await a.all();
assert.equal(all.length,4338);
assert.equal(calls.length,18);
assert.equal(all.flatMap(c=>c.recipes||[]).length,1856);
for(const c of all){
  assert(a.search(c.en).ids.includes(c.id));
  assert(a.search(c.zh).ids.includes(c.id));
}
const b=await openAtlas(null,a,read);
await b.all();
assert.equal(calls.length,19);
assert.deepEqual(changes({a:[1],b:[2]},{a:[2],c:[1]}),{removed:['b'],added:['c'],changed:['a']});
await assert.rejects(a.get('../names'),/unknown/);
const bad=await openAtlas(null,null,async name=>{
  const raw=await read(name);
  if(name.startsWith('part-'))raw[10]^=1;
  return raw;
});
await assert.rejects(bad.get(ids[0]),/integrity/);
assert.equal((await a.get(ids[0])).en,'Serration');
console.log('Atlas verified',a.version,all.length);
