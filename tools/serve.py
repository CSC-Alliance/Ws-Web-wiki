"""Loopback review. The optional local library never exposes the SQLite file itself."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit,parse_qsl
import json
import sqlite3
from library import read
import sys

ROOT=Path(__file__).resolve().parents[1]
files={'/':'.local/index.html','/index.html':'.local/index.html',
       '/examples/reader.mjs':'examples/reader.mjs','/v1/catalog.json':'v1/catalog.json',
       '/v1/manifest.json':'v1/manifest.json'}


files['/examples/atlas_reader.mjs']='examples/atlas_reader.mjs'
for name in ['manifest','names',*('part-'+p for p in '0123456789abcdef')]:
    files['/v2/'+name+'.json']='v2/'+name+'.json'


for name in ('manifest','pages','guides','uses','skills','headings','metrics'):
    files['/v3/'+name+'.json']='v3/'+name+'.json'
files['/examples/reference.mjs']='examples/reference.mjs'
files['/examples/unified.mjs']='examples/unified.mjs'
for name in ('manifest','lookup'):
    files['/v4/'+name+'.json']='v4/'+name+'.json'


class Review(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass  # Keep local search queries out of terminal logs.

    def do_GET(self):
        key=urlsplit(self.path).path
        if key=='/library':
            if (self.headers.get('Host') not in ('127.0.0.1:'+str(self.server.server_port),'localhost:'+str(self.server.server_port))
                or self.headers.get('Sec-Fetch-Site','same-origin') not in ('none','same-origin')):
                self.send_error(403)
                return
            try:
                result=read(dict(parse_qsl(urlsplit(self.path).query,max_num_fields=3)))
            except (KeyError,ValueError,OverflowError,sqlite3.Error):
                result={'error':'invalid request'}
            self.send_payload(json.dumps(result,ensure_ascii=False).encode(),'application/json')
            return
        if key not in files:
            self.send_error(404)
            return
        path=ROOT/files[key]
        payload=path.read_bytes()
        self.send_payload(payload,{'.mjs':'text/javascript','.json':'application/json','.html':'text/html'}[path.suffix])

    def send_payload(self,payload,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__=='__main__':
    ThreadingHTTPServer(('127.0.0.1',int(sys.argv[1]) if len(sys.argv)>1 else 18569), Review).serve_forever()
