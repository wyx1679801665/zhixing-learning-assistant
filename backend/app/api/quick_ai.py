"""Local-only setup. Reuse model registration, evaluation and reviewed activation."""
import threading
from fastapi import APIRouter, Depends, Request, BackgroundTasks, HTTPException
from pydantic import BaseModel, StrictBool, Field
from starlette.concurrency import run_in_threadpool
from app.api import ai_setup as setup, models
from app.core.db import transaction, one, rows
from app.core.security import fail
from app.services import ai_runtime as rt
from app.services.quality_policy import activation_state

router=APIRouter(prefix='/admin/ai/quick')
lock=threading.Lock()


@router.get('')
def overview(user=Depends(setup.admin)):
    info=setup.status(user)
    with transaction() as db:
        active=one(db,"SELECT * FROM model_configs WHERE status='active'")
        options=rows(db,"SELECT * FROM model_configs WHERE endpoint=:ep AND status IN ('approved','active')",ep=rt.LOCAL)
        info['backups']=[dict(id=c['id'],model=c['model']) for c in options if activation_state(db,c)['approved']]
        info['active']=None
        if active:
            info['active']=dict(model=active['model'],provider=rt.provider(active),
                standard=rt.PROVIDERS[rt.provider(active)]==(active['secret_env'],active['endpoint']),ready=rt.ready(active['secret_env']),allowed=activation_state(db,active)['allowed'])
    with rt.store() as store:
        info['near']=sorted({r[0] for r in store.execute('''SELECT role FROM calls WHERE day=date('now','localtime')
            AND provider!='ollama' AND role IN ('student','teacher') GROUP BY role,actor
            HAVING count(*)*5>=4*(SELECT v FROM settings WHERE k=role AND v>0)''')})
    info.update(paused=bool(rt.get('paused')),fallback=rt.get('fallback',''),
                resume=bool(rt.get('resume',1)),held=bool(rt.get('held')),incident=rt.get('incident',''))
    return info


class Safety(BaseModel):
    paused:StrictBool
    fallback:str=Field('',max_length=100)
    resume:StrictBool=True


@router.put('/safety')
def safety(body:Safety,user=Depends(setup.admin)):
    if body.fallback:
        with transaction() as db:
            rt.backup_model(db,body.fallback)
    with rt.store() as db:
        db.executemany('INSERT OR REPLACE INTO settings VALUES(?,?)',
                       dict(**body.model_dump(),held=0,incident='').items())
    setup.log(user,'ai_safety','paused' if body.paused else 'updated')
    return {'ok':True}


class Quick(setup.Probe):
    confirmed:StrictBool=False
    full:StrictBool=False
    timeout_seconds:int=Field(60,ge=3,le=60)


@router.post('')
async def configure(request:Request,background:BackgroundTasks,user=Depends(setup.admin)):
    try:
        raw=await request.json()
        key=raw.pop('key','').strip()
        body=Quick.model_validate(raw)
        if body.model.lower().startswith(('sk-','tvly-')) or (key and
            (len(key)>512 or not key.isascii() or not key.isprintable() or ' ' in key)):
            raise ValueError()
    except (TypeError,AttributeError,ValueError):
        fail(422,'请检查模型名称、密钥格式及超时时间')
    if not lock.acquire(False):fail(409,'已有配置正在检测，请稍后重试')
    try:
        return await run_in_threadpool(run_setup,body,key,user,background)
    finally:
        lock.release()


def run_setup(body,key,user,background):
    local=body.provider=='ollama'
    name,endpoint=rt.PROVIDERS[body.provider]
    if local:
        if key:fail(422,'本地服务无需密钥')
        if setup.tags() is None:setup.local_service('start',user)
    else:
        if not body.confirmed:fail(422,'请先确认云端调用费用')
        if rt.get('paused') or rt.get('mode')=='local':fail(409,'请先解除云端暂停或退出仅本地模式')
        if key and rt.ready(name) and key!=rt.secret(name):
            fail(409,'已有此服务商的密钥。请留空复用，或在高级设置中测试并更新密钥。')
    test=setup.check(setup.Probe(provider=body.provider,model=body.model),key,user)
    if not test['exercise_ok']:fail(422,'模型未正确完成练习题，请更换模型重试')
    with transaction() as db:
        current=one(db,"""SELECT * FROM model_configs WHERE model=:m AND endpoint=:ep
            AND secret_env=:k AND timeout_seconds=:t AND status!='deleted'
            ORDER BY (status='active') DESC,created_at DESC LIMIT 1""",
            m=body.model,ep=endpoint,k=name,t=body.timeout_seconds)
    ident=current['id'] if current else models.create(models.ModelInput(model=body.model,
        endpoint=endpoint,secret_env=name,timeout_seconds=body.timeout_seconds),user)['id']
    if not current or current['status']!='active':
        token=rt.trial.set((name,key) if key else None)
        try:
            if not models.evaluate(ident,user)['json_ok']:fail(422,'模型未通过回答格式检查')
        finally:
            rt.trial.reset(token)
    if key:
        rt.put(name,rt.protect(key.encode()))
        setup.log(user,'credential_saved',body.provider)
    if not local:
        with rt.store() as db:
            db.executemany('INSERT OR IGNORE INTO settings VALUES(?,?)',[('global',1000),('student',20),('teacher',50)])
    result=dict(id=ident,elapsed_ms=test['elapsed_ms'])
    with transaction() as db:
        config=one(db,'SELECT * FROM model_configs WHERE id=:i',i=ident)
        approved=activation_state(db,config)['approved']
    if approved:
        models.activate(ident,{},user)
        return dict(**result,state='active')
    if body.full:
        job=models.start_quality_run(ident,{'confirmed':True},background,user)
        return dict(**result,state='evaluating',job=job['id'])
    return dict(**result,state='review')
