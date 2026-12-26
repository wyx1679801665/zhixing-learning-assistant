"""Local administrator setup. No request body or upstream response is logged."""
import os
import time
import json
import threading
import httpx
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from typing import Literal
from app.core.db import transaction, audit, rows
from app.core.security import current_user, role, fail
from app.services import ai_runtime as rt, managed_ollama as managed

router = APIRouter(prefix='/admin/ai')
PROBE = '请回答一道练习题，只输出JSON。题目是1+1等于几？格式为 {"ok":true,"question":"1+1=?","answer":2}。'
pull_state = {'state':'idle'}
lock = threading.Lock()


def admin(request: Request, user=Depends(current_user)):
    role(user,'admin')
    if any(k in request.headers for k in ('forwarded','x-forwarded-for','x-real-ip')) or not request.client or request.client.host not in ('127.0.0.1','::1','testclient'):
        fail(403,'请在服务器本机管理 AI 服务')
    if request.headers.get('origin',str(request.base_url).rstrip('/')) != str(request.base_url).rstrip('/'):
        fail(403,'请从本站打开配置页面')
    return user


def log(user, event, target):
    with transaction() as db:
        audit(db,user['id'],'ai_'+event,target)


def tags():
    try:
        with httpx.Client(timeout=2,trust_env=False) as client:
            res=client.get(rt.LOCAL+'/api/tags')
            res.raise_for_status()
            return [x['name'] for x in res.json()['models'] if not x['name'].endswith(('-cloud',':cloud'))]
    except (httpx.HTTPError,KeyError,ValueError,TypeError):
        return None


@router.get('')
def status(user=Depends(admin)):
    with transaction() as db:
        configs=rows(db,"SELECT id,model,status FROM model_configs WHERE endpoint=:ep AND status IN ('active','approved')",ep=rt.LOCAL)
    keys={p:('本机加密' if rt.get(k) else '环境变量' if os.getenv(k) else '未设置')
          for p,(k,_) in rt.PROVIDERS.items() if p!='ollama'}
    keys['tavily']='本机加密' if rt.get('TAVILY_API_KEY') else '环境变量' if os.getenv('TAVILY_API_KEY') else '未设置'
    return dict(search=rt.get('search',os.getenv('ZHIXING_SEARCH_PROVIDER','tavily')),bundled=managed.EXE.is_file(),running=managed.running(),keys=keys,models=tags(),local=configs,usage=rt.daily(),pull=pull_state.copy(),
                mode=rt.get('mode','active'),tutor=rt.get('tutor',''),
                limits={k:rt.get(k,0) for k in ('global','teacher','student')})


