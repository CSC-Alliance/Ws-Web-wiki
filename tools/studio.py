"""Separate loopback-only translator desk. No content publishing route."""
import sys
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qsl
from concordance import suggest, risk
from desk import connect,listing,change,ModifierError,INBOX,LOG

class Editor(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def respond(self,code,payload,mime='application/json'):
        content=payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Desk-Validation','conditions-v5')
        self.send_header('Content-Security-Policy',"default-src 'none'; connect-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Length',str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def process(self,write):
        host='127.0.0.1:'+str(self.server.server_port)
        if (self.headers.get('Host')!=host or self.headers.get('Sec-Fetch-Site','none') not in ('none','same-origin')
            or write and (self.headers.get('Origin')!='http://'+host or self.headers.get('Content-Type')!='application/json')):
            return self.respond(403,{})
        try:
            u=urlsplit(self.path)
            files={'/':('studio.html','text/html'),'/studio.js':('studio.js','text/javascript'),'/studio.css':('studio.css','text/css')}
            if not write and u.path in files:
                name,mime=files[u.path]
                return self.respond(200,Path(__file__).with_name(name).read_bytes(),mime)
            if u.path!='/queue':
                return self.respond(404,{})
            with closing(connect(self.server.logfile)) as db:
                if write:
                    size=int(self.headers['Content-Length'])
                    if not 0<size<24000:
                        raise ValueError('size')
                    result=change(db,json.loads(self.rfile.read(size)))
                else:
                    result=listing(db,dict(parse_qsl(u.query,max_num_fields=9)))
                    if 'stamp' in result:
                        result['memory']=suggest(db,result)
                        if result['status'] == 'approved':
                            result['memory']['checks'] = risk(result['en'], result['edit'], json.loads(result['terms']))
        except ModifierError as e:
            return self.respond(422, dict(error='modifier', code=e.issue.code, details=e.issue.details))
        except (sqlite3.Error,ValueError,KeyError,TypeError,AttributeError) as e:
            return self.respond(409,{'error':str(e) if str(e) in ('stale','audit') else 'invalid'})
        self.respond(200,result)

    def do_GET(self):
        self.process(False)

    def do_POST(self):
        self.process(True)


if __name__=='__main__':
    if not LOG.is_file() or not INBOX.is_file():
        sys.exit('Run tools/desk.py first')
    server=ThreadingHTTPServer(('127.0.0.1',18570),Editor)
    server.logfile=LOG
    server.serve_forever()
