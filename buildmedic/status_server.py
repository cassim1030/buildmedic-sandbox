from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json

def serve(trace_dir: Path, port=8765):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            rows=[]
            for p in trace_dir.glob('**/*.jsonl'):
                for line in p.read_text(encoding='utf-8').splitlines()[-20:]:
                    try: rows.append(json.loads(line))
                    except Exception: pass
            last=rows[-1] if rows else {'action':'idle'}
            blocked=sum(1 for x in rows if x.get('result')=='blocked')
            spent=last.get('spent',0)
            body=f'<html><body><h1>BuildMedic live status</h1><p>Action: {last.get("action")}</p><p>Blocked: {blocked}</p><p>Spent: ${spent}</p></body></html>'.encode()
            self.send_response(200); self.send_header('Content-Type','text/html'); self.end_headers(); self.wfile.write(body)
        def log_message(self,*a): pass
    HTTPServer(('127.0.0.1',port),H).serve_forever()
