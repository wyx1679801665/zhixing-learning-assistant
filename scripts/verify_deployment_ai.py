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
    env.update(ZHIXING_DESKTOP_SETUP_TOKEN=secrets.token_urlsafe(32),ZHIXING_DATA=tmp,
               ZHIXING_MODEL_DIR=str(root/'models'),PYTHONUTF8='1')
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