class Probe(BaseModel):
    provider: Literal['dashscope','deepseek','openai','ollama']
    model: str = Field(pattern=r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$')
    save: bool=False
    price: float | None=Field(None,ge=0,le=1000000)


@router.post('/probe')
async def probe(request:Request,user=Depends(admin)):
    # Parse manually so FastAPI validation errors never reflect the secret.
    try:
        raw=await request.json()
        key=raw.pop('key','').strip()
        body=Probe.model_validate(raw)
        if body.model.lower().startswith(('sk-','tvly-')):
            raise ValueError()
        if key and (not key.isascii() or not key.isprintable() or ' ' in key or len(key)>512):
            raise ValueError()
    except (ValueError,TypeError,AttributeError):
        fail(422,'请检查服务商、模型名称、密钥及单价格式')
    from starlette.concurrency import run_in_threadpool
    return await run_in_threadpool(check,body,key,user)


def check(body,key,user):
    from app.api.models import call_model
    name,endpoint=rt.PROVIDERS[body.provider]
    if body.provider=='ollama' and (key or body.save):
        fail(422,'本地模型无需密钥')
    if body.save and not key:
        fail(422,'请输入待保存的密钥')
    start=time.monotonic()
    cfg=dict(model=body.model,endpoint=endpoint,secret_env=name,timeout_seconds=60,max_tokens=512)
    result=call_model(cfg,PROBE,probe=True,override=key)
    passed=result.get('ok') is True
    if not passed:
        fail(422,'模型返回了 JSON，但未通过指令检查，密钥未保存')
    if body.save:
        rt.put(name,rt.protect(key.encode()))
        log(user,'credential_saved',body.provider)
    if body.price is not None:
        rt.put('rate:'+body.provider+':'+body.model,body.price)
    return dict(json_ok=True,exercise_ok=result.get('answer') in (2,'2') and bool(result.get('question')),
                elapsed_ms=round((time.monotonic()-start)*1000),saved=body.save)


@router.delete('/keys/{provider}')
def clear(provider:Literal['dashscope','openai','deepseek','tavily'],user=Depends(admin)):
    rt.put('TAVILY_API_KEY' if provider=='tavily' else rt.PROVIDERS[provider][0],None)
    log(user,'credential_removed',provider)
    return {'removed':True}


class Policy(BaseModel):
    mode:Literal['active','mixed','local']
    tutor:str=Field('',max_length=100)
    limits:dict[Literal['global','teacher','student'],int]


@router.put('/policy')
def policy(body:Policy,user=Depends(admin)):
    if set(body.limits)!={'global','teacher','student'} or any(not 0<=x<=1000000 for x in body.limits.values()):
        fail(422,'请提供三项完整的非负整数限额')
    if body.mode!='active':
        from app.services.quality_policy import activation_state
        from app.core.db import one
        with transaction() as db:
            cfg=one(db,"SELECT * FROM model_configs WHERE status='active'") if body.mode=='local' else one(
                db,"SELECT * FROM model_configs WHERE id=:id AND status IN ('approved','active')",id=body.tutor)
            if not cfg or cfg['endpoint']!=rt.LOCAL or not activation_state(db,cfg)['allowed']:
                fail(409,'请先通过原有质量审核并启用本地模型，再选择运行模式')
    with rt.store() as db:
        db.executemany('INSERT OR REPLACE INTO settings VALUES(?,?)',
                       dict(body.limits,mode=body.mode,tutor=body.tutor).items())
    log(user,'policy',body.mode)
    return {'ok':True}


def download(model):
    try:
        with httpx.Client(timeout=180,trust_env=False) as client:
            with client.stream('POST',rt.LOCAL+'/api/pull',json={'model':model}) as r:
                r.raise_for_status()
                for line in r.iter_lines():
                    item=json.loads(line)
                    if 'error' in item:
                        break
                    if item.get('status')=='success':
                        pull_state.update(state='done',percent=100)
                        return
                    if item.get('total'):
                        pull_state['percent']=int(item.get('completed',0)*100/item['total'])
    except (httpx.HTTPError,ValueError,TypeError):
        pass
    pull_state.update(state='failed')


@router.post('/pull')
def pull(model:Literal['qwen3:0.6b','qwen3:4b','qwen3:8b','qwen2.5:7b'],user=Depends(admin)):
    with lock:
        if pull_state['state']=='running':
            fail(409,'已有下载任务')
        if tags() is None:
            fail(503,'请先启动 Ollama')
        pull_state.update(state='running',model=model,percent=0)
        threading.Thread(target=download,args=(model,),daemon=True).start()
    log(user,'download',model)
    return {'started':True}


@router.post('/local/{operation}')
def local_service(operation:Literal['start','stop'],user=Depends(admin)):
    if operation=='start':
        managed.start()
    else:
        managed.stop()
    log(user,'local_service',operation)
    return {'running':managed.running()}

@router.put('/search/{provider}')
async def configure_search(provider:Literal['dashscope','tavily'], request:Request, user=Depends(admin)):
    from starlette.concurrency import run_in_threadpool
    try:
        body=await request.json()
        key=body.get('key','').strip()
        if key and (provider!='tavily' or len(key)>512 or not key.isprintable() or not key.isascii()):
            raise ValueError()
    except (ValueError,TypeError,AttributeError):
        fail(422,'请检查密钥格式')
    return await run_in_threadpool(set_search,provider,key,user)


def set_search(provider,key,user):
    if key:
        ticket=rt.reserve('tavily','web-search')
        ok=False
        try:
            with httpx.Client(timeout=15,trust_env=False) as client:
                res=client.post('https://api.tavily.com/search',
                                json={'api_key':key,'query':'Python documentation','max_results':1})
                ok=res.status_code==200 and bool(res.json().get('results'))
        except (httpx.HTTPError,ValueError,AttributeError):
            pass
        finally:
            rt.finish(ticket,ok=ok)
        if not ok:
            fail(422,'Tavily 搜索验证未通过，密钥未保存')
        rt.put('TAVILY_API_KEY',rt.protect(key.encode()))
    rt.put('search',provider)
    log(user,'search_setup',provider)
    return {'provider':provider}
