"""Operations API intentionally restricted to local signed-in administrators."""
import json, os, shutil, socket, subprocess, sys, tempfile, sqlite3
from contextlib import closing
from ipaddress import ip_address
from importlib.util import find_spec
from pathlib import Path
from typing import Literal
import httpx
from fastapi import APIRouter,Depends,UploadFile,Request
from fastapi.responses import JSONResponse,StreamingResponse
from pydantic import BaseModel,Field,StrictBool
from app.api.ai_setup import admin,log,tags
from app.core.db import DATA,transaction,one
from app.core.security import fail
from app.services import deploy_backup as bk,deploy_models as models,deploy_content as content
from app.services import ai_runtime,managed_ollama

router=APIRouter(prefix='/admin/deployment',dependencies=[Depends(admin)])
Model=Literal['embeddings','whisper-tiny']


def lan_urls(port):
    if os.getenv('ZHIXING_LAN_ACTIVE')!='1':return []
    return [f'http://{host}:{port}/' for host in os.environ.get('ZHIXING_ALLOWED_HOSTS','').split(',')
            if host and ip_address(host).is_private and not ip_address(host).is_loopback]


@router.get('')
def summary(request:Request):
    with transaction() as db:
        version=one(db,'SELECT version_num FROM alembic_version')['version_num']
    return dict(**content.catalog(),data=str(DATA),backups=bk.entries(),folder=str(bk.BACKUPS),
        pending=(bk.ROOT/'next.json').exists(),schedule=bk.policy(),schema=version,
        space=shutil.disk_usage(DATA).free,models=[models.status(k) for k in models.PACKS],
        modelFolder=str(models.MODEL_DIR),job=models.JOB.copy(),urls=lan_urls(request.url.port),
        port=request.url.port,managed=managed_ollama.running(),bundled=managed_ollama.EXE.is_file())


@router.get('/diagnostics')
def diagnostics(online:bool=False):
    checks={}
    with transaction() as db:
        checks['数据库完整性']=db.exec_driver_sql('PRAGMA quick_check').scalar()=='ok'
        checks['外键一致性']=not db.exec_driver_sql('PRAGMA foreign_key_check').first()
        files=db.exec_driver_sql("SELECT DISTINCT storage_key FROM resource_versions WHERE storage_key IS NOT NULL AND storage_key!=''").fetchall()
        checks['附件齐全']=all(Path(k).name==k and (DATA/'files'/k).is_file() for k, in files)
        cfg=one(db,"SELECT * FROM model_configs WHERE status='active'")
    try:
        with tempfile.TemporaryFile(dir=DATA/'files') as f:f.write(b'probe')
        checks['资料目录可写']=True
    except OSError:checks['资料目录可写']=False
    checks['磁盘剩余至少 1 GB']=shutil.disk_usage(DATA).free>=1024**3
    checks['前端资源']=(Path(__file__).resolve().parents[3]/'frontend/dist/index.html').is_file()
    checks['Python 与依赖']=sys.version_info>=(3,11) and all(find_spec(k) for k in ('sqlalchemy','fastapi','alembic','uvicorn'))
    checks['OCR 组件']=find_spec('rapidocr') is not None
    for key,label in models.LABELS.items():checks[label+'文件校验']=models.status(key,True)['ready']
    installed=tags()
    checks['Ollama 可连接']=installed is not None
    checks['已启用模型凭据或本地模型']=bool(cfg and (cfg['model'] in (installed or []) if cfg['endpoint']==ai_runtime.LOCAL else ai_runtime.ready(cfg['secret_env'])))
    if online:
        with httpx.Client(timeout=5,trust_env=False) as client:
            for label,url in [('百炼网络','https://dashscope.aliyuncs.com/'),('公开课网络','https://www.bilibili.com/')]:
                try:checks[label]=client.head(url).status_code<500
                except httpx.HTTPError:checks[label]=False
    gpu='未检测到 NVIDIA 工具，可使用 CPU'
    try:
        exe=shutil.which('nvidia-smi')
        if exe:
            gpu=subprocess.check_output([exe,'--query-gpu=name,memory.total,memory.free','--format=csv,noheader'],
                    timeout=5,encoding='utf8',errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).strip()
    except (OSError,subprocess.SubprocessError):pass
    return dict(checks=checks,gpu=gpu,python=sys.version.split()[0],service=True)


class Samples(BaseModel):
    ids:list[Literal['ds','rag']]=Field(min_length=1,max_length=2)


@router.post('/samples')
def samples(body:Samples,user=Depends(admin)):
    return {'created':content.seed(user,body.ids)}


@router.post('/practice-catalog')
def practice_catalog(confirm:bool=False):
    if not confirm:fail(422,'请确认导入候选目录并发布公开导读')
    from app.services.public_catalog import import_catalog
    return import_catalog()


@router.post('/foundations')
def foundations():
    from app.services.python_foundations import import_pack
    return import_pack()


@router.get('/courses/{oid}')
def export_course(oid:str,user=Depends(admin)):
    return JSONResponse(content.export_outline(user,oid),headers={'Content-Disposition':'attachment; filename="course.json"'})


@router.post('/courses')
def import_course(file:UploadFile,user=Depends(admin)):
    raw=file.file.read(2_000_001)
    if len(raw)>2_000_000:fail(413,'课程文件应小于 2 MB')
    try:return content.import_outline(user,json.loads(raw))
    except (ValueError,RecursionError):fail(422,'无效课程文件')


@router.post('/models/{name}/download')
def download(name:Model,user=Depends(admin)):
    models.download(name)
    log(user,'model_download',name)
    return {'started':True}


@router.post('/models/{name}/import')
def import_model(name:Model,file:UploadFile,user=Depends(admin)):
    if file.size and file.size>150*1024**2:fail(413,'模型压缩包超过 150 MB')
    models.offline(name,file.file)
    log(user,'model_import',name)
    return models.status(name)


@router.get('/models/{name}/export')
def export_model(name:Model):
    temp=tempfile.TemporaryFile()
    try:models.export(name,temp)
    except Exception:
        temp.close()
        raise
    def generate():
        with temp:yield from iter(lambda:temp.read(262144),b'')
    return StreamingResponse(generate(),media_type='application/zip',
        headers={'Content-Disposition':f'attachment; filename="{name}.zip"'})


@router.delete('/models/{name}')
def remove_model(name:Model,user=Depends(admin)):
    models.remove(name)
    log(user,'model_removed',name)
    return {'removed':True}


class Schedule(BaseModel):
    enabled:StrictBool
    keep:int=Field(ge=1,le=90)
    hour:int=Field(ge=0,le=23)


@router.put('/schedule')
def schedule(body:Schedule,user=Depends(admin)):
    bk.write(bk.ROOT/'schedule.json',body.model_dump())
    log(user,'backup_schedule',str(body.enabled))
    return body


@router.post('/backups')
def backup(user=Depends(admin)):
    try:return {'id':bk.create(user=user['id'])}
    except (OSError,ValueError,SystemExit,sqlite3.Error):fail(409,'备份失败，请检查磁盘、文件与目录权限')


@router.post('/backups/{name}/{action}')
def restore(name:str,action:Literal['verify','restore'],user=Depends(admin)):
    return bk.prepare(name,user['id'],action=='restore')


@router.delete('/pending')
def cancel(user=Depends(admin)):
    (bk.ROOT/'next.json').unlink(missing_ok=True)
    log(user,'restore_cancel','pending')
    return {'cancelled':True}
