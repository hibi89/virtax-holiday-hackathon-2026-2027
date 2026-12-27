from http.server import BaseHTTPRequestHandler,HTTPServer
import subprocess,sys,os,json,pathlib
os.chdir(pathlib.Path(__file__).resolve().parent)
run=(['wsl','-d','Ubuntu','--'] if sys.platform=='win32' else [])+['unshare','-rn','python3','-u','engine.py']
def start():
    return subprocess.Popen(run,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8')
class Web(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,typ='application/json',code=200):
        self.send_response(code)
        self.send_header('Content-Type',typ)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path!='/':return self.send(b'',code=404)
        self.send(pathlib.Path('index.html').read_bytes(),'text/html; charset=utf-8')
    def do_POST(self):
        global proc
        host='127.0.0.1:8712'
        if self.path!='/control' or self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('Content-Type')!='application/json':
            return self.send(b'',code=403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 1<=n<=300:raise ValueError
            args=json.loads(self.rfile.read(n))
            if args.get('action')=='reset':
                proc.stdin.close()
                proc.wait(12)
                proc=start()
                args={'action':'state'}
            proc.stdin.write(json.dumps(args)+'\n')
            proc.stdin.flush()
            res=proc.stdout.readline()
            if not res: raise ValueError
            self.send(res.encode())
        except Exception:self.send(b'{"error":"Controller unavailable. Restart the lab."}',code=503)
if __name__=='__main__':
    with HTTPServer(('127.0.0.1',8712),Web) as server:
        proc=start()
        print('LOWTIDE http://127.0.0.1:8712',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
        finally:proc.stdin.close();proc.wait(12)
