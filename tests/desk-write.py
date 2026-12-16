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
 await p.goto(url);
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
 await p.click('#approve');await p.waitForFunction(()=>!busy&&document.querySelector('#message').textContent.includes('未保存'));
 await p.fill('#edit','仅供本地隔离测试 100%');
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
 console.log('Isolated write/read, 24 rows, reopen, numeric guard, stale and origin rejection passed.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
""",str(server.server_port)],check=True)
        finally:
            server.shutdown()
            worker.join()
