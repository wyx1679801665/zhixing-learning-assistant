"""Synthetic provider tests. No external requests or real keys."""
import pytest
from fastapi import HTTPException
from app.api import models,ai_setup
from app.services import ai_runtime as rt
from app.core.security import fail
from test_platform import P

A=P+'/admin/ai/quick'
cloud=dict(provider='deepseek',model='deepseek-flash',key='synthetic-trial',confirmed=True)


@pytest.fixture(autouse=True)
def sandbox(monkeypatch,tmp_path):
    monkeypatch.setattr(rt,'DATA',tmp_path)
    monkeypatch.delenv('ZHIXING_INSTANCE',raising=False)
    monkeypatch.delenv('DEEPSEEK_API_KEY',raising=False)
    monkeypatch.setattr(ai_setup,'tags',lambda:['qwen3:0.6b'])
    def fake(cfg,*args,**kw):
        if cfg['endpoint']!=rt.LOCAL:
            assert (kw.get('override') or rt.credential(cfg))==cloud['key']
        return {'ok':True,'question':'1+1','answer':2}
    monkeypatch.setattr(models,'call_model',fake)


def test_quick(clients):
    client=clients['admin']
    assert clients['teacher'].get(A).status_code==403
    assert clients['student'].post(A,json=cloud).status_code==403
    assert client.get(A,headers={'X-Real-IP':'127.0.0.1'}).status_code==403
    for bad in [dict(cloud,confirmed=False),dict(cloud,key='bad key'),dict(cloud,model='sk-not-a-model')]:
        r=client.post(A,json=bad)
        assert r.status_code==422 and bad['key'] not in r.text
    r=client.post(A,json=cloud)
    assert r.status_code==200,r.text
    assert r.json()['state']=='review'
    assert rt.secret('DEEPSEEK_API_KEY')==cloud['key']
    assert cloud['key'].encode() not in rt.get('DEEPSEEK_API_KEY')
    assert client.post(A,json=dict(cloud,key='')).json()['id']==r.json()['id']
    assert client.post(A,json=dict(cloud,key='changed')).status_code==409
    info=client.get(A)
    assert cloud['key'] not in info.text and info.json()['active'] is None
    assert info.json()['limits']=={'student':20,'teacher':50,'global':1000}


def test_failed_trial(clients,monkeypatch):
    monkeypatch.setattr(models,'call_model',lambda *a,**k:{'ok':True,'answer':0})
    assert clients['admin'].post(A,json=cloud).status_code==422
    assert not rt.get('DEEPSEEK_API_KEY')


def test_pause_and_local(clients):
    c=clients['admin']
    assert c.put(A+'/safety',json=dict(paused=True,fallback='unknown')).status_code==409
    assert c.put(A+'/safety',json=dict(paused=True)).is_success
    assert c.post(A,json=cloud).status_code==409
    with pytest.raises(HTTPException):rt.reserve('openai','example',True)
    assert c.post(A,json=dict(provider='ollama',model='qwen3:0.6b')).json()['state']=='review'
    assert c.put(A+'/safety',json=dict(paused=False)).is_success
    rt.put('global',1)
    rt.finish(rt.reserve('deepseek','test'),ok=True)
    with pytest.raises(HTTPException):rt.reserve('deepseek','test',True)


def test_backup_route(clients,monkeypatch):
    rt.put('fallback','approved-local')
    rt.put('resume',0)
    orig=dict(endpoint='https://api.deepseek.com')
    backup=dict(endpoint=rt.LOCAL)
    monkeypatch.setattr(rt,'backup_model',lambda db,ident:backup)
    calls=[]
    def request(config,prompt):
        calls.append(config)
        if config==orig:fail(503,'模拟断网','MODEL_NETWORK_ERROR')
        return {'ok':True}
    for _ in range(2):
        assert rt.tutor_request(orig,'demo',request)==({'ok':True},backup)
    assert calls==[orig,backup,backup]
    assert rt.get('incident')=='MODEL_NETWORK_ERROR'


