import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {openReference} from '../examples/reference.mjs';
import {openAtlas} from '../examples/atlas_reader.mjs';

const read=(folder)=>name=>readFile(new URL('../'+folder+'/'+name,import.meta.url));
const a=await openAtlas(null,null,read('v2'));
const r=await openReference(null,a,read('v3'));
assert.equal(r.ids.length,28949);
for(const i of r.ids){
  const c=r.page(i);
  assert(r.search(c.title).includes(i));
  if(c.target)assert.equal(r.page(c.target).target,null);
  if(c.guide)assert.equal(c.guide.revision,c.revision);
}
assert.equal(r.heading instanceof Function,true);
assert.equal(await r.heading('Rewards'),'奖励');
assert.equal((await r.metrics('170a77a0367c9686')).shield,550);
assert.equal(r.page(r.search('中断 C 轮')[0]).guide.matrix[3],'BBCC');
assert.equal(r.page(r.search('Gauss Prime')[0]).target,Number(r.search('Gauss/Prime')[0]));
assert.throws(()=>r.page('__proto__'));
assert.deepEqual(await r.relation('constructor'),{uses:[],skills:[]});
const cell=await a.get(a.search('Orokin Cell').ids[0]);
const list=await r.relation(cell.game);
assert(list.uses.some(([id,recipe,n])=>id===a.search('Gauss Prime').ids[0]&&n===5));
const frame=await a.get(a.search('Loki').ids[0]);
assert((await r.relation(frame.facts.abilityIds[0])).skills.includes(frame.id));
await assert.rejects(openReference(null,{version:'old'},read('v3')),/incompatible/);
await assert.rejects(openReference(null,a,async name=>{
  const raw=await read('v3')(name);
  if(name==='guides.json')raw[2]^=1;
  return raw;
}),/integrity/);
console.log(r.version,r.ids.length,'citations, crosswalk and rollback guards verified.');
