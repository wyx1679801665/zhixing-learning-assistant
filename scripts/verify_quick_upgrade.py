"""Two installed versions, one empty ephemeral Windows instance. No paid requests."""
from pathlib import Path
import os,sys,secrets,time,subprocess,tempfile,socket
import httpx

old,new=[Path(x).resolve() for x in sys.argv[1:]]
assert old!=new
password='Qa!1'+secrets.token_hex(12)
login=dict(username='upgrade12',password=password)
with tempfile.TemporaryDirectory() as tmp:
    env={k:v for k,v in os.environ.items() if 'KEY' not in k and 'TOKEN' not in k}
    token=secrets.token_urlsafe(32)
    env.update(ZHIXING_DATA=str(Path(tmp)/'data'),ZHIXING_MODEL_DIR=str(Path(tmp)/'models'),
               ZHIXING_DESKTOP_SETUP_TOKEN=token,PYTHONUTF8='1')
    for root in (old,new):
        with socket.socket() as s:
            s.bind(('127.0.0.1',0))
            port=s.getsockname()[1]
        proc=subprocess.Popen([str(root/'runtime/python.exe'),'-I',str(root/'scripts/run.py'),'--port',str(port)],
                              cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            with httpx.Client(base_url=f'http://127.0.0.1:{port}/api/v1/',trust_env=False,timeout=20) as c:
                for _ in range(180):
                    try:
                        if c.get('health').is_success:break
                    except httpx.HTTPError:pass
                    time.sleep(.25)
                else:raise RuntimeError('isolated startup failed')
                if root==old:
                    header={'X-Desktop-Setup':token}
                    c.post('desktop-setup',headers=header,json=dict(**login,name='升级验收',confirm_password=password)).raise_for_status()
                    c.post('desktop-setup/content?samples=true',headers=header).raise_for_status()
                c.post('auth/login',json=login).raise_for_status()
                if root==old:
                    c.put('admin/ai/policy',json={'mode':'active','limits':{'student':7,'teacher':22,'global':105}}).raise_for_status()
                else:
                    assert c.get('admin/ai/quick').json()['limits']['student']==7
                    summary=c.get('admin/deployment').json()
                    assert len(summary['courses'])==2
                    backup=next(x for x in summary['backups'] if x['kind']=='upgrade')
                    c.post('admin/deployment/backups/'+backup['id']+'/verify').raise_for_status()
                    print('PASS old-to-new instance: account, limits, courses and automatic upgrade backup')
        finally:
            proc.terminate()
            proc.wait(timeout=20)
