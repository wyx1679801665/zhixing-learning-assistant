"""Runs the installed browser payload with temporary data and a real local model."""
from pathlib import Path
import secrets, time, socket, os, subprocess, tempfile, sys, urllib.request

root=Path(sys.argv[1]).resolve()
project=Path(__file__).resolve().parents[1]
with socket.socket() as s:
    if s.connect_ex(('127.0.0.1',11434))==0:
        raise SystemExit('Port 11434 already in use. Do not interrupt a live service.')
with socket.socket() as s:
    s.bind(('127.0.0.1',0))
    port=s.getsockname()[1]
base='http://127.0.0.1:'+str(port)
with tempfile.TemporaryDirectory() as tmp:
    env={k:v for k,v in os.environ.items() if 'KEY' not in k and 'TOKEN' not in k}
    env.update(ZHIXING_DESKTOP_SETUP_TOKEN=secrets.token_urlsafe(32),ZHIXING_DATA=str(Path(tmp)/'data'),
               ZHIXING_MODEL_DIR=str(Path(tmp)/'models'),PYTHONUTF8='1')
    proc=subprocess.Popen([str(root/'runtime/python.exe'),str(root/'scripts/run.py'),'--port',str(port)],
                          env=env,cwd=root,stdout=subprocess.DEVNULL)
    try:
        for _ in range(150):
            try:
                with urllib.request.urlopen(base+'/api/v1/health',timeout=2) as r:
                    if r.status==200:break
            except OSError:
                time.sleep(.3)
        else:raise RuntimeError('Startup failed')
        subprocess.run(['node','tests/deployment-ai.mjs',base],cwd=project/'frontend',env=env,check=True,timeout=240)
    finally:
        proc.terminate()
        proc.wait(timeout=20)
    import json, sqlite3
    operations=Path(tmp)/'data-operations'
    generation=json.loads((operations/'next.json').read_text())
    proc=subprocess.Popen([str(root/'runtime/python.exe'),str(root/'scripts/run.py'),'--port',str(port)],
                          env=env,cwd=root,stdout=subprocess.DEVNULL)
    try:
        for _ in range(150):
            try:
                with urllib.request.urlopen(base+'/api/v1/health',timeout=2) as r:
                    if r.status==200:break
            except OSError:time.sleep(.3)
        else:raise RuntimeError('Restart failed')
        assert json.loads((operations/'active.json').read_text())==generation
        assert not (operations/'next.json').exists()
        assert (Path(tmp)/'data/zhixing.db').is_file()
        from contextlib import closing
        with closing(sqlite3.connect(operations/'restored'/generation/'zhixing.db')) as db:
            assert not db.execute('SELECT 1 FROM sessions').fetchone()
        import httpx
        with httpx.Client(base_url=base,trust_env=False) as client:
            client.post('/api/v1/auth/login',json=dict(username='admin63',password='TestDeploy63!Pass')).raise_for_status()
            result=client.get('/api/v1/admin/deployment').json()
            assert len(result['courses'])==2 and generation in result['data']
            assert client.get('/api/v1/admin/deployment',headers={'X-Real-IP':'192.168.0.10'}).status_code==403
        print('PASS restart to new generation, original preserved, sessions cleared, login and proxy guard')
    finally:
        proc.terminate()
        proc.wait(timeout=20)
