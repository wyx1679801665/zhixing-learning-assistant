"""Build the offline browser edition from an audited, fully provisioned Windows runtime."""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from build_desktop import build, ROOT

parser = argparse.ArgumentParser()
parser.add_argument('--runtime', required=True)
parser.add_argument('--compiler', required=True)
parser.add_argument('--payload', required=True)
parser.add_argument('--ollama', default=str(ROOT/'local-ai'))
parser.add_argument('--models', default=str(ROOT/'backend/data/models'))
a = parser.parse_args()
dest = Path(a.payload).resolve()
models = Path(a.models)
local = Path(a.ollama)
build(dest, a.runtime, browser=True, offline=True)
(dest/'scripts/ZhixingAI.marker').write_text('1')
for name in ['Qwen-LICENSE.txt','Ollama-LICENSE.txt','ollama.exe']:
    (dest/'local-ai').mkdir(exist_ok=True)
    shutil.copy2(local/name,dest/'local-ai'/name)
shutil.copytree(local/'lib',dest/'local-ai/lib')
manifest = Path('models/manifests/registry.ollama.ai/library/qwen3/0.6b')
(dest/'local-ai'/manifest).parent.mkdir(parents=True)
shutil.copyfile(local/manifest,dest/'local-ai'/manifest)
m = json.loads((local/manifest).read_bytes())
import hashlib, re
for part in [*m['layers'],m['config']]:
    digest=part['digest']
    if not re.fullmatch('sha256:[a-f0-9]{64}',digest):
        raise ValueError('Invalid manifest')
    blob=Path('models/blobs')/digest.replace(':','-')
    with (local/blob).open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=digest[7:]:
            raise ValueError('Model digest mismatch')
    (dest/'local-ai'/blob).parent.mkdir(exist_ok=True)
    shutil.copyfile(local/blob,dest/'local-ai'/blob)
for name in ['config.json','model.bin','tokenizer.json','vocabulary.txt']:
    (dest/'models/whisper-tiny').mkdir(exist_ok=True,parents=True)
    shutil.copyfile(models/'whisper-tiny'/name,dest/'models/whisper-tiny'/name)
repo = Path('embeddings/models--Qdrant--bge-small-zh-v1.5')
ref=(models/repo/'refs/main').read_text().strip()
if not re.fullmatch('[a-f0-9]{40}',ref):
    raise ValueError('Invalid embedding revision')
for name in ['config.json','model_optimized.onnx','special_tokens_map.json','tokenizer_config.json','tokenizer.json','main']:
    item=repo/('refs' if name=='main' else 'snapshots/'+ref)/name
    (dest/'models'/item).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(models/item,dest/'models'/item)
csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
subprocess.run([str(csc),'/target:winexe','/codepage:65001','/out:'+str(dest/'知行启动.exe'),str(ROOT/'scripts/ZhixingLauncher.cs')],check=True)
subprocess.run([str(dest/'知行启动.exe'),'--check'],check=True,timeout=120)
subprocess.run([a.compiler,'/Q','/DAIRelease','/DPayloadDir='+str(dest),'/DAppReleaseVersion=1.2.4',
                '/DInstallerName=Zhixing-Complete-Setup-1.2.4',str(ROOT/'scripts/desktop-installer.iss')],check=True)
