"""Optional end-to-end write and race checks. Only a temporary ledger is writable."""
from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from studio import Editor,ThreadingHTTPServer
from desk import SCHEMA,LOCAL

with tempfile.TemporaryDirectory(dir=LOCAL) as folder:
    log=Path(folder)/'history.sqlite'
    with closing(sqlite3.connect(log)) as db:
        db.executescript(SCHEMA)
    with ThreadingHTTPServer(('127.0.0.1',0),Editor) as server:
        server.logfile=log
        worker=threading.Thread(target=server.serve_forever)
        worker.start()
        try:
            subprocess.run(['node','-e',r"""
const {chromium}=require('playwright'), assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.WIKI_CHROMIUM||undefined});
 try{
 const p=await browser.newPage(),url='http://127.0.0.1:'+process.argv[1]+'/';
 await p.route('**/queue?*',async route=>route.fulfill({status:200,json:{}}));
 await p.goto(url);
 await p.waitForFunction(()=>document.querySelector('#detail').textContent.includes('旧版校验规则'));
 assert.equal(await p.locator('#approve').count(),0);
 await p.unroute('**/queue?*');
 await p.reload();
 await p.waitForSelector('#edit');
 const old=await p.evaluate(()=>current);
 assert.equal((await p.request.post(url+'queue',{data:{}})).status(),403);
 p.on('dialog',d=>d.accept('沙盒批量测试'));
 await p.click('#all');await p.click('#hold');
 await p.waitForFunction(()=>!busy&&current.status==='hold');
 assert.equal(await p.evaluate(()=>page.stats.hold),24);
 const stale=await p.evaluate(async row=>(await fetch('/queue',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({status:'open',rows:[row]})})).status,old);
 assert.equal(stale,409);
 await p.click('#reopen');
 await p.waitForFunction(()=>!busy&&current.status==='open'&&current.seq>0);
 await p.fill('#edit','仅供本地隔离测试 999%');await p.fill('#reason','隔离测试');await p.check('#confirm');
 await p.click('#approve');await p.waitForFunction(()=>!busy&&document.querySelector('#correction').textContent.includes('未保存'));
 await p.fill('#edit','多层 Tau 异常状态可使后续攻击的触发几率最高提高 100%。');
 assert.equal(await p.isChecked('#confirm'),false);
 await p.check('#confirm');await p.click('#approve');
 await p.waitForFunction(()=>!busy&&current.status==='approved');
 await p.reload();await p.waitForFunction(()=>current?.status==='approved');
 await p.click('[data-t=guide]');
 await p.selectOption('#flag','patterns');
 await p.waitForSelector('#usePattern');
 await p.check('#confirm');
 await p.click('#usePattern');
 assert.equal(await p.isChecked('#confirm'),false);
 assert.equal(await p.locator('#edit').inputValue(),await p.evaluate(()=>current.memory.candidate[1]));
 await p.close({runBeforeUnload:false});
 const cp=await browser.newPage();
 await cp.goto(url);
 await cp.waitForSelector('#edit');
 await cp.click('[data-t=""]');
 await cp.fill('#q','330% at rank 10');
 await cp.press('#q','Enter');
 await cp.waitForFunction(()=>page?.total===1&&page.rows[0].title==='Spectral Serration',{timeout:7000});
 await cp.waitForFunction(()=>current?.title==='Spectral Serration'&&current.contexts?.[0].rev===2655359);
 const oldCondition=await cp.evaluate(()=>current);
 assert.equal(oldCondition.contexts[0].rev,2655359);
 const submitCondition=async edit=>{
  await cp.fill('#edit',edit);
  await cp.fill('#reason','隔离回归：核对历史原句及条件。');
  await cp.check('#confirm');
  const reply=cp.waitForResponse(r=>r.url()===url+'queue'&&r.request().method()==='POST');
  await cp.click('#approve');
  return await reply;
 };
 const omitted=await submitCondition('幽灵 膛线每级使隐身时主要武器的基础伤害提高 30%，10 级时最高提高 330%。');
 assert.equal(omitted.status(),422);
 assert.deepEqual((await omitted.json()).details,['霰弹枪除外']);
 assert.equal(await cp.isChecked('#confirm'),false);
 await cp.locator('#correction').waitFor();
 const included=await submitCondition('幽灵 膛线每级使隐身时主要武器的基础伤害提高 30%，10 级时最高提高 330%（霰弹枪除外）。');
 assert.equal(included.status(),200);
 await cp.waitForFunction(()=>current?.status==='approved'&&!busy&&current.edit.includes('霰弹枪除外'));
 await cp.reload();
 await cp.waitForSelector('#edit');
 await cp.click('[data-t=""]');
 await cp.fill('#q','330% at rank 10');
 await cp.press('#q','Enter');
 await cp.waitForFunction(()=>page?.total===1&&page.rows[0].title==='Spectral Serration');
 await cp.waitForFunction(()=>current?.status==='approved'&&current.edit.includes('霰弹枪除外'));
 assert.equal(await cp.evaluate(()=>current.contexts[0].rev),2655359);
 assert.ok((await cp.evaluate(()=>current.memory.checks)).every(x=>!x.includes('条件缺失')));
 await cp.locator('#detail').screenshot({path:'.local/desk-review/goal-111-browser-spectral-1440.png',animations:'disabled'});
 console.log('Restricted historical sentence: omission rejected, corrected translation saved and read back.');
 for(const [query,bad,good] of [
  ['It is not a vote and extraction occurs for individual players',
   '每位玩家独立选择撤离或继续战斗。撤离的队员看起来会像断开了连接。',
   '这不是投票：撤离以玩家个人为单位，而不是让整个小队强制撤离；已撤离的队员看起来会像断开了连接。'],
  ['will not move or have any reaction to being attacked by the Scaldra',
   '防御目标弗莱尔在舞台中央演奏，受到炽蛇军攻击时仍会留在那里继续演出。',
   '防御目标弗莱尔在舞台中央演奏，受到炽蛇军攻击时既不会移动，也不会作出反应。'],
  ['Enemy shields take a maximum of 3 seconds to begin regenerating',
   '敌人护盾最多需要 3 秒开始恢复。',
   '敌人护盾最多需要 3 秒开始恢复，具体取决于护盾的损失量。']
 ]){
  await cp.fill('#q',query);await cp.press('#q','Enter');
  await cp.waitForFunction(q=>page?.total===1&&current?.en.includes(q),query);
  const reject=await submitCondition(bad);
  assert.equal(reject.status(),422);
  const rejection=await reject.json();
  assert.ok(rejection.error==='modifier');
  const accept=await submitCondition(good);
  assert.equal(accept.status(),200);
  await cp.waitForFunction(expected=>current?.status==='approved'&&!busy&&current.edit===expected,good);
 }
 console.log('Defense and enemy shield omissions rejected and complete sentences saved in isolated ledger.');
 await cp.close({runBeforeUnload:false});
 const fs=require('node:fs/promises');
 const folder='.local/desk-review';
 await fs.mkdir(folder,{recursive:true});
 const checks=[],units=[];
 for(const width of [1440,390,320,844]){
  const view=await browser.newPage({viewport:{width,height:width===1440?1000:width===844?390:844},
    isMobile:width<900,hasTouch:width<900,reducedMotion:width===320?'reduce':'no-preference'});
  view.setDefaultTimeout(12000);
  await view.goto(url);
  await view.click('[data-t=core]');
  const findSource=async()=>{
   await view.fill('#q','100% Ammo Efficiency and have their damage');
   await view.press('#q','Enter');
   await view.waitForFunction(()=>current?.title==='Void Fissure'&&current.en.includes('100% Ammo Efficiency'));
   assert.equal(await view.evaluate(()=>current.contexts[0].rev),2759896);
  };
  await findSource();
  if(width===320||width===844)await view.click('#theme');
  const stamp=await view.evaluate(()=>current.stamp);
  const read=async()=>await (await view.request.get(url+'queue?stamp='+stamp)).json();
  const before=await read();
  const submit=async edit=>{
   await view.fill('#edit',edit);
   await view.fill('#reason','固定历史修订核对，隔离验收');
   await view.check('#confirm');
   const reply=view.waitForResponse(r=>r.url()===url+'queue'&&r.request().method()==='POST');
   await view.click('#approve');
   const response=await reply;
   await view.waitForFunction(()=>!busy);
   return response;
  };
  const shot=async state=>{
   await view.evaluate(()=>document.fonts.ready);
   assert.ok(await view.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await view.locator('#detail').screenshot({path:folder+'/binding-'+state+'-'+width+'.png',animations:'disabled'});
  };
  const wrong='主要和次要武器获得 25% 弹药效率，伤害提高 100%。';
  const correct='主要和次要武器获得 100% 弹药效率，伤害提高 25%。';
  const rejected=await submit(wrong);
  assert.equal(rejected.status(),422);
  assert.deepEqual((await rejected.json()).details,[['弹药效率','100%','25%'],['伤害','25%','100%']]);
  const after=await read();
  assert.deepEqual(after.history,before.history);
  assert.equal(after.seq,before.seq);
  assert.equal(await view.inputValue('#edit'),wrong);
  assert.equal(await view.isChecked('#confirm'),false);
  await view.locator('#correction').waitFor();
  assert.equal(await view.textContent('#editState'),'未保存');
  await shot('rejected');
  const good=await submit(correct);
  assert.equal(good.status(),200);
  await view.reload();
  await view.click('[data-t=core]');
  await findSource();
  assert.equal(await view.inputValue('#edit'),correct);
  const saved=await read();
  assert.equal(saved.status,'approved');
  assert.equal(await view.textContent('#editState'),'已校订');
  assert.equal(await view.locator('.review-risk').count(),0);
  assert.equal(saved.history.length,before.history.length+1);
  assert.equal(saved.edit,correct);
  await shot('saved');
  checks.push({width,stamp,rev:2759896,rejected:rejected.status(),saved:good.status(),
    before:before.seq,afterRejection:after.seq,afterReload:saved.seq});
  if(width===1440||width===390){
   await view.click('[data-t=""]');
   for(const [title,rev,query,valid,invalid] of [
    ['Interception',2654932,'let enemies take one or two towers',
     '虚空裂缝任务中，可让敌人占领一两座塔以放慢进度，为收集 10 个反应物争取时间，尤其是敌人较少的单人模式。',
     '虚空裂缝任务中，可让敌人占领十座塔以放慢进度，为收集一两个反应物争取时间，尤其是敌人较少的单人模式。'],
    ['Void Fissure',2759896,'nineteenth interval',
     '加成每经过一个间隔会提高 0.25 倍，至第十九次间隔达到 2 倍上限。',
     '加成每经过一个间隔会提高 0.25 倍，至第十八次间隔达到 2 倍上限。'],
    ['Enkaus',2759059,'leave a puddle with a 8-meter radius',
     '弹丸还会留下一滩半径为 8 米的墨水，持续 10 秒，接触到墨水的敌人会被染上墨迹。',
     '弹丸还会留下一滩半径为 10 米的墨水，持续 8 秒，接触到墨水的敌人会被染上墨迹。'],
    ['Bubonico',2758458,'innate +9s status duration bonus',
     '爆炸自带 +9 秒触发时间加成。','爆炸自带 +9 秒触发几率加成。'],
    ['Photor',2662039,'Zetki Photor Mk III is dropped as wreckage',
     'Zetki 光子聚熔炮 MK III 的残骸掉落来源为 Elite Exo Outrider（11.11%）和 Elite Exo Gokstad Crewship（2%）。',
     'Zetki 光子聚熔炮 MK III 的残骸掉落来源为 Elite Exo Outrider（2%）和 Elite Exo Gokstad Crewship（11.11%）。'],
    ['Survival Weekend Event',1940073,'until below 20% oxygen',
     '活动攻略建议等氧气低于 20% 再用维生补给，因为 Corpus 护甲较少，开局时补给掉得多。',
     '活动攻略建议等护甲低于 20% 再用维生补给，因为 Corpus 氧气较少，开局时补给掉得多。']
   ]){
    await view.fill('#q',query);
    await view.press('#q','Enter');
    await view.waitForFunction(([t,q])=>current?.title===t&&current.en.includes(q),[title,query]);
    const source=await view.evaluate(()=>[current.stamp,current.contexts[0].rev,current.seq]);
    assert.equal(source[1],rev);
    const state=async()=>await (await view.request.get(url+'queue?stamp='+source[0])).json();
    if(title==='Photor')assert.match(await view.textContent('#message'),/本机已保存/);
    const bad=await submit(invalid);
    assert.equal(bad.status(),422);
    assert.equal((await state()).seq,source[2]);
    assert.equal(await view.textContent('#message'),'');
    if(title==='Enkaus')await shot('radius-rejected');
    if(title==='Interception'){
     await shot('counts-rejected');
     const fewer=await submit(valid.replace('10 个','九个'));
     assert.equal(fewer.status(),422);
     assert.deepEqual((await fewer.json()).details,[['反应物','10','9']]);
     assert.equal((await state()).seq,source[2]);
    }
    if(title==='Void Fissure')await shot('ordinal-rejected');
    if(title==='Photor')await shot('wreckage-rejected');
    const ok=await submit(valid);
    assert.equal(ok.status(),200);
    if(title==='Bubonico'){
     assert.match(await view.textContent('#message'),/本机已保存/);
     await view.evaluate(()=>clearTimeout(timer));
    }
    const result=await state();
    assert.equal(result.edit,valid);
    if(title==='Interception'){
     await view.waitForFunction(()=>current.status==='approved'&&!busy);
     await shot('counts-saved');
    }
    assert.ok(result.seq>source[2]);
    units.push({width,title,rev,before:source[2],after:result.seq,rejected:bad.status(),saved:ok.status()});
   }
  }
  await view.close();
 }
 await fs.writeFile(folder+'/binding-browser.json',JSON.stringify(checks,null,2));
 await fs.writeFile(folder+'/binding-units.json',JSON.stringify(units,null,2));
 console.log(checks);
 console.log('Isolated write/read, 24 rows, reopen, numeric guard, stale and origin rejection passed.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
""",str(server.server_port)],check=True)
        finally:
            server.shutdown()
            worker.join()