def test_evaluation_job(clients,monkeypatch,tmp_path):
    from app.services import quality_jobs
    monkeypatch.setattr(quality_jobs,'DATA',tmp_path)
    client=clients['admin']
    result=client.post(A,json=dict(cloud,full=True)).json()
    assert result['state']=='evaluating'
    path=P+'/admin/model-configs/'+result['id']
    job=client.get(path+'/quality-runs/'+result['job']).json()
    assert job['status']=='completed' and job['completed_cases']==60
    assert client.post(path+'/activate',json={}).status_code==409
    assert client.get(A).json()['active'] is None


def test_alert(clients):
    rt.put('student',5)
    token=rt.actor.set({'identity':('sample','student')})
    try:
        for _ in range(4):rt.finish(rt.reserve('deepseek','test'),ok=True)
    finally:
        rt.actor.reset(token)
    assert clients['admin'].get(A).json()['near']==['student']


def test_admin_trial_and_preconditions(clients,monkeypatch):
    c=clients['admin']
    key=c.post(A,json=cloud).json()['id']
    trial=dict(id=key,scene='answer',confirmed=True)
    assert c.post(A+'/preview',json=dict(trial,confirmed=False)).status_code==409
    for role in ('student','teacher'):
        assert clients[role].post(A+'/preview',json=trial).status_code==403
    assert c.post(A+'/preview',json=dict(trial,scene='unknown')).status_code==422
    assert c.post(A+'/preview',json=dict(trial,id='missing')).status_code==409
    def sample(cfg,prompt,**kw):
        assert kw['probe']
        rt.finish(rt.reserve('deepseek','deepseek-flash',True),{'total_tokens':42},True)
        return dict(text='先进先出',answer='A,BCD' if '队列' in prompt else 12)
    monkeypatch.setattr(models,'call_model',sample)
    for scene in ('answer','quiz','plan'):
        r=c.post(A+'/preview',json=dict(trial,scene=scene)).json()
        assert r['matched'] and r['usage']==dict(tokens=42,requests=1,complete=True)
    assert rt.meter.get() is None
    state=c.get(A).json()
    assert state['active'] is None and any(x['id']==key for x in state['candidates'])
    path=P+'/admin/model-configs/'+key
    r=c.post(path+'/quality-v5-pilot',json={'topic':'functions','scenario':'low_budget'})
    assert r.status_code==200 and not r.json()['report']['model_called']
    assert c.post(path+'/activate',json={}).status_code==409
    c.put(A+'/safety',json={'paused':True})
    assert c.post(A+'/preview',json=trial).status_code==409


def test_start_wait_and_errors(monkeypatch):
    from app.api import quick_ai
    checks=iter([None,None,['qwen3:0.6b']])
    starts=[]
    monkeypatch.setattr(ai_setup,'tags',lambda:next(checks))
    monkeypatch.setattr(ai_setup,'local_service',lambda op,user:starts.append(op))
    quick_ai.ensure_local('qwen3:0.6b',{})
    assert starts==['start']
    monkeypatch.setattr(ai_setup,'tags',lambda:[])
    with pytest.raises(HTTPException) as err:
        quick_ai.ensure_local('missing',{})
    assert err.value.status_code==409


def test_key_change_and_mismatch(clients,monkeypatch):
    c=clients['admin']
    assert c.post(A,json=cloud).is_success
    monkeypatch.setattr(models,'call_model',lambda *a,**kw:dict(ok=True,question='1+1',answer=2))
    assert c.post(A,json=dict(cloud,key='changed',replace_key=True)).is_success
    assert rt.secret('DEEPSEEK_API_KEY')=='changed'
    key=c.get(A).json()['candidates'][0]['id']
    r=c.post(A+'/preview',json=dict(id=key,scene='answer',confirmed=True))
    assert not r.json()['matched']
    assert c.post(A+'/'+key+'/disable').status_code==409
