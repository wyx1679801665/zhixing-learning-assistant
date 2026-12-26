"""Test Windows user-bound storage across two isolated interpreter processes."""
from pathlib import Path
import os,subprocess,sys,tempfile

root=Path(sys.argv[1]).resolve()
python=root/'runtime/python.exe'
setup="""import sys,secrets,hashlib
sys.path.insert(0,'backend')
from app.services import ai_runtime as rt
name='DEEPSEEK_API_KEY'
"""
with tempfile.TemporaryDirectory() as folder:
    env={k:v for k,v in os.environ.items() if 'KEY' not in k and 'TOKEN' not in k}
    env.update(ZHIXING_DATA=folder,ZHIXING_INSTANCE=folder)
    def run(code):
        return subprocess.check_output([str(python),'-I','-c',setup+code],env=env,cwd=root).strip()
    digest=run("""
value=secrets.token_hex(32).encode()
rt.put(name,rt.protect(value))
assert value not in rt.get(name)
print(hashlib.sha256(value).hexdigest())
""")
    assert len(digest)==64
    assert digest==run("""
print(hashlib.sha256(rt.secret(name).encode()).hexdigest())
rt.put(name,None)
assert not rt.ready(name)
""")
    print('PASS DPAPI synthetic credential saved, reopened and removed across processes')
