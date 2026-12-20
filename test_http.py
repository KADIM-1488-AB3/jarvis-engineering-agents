import unittest, threading, json, time, http.client
from http.server import ThreadingHTTPServer
from app import Handler, JOBS, LOCK
class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler); cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()
    def request(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=3)
        h={'Host':'127.0.0.1:8765','Content-Type':'application/json'}; h.update(headers or {})
        try:
            c.request(method,path,body=body,headers=h); r=c.getresponse(); return r.status,r.read()
        finally: c.close()
    def test_dashboard(self):
        status,body=self.request('GET','/'); self.assertEqual(status,200); self.assertIn(b'MOCK MODE',body)
    def test_job(self):
        status,body=self.request('POST','/jobs',json.dumps({'task':'test'})); self.assertEqual(status,202); job=json.loads(body)['id']
        for _ in range(50):
            status,body=self.request('GET','/jobs/'+job); self.assertEqual(status,200); r=json.loads(body)
            if r['status']!='running':break
            time.sleep(.02)
        self.assertEqual(r['status'],'completed'); self.assertEqual(len(r['events']),16); self.assertEqual(r['usage']['input_tokens'],0)
    def test_invalid(self): self.assertEqual(self.request('POST','/jobs','{}')[0],400)
    def test_origin(self): self.assertEqual(self.request('POST','/jobs','{}',{'Origin':'https://example.org'})[0],403)
    def test_host(self): self.assertEqual(self.request('GET','/',headers={'Host':'example.org'})[0],403)
    def test_content_type(self): self.assertEqual(self.request('POST','/jobs','{}',{'Content-Type':'text/plain'})[0],415)
    def test_missing(self): self.assertEqual(self.request('GET','/jobs/missing')[0],404)
if __name__=='__main__': unittest.main()
