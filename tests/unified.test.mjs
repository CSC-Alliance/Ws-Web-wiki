import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createQuery} from '../examples/unified.mjs';

const bytes=file=>readFile(new URL('../'+file,import.meta.url));
const client=await createQuery('',bytes);
const publicData=JSON.parse(await bytes('v4/lookup.json'));
for(const [key,entry] of Object.entries(publicData.entries)){
  assert.deepEqual(client.resolve('id:'+key),{status:'match',ids:[key]});
  assert.deepEqual(client.get(key),entry);
  assert.ok(entry.summary && entry.path==='#entry/'+key);
  for(const target of entry.links||[])assert.ok(client.get(target));
}
for(const k of Object.keys(JSON.parse(await bytes('v3/pages.json')))){
  assert.equal(client.resolve('wiki:'+k).ids[0],'wiki:'+k);
  assert.ok(client.get('wiki:'+k).revision);
}
assert.equal(client.resolve('Yareli 主蓝图 道场').status,'conflict');
assert.equal(client.resolve('膛线').ids.length,3);
assert.equal(client.resolve('作乱').status,'choose');
assert.equal(client.resolve('作乱').ids[0],'mayhem');
assert.equal(client.resolve('黑产 Ｃ 轮？').ids[0],'racket');
assert.equal(client.resolve('Brysko机体蓝图').ids[0],'brysko');
assert.equal(client.resolve('护送车队 C 轮').ids[0],'convoy');
assert.equal(client.resolve('wiki:Disruption').ids[0],'wiki:1421156');
assert.equal(client.resolve('溺亡帮蛛行使').ids[0],client.resolve('Drowner Raknolyst').ids[0]);
assert.equal(client.get('constructor'),null);
assert.equal(client.resolve('__proto__').status,'missing');
for(const name of ['v4/lookup.json','v3/pages.json']){
 await assert.rejects(()=>createQuery('',async file=>{
   const b=await bytes(file);
   if(file===name)b[200]^=1;
   return b;
 }),/integrity/);
}
console.log('v4 checked',client.manifest.version,client.manifest.entries,'entries, historical IDs, ambiguity, invalid payloads');
const batch=client.lookup(['膛线','Yareli 主蓝图 道场','护送车队 C 轮','wiki:Disruption','膛线']);
assert.equal(batch.version,client.manifest.version);
assert.deepEqual(batch.results[0],batch.results[4]);
assert.deepEqual(batch.results.map(r=>r.status),['choose','conflict','match','match','choose']);
assert.equal(client.lookup(['作乱'],'任务').results[0].status,'match');
for(const bad of [[],['  '],Array(101).fill('a'),'Tau'])assert.throws(()=>client.lookup(bad));

assert.equal(client.skill('loki',1).en,'Decoy');
assert.equal(client.skill('forma',1),null);
assert.throws(()=>client.skill('loki',true));
assert.throws(()=>client.recall('bad','B'));
assert.throws(()=>client.recall('Vanguard','__proto__'));
assert.equal(client.recall('Dactolyst','B').rows[0][0],'人格超核');
for(const x of Object.values(publicData.entries)){
 if(!x.skillSlots)continue;
 for(const slot of [1,2,3,4]){
  const skill=client.skill(x.id,slot);
  assert.ok(skill.skill.owners.includes(x.id));
  assert.equal(skill.game,x.attributes.abilityIds[slot-1]);
  assert.ok(skill.skill.augments.every(id=>client.get(id).links.includes(skill.id)));
 }
}

assert.equal(client.frames().length,67);
assert.deepEqual(client.frames('dojo-parts'),['yareli']);
assert.throws(()=>client.frames('constructor'));
assert.equal(client.blueprints('forma'),null);
assert.equal(client.blueprints('loki').plan.credits,70000);
assert.equal(client.blueprints('loki-system').parts.length,4);
for(const family of client.frames()){
 const {parts,plan}=client.blueprints(family);
 assert.equal(parts[0].entry,family);
 assert.equal(plan.credits,parts.reduce((sum,p)=>sum+p.credits,0));
 for(const p of parts){
  assert.equal(client.blueprints(p.entry).frame,family);
  assert.ok(p.routes.length||p.drops.length);
  assert.equal(p.path,'#entry/'+family+'?piece='+p.entry);
 }
}
for(const frame of client.frames()){
 for(const p of client.blueprints(frame).parts)assert.equal(client.blueprint(p.reward).foundry.path,p.path);
}
assert.equal(client.blueprint('Yareli 主蓝图 道场').foundry,null);
assert.equal(client.blueprint('Loki Prime').foundry,null);
assert.equal(client.blueprint('Brysko 头部蓝图').foundry.selected,client.blueprints('brysko').parts[1].entry);
