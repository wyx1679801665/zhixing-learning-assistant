"""Opt-in test on a trusted private network, with an empty temporary instance."""
import os, socket, subprocess, sys, tempfile, secrets, time
from pathlib import Path
import httpx
from ipaddress import ip_address

root=Path(sys.argv[1]).resolve()
simulate=sys.argv[2:]==['--loopback']
assert simulate or sys.argv[2:]==['--trusted-lan']
addresses=[x for x in socket.gethostbyname_ex(socket.gethostname())[2]
           if ip_address(x).is_private and not ip_address(x).is_loopback]
if simulate:addresses=['127.0.0.2']
assert addresses
with socket.socket() as s:
    s.bind(('127.0.0.1',0))
    port=s.getsockname()[1]
with tempfile.TemporaryDirectory() as tmp:
    env={k:v for k,v in os.environ.items() if 'KEY' not in k and 'TOKEN' not in k}
    token=secrets.token_urlsafe(32)
    env.update(ZHIXING_DATA=str(Path(tmp)/'data'),ZHIXING_MODEL_DIR=str(Path(tmp)/'models'),
               ZHIXING_DESKTOP_SETUP_TOKEN=token,PYTHONUTF8='1')
    cmd=[str(root/'runtime/python.exe'),'-I',str(root/'scripts/run.py'),'--lan','--port',str(port)]
    if simulate:
        # Keep all listening sockets inside the test PC. Use a second loopback address as client.
        code="""import sys,uvicorn,runpy
from uvicorn import Config
def local(*args,**kw):
    assert kw['host']=='0.0.0.0'
    kw['host']='127.0.0.1'
    return Config(*args,**kw)
uvicorn.Config=local
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name='__main__')
"""
        cmd[2:2]=['-c',code]
    proc=subprocess.Popen(cmd,env=env,cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        local=f'http://127.0.0.1:{port}/api/v1'
        with httpx.Client(trust_env=False) as c:
            for _ in range(120):
                try:
                    if c.get(local+'/health').is_success:break
                except httpx.HTTPError:pass
                time.sleep(.25)
            else:raise RuntimeError('startup')
            pw='Aa!1'+secrets.token_hex(12)
            login=dict(username='admin64',password=pw)
            c.post(local+'/desktop-setup',headers={'X-Desktop-Setup':token},
                   json=dict(**login,name='验收',confirm_password=pw)).raise_for_status()
            c.post(local+'/auth/login',json=login).raise_for_status()
            assert c.get(local+'/admin/deployment').json()['urls']
            assert c.get(local+'/health',headers={'Host':'invalid.example'}).status_code==400
        with httpx.Client(transport=httpx.HTTPTransport(local_address='127.0.0.2') if simulate else None,trust_env=False) as other:
            origin=f'http://127.0.0.1:{port}' if simulate else f'http://{addresses[0]}:{port}'
            other.get(origin+'/').raise_for_status()
            other.post(origin+'/api/v1/auth/login',headers={'Origin':origin},json=login).raise_for_status()
            assert other.get(origin+'/api/v1/admin/deployment').status_code==403
            print('PASS',sys.argv[2],'LAN same-machine, separate clients, login, remote deny, host filtering')
    finally:
        proc.terminate()
        proc.wait(timeout=20)
