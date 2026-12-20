from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread, Lock
from pathlib import Path
from uuid import uuid4
import json, os
from jarvis import Orchestrator, GeminiProvider

JOBS = {}
LOCK = Lock()

def execute(job_id, task, mode, model, max_tokens):
    def publish(event):
        with LOCK:
            JOBS[job_id]['events'].append(event)
    try:
        provider = None
        if mode == 'gemini':
            from google import genai
            provider = GeminiProvider(genai.Client(), model, max_tokens)
        result = Orchestrator(publish, provider=provider).run(task)
        with LOCK:
            JOBS[job_id].update(status='completed', results=result['results'], usage=result['usage'])
    except Exception:
        with LOCK:
            JOBS[job_id].update(status='failed', error='Workflow failed; check GEMINI_API_KEY, model or quota')

class Handler(BaseHTTPRequestHandler):
    def send_json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed_host(self):
        return self.headers.get('Host') in ('127.0.0.1:8765','localhost:8765')

    def do_GET(self):
        if not self.allowed_host(): return self.send_json({'error':'host not allowed'},403)
        if self.path == '/':
            data = Path(__file__).with_name('index.html').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path.startswith('/jobs/'):
            with LOCK:
                job = JOBS.get(self.path[6:])
                self.send_json(job if job is not None else {'error':'not found'}, 200 if job is not None else 404)
        else:
            self.send_json({'error':'not found'},404)

    def do_POST(self):
        if not self.allowed_host(): return self.send_json({'error':'host not allowed'},403)
        if self.path != '/jobs':
            return self.send_json({'error':'not found'},404)
        if self.headers.get('Origin') not in (None,'http://127.0.0.1:8765','http://localhost:8765'):
            return self.send_json({'error':'origin not allowed'},403)
        if self.headers.get_content_type() != 'application/json':
            return self.send_json({'error':'JSON required'},415)
        try:
            n = int(self.headers.get('Content-Length','0'))
            if not 0 < n <= 10000: raise ValueError()
            body = json.loads(self.rfile.read(n))
            task = body['task']
            if not isinstance(task,str) or not task.strip() or len(task)>2000: raise ValueError()
            mode = body.get('mode', 'mock')
            if mode not in ('mock', 'gemini'): raise ValueError()
            model = str(body.get('model') or 'gemini-3.5-flash-lite').strip()
            max_tokens = int(body.get('max_output_tokens', 800))
            if not 16 <= max_tokens <= 2000: raise ValueError()
        except (ValueError, KeyError, TypeError):
            return self.send_json({'error':'invalid task or options'},400)
        if mode == 'gemini' and not os.getenv('GEMINI_API_KEY'):
            return self.send_json({'error':'GEMINI_API_KEY is not set in server environment'},400)
        job_id = uuid4().hex
        with LOCK:
            if len(JOBS)>=100 or any(j['status']=='running' for j in JOBS.values()):
                return self.send_json({'error':'busy or session limit reached; restart to clear completed jobs'},429)
            JOBS[job_id]=dict(mode=mode,status='running',events=[])
        Thread(target=execute,args=(job_id,task.strip(),mode,model,max_tokens),daemon=True).start()
        self.send_json({'id':job_id},202)

if __name__=='__main__':
    print('JARVIS — http://127.0.0.1:8765 (MOCK default; GEMINI ready if GEMINI_API_KEY is set)')
    ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
