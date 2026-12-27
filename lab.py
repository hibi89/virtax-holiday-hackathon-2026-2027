import os, subprocess as sp, json, secrets, sys, tempfile, time, contextlib
from pathlib import Path

@contextlib.contextmanager
def control():
    # Never operate on an existing cluster. All credentials and data live in this namespace's temporary lab.
    if set(os.listdir('/sys/class/net')) != {'lo'} and any(i['ifname']!='lo' and i.get('addr_info') for i in json.loads(sp.check_output(['ip','-j','addr']))):
        raise RuntimeError("Need isolated namespace")
    sp.run(['ip','link','set','lo','up'],check=True)
    root=Path(os.environ.get('LOWTIDE_BIN',str(Path.home()/'illabs-vx27')))
    ctl=root/'bin/virtax-control'
    with tempfile.TemporaryDirectory(prefix='lowtide-') as folder:
        cfg=Path(folder)/'lab.toml'
        cfg.write_text(f'''[common]
controls = [{{name="lt-0", at="127.0.0.1"}}]
kek = "{secrets.token_hex(16)}"
node_key = "{secrets.token_hex(16)}"
usage_reports = false
[own]
name = "lt-0"
at = "127.0.0.1"
listen = "127.0.0.1"
keep = "{folder}/keep"
''')
        env=dict(PATH=os.environ['PATH'], HOME=folder,VIRTAX_LOG='off')
        p=sp.Popen([ctl,'--config',cfg],env=env,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        try:
            for _ in range(60):
                if p.poll() is not None: raise RuntimeError('control stopped')
                r=sp.run([ctl,'key','--config',cfg],env=env,capture_output=True,text=True,timeout=8)
                if r.returncode==0 and r.stdout.strip():break
                time.sleep(.15)
            else:raise RuntimeError('control not ready')
            env.update(VIRTAX_API='127.0.0.1',VIRTAX_API_KEY=r.stdout.strip())
            def vx(*args):
                r=sp.run([root/'vx','--json',*args],env=env,capture_output=True,text=True,timeout=8)
                if r.returncode:raise RuntimeError('vx rejected '+args[0]+' '+args[1])
                return json.loads(r.stdout) if r.stdout.strip() else None
            for _ in range(40):
                try:
                    vx('network','list')
                    break
                except RuntimeError:time.sleep(.2)
            yield vx
        finally:
            p.terminate()
            try:p.wait(timeout=4)
            except sp.TimeoutExpired:p.kill();p.wait()

if __name__=='__main__':
    with control() as vx:
        x=vx('network','create','--name','preview','--label','owner=lowtide')
        print(x, vx('network','list'),vx('network','get',x['id']))
        print(vx('network','update',x['id'],'--tag','hold'))
        print(vx('network','remove',x['id']),vx('network','list'))
