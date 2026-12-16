"""Loopback review of the preview and the three public consumer sample assets only."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import sys

ROOT=Path(__file__).resolve().parents[1]
files={'/':'.local/index.html','/index.html':'.local/index.html',
       '/examples/reader.mjs':'examples/reader.mjs','/v1/catalog.json':'v1/catalog.json',
       '/v1/manifest.json':'v1/manifest.json'}


files['/examples/atlas_reader.mjs']='examples/atlas_reader.mjs'
for name in ['manifest','names',*('part-'+p for p in '0123456789abcdef')]:
    files['/v2/'+name+'.json']='v2/'+name+'.json'


class Review(BaseHTTPRequestHandler):
    def do_GET(self):
        key=urlsplit(self.path).path
        if key not in files:
            self.send_error(404)
            return
        path=ROOT/files[key]
        payload=path.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type',{'.mjs':'text/javascript','.json':'application/json',
                                         '.html':'text/html'}[path.suffix]+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__=='__main__':
    ThreadingHTTPServer(('127.0.0.1',int(sys.argv[1]) if len(sys.argv)>1 else 18569), Review).serve_forever()
