import os
import pytest
from app.services import ai_runtime as rt
from app.api import models, ai_setup
from test_platform import P

A=P+'/admin/ai'


@pytest.fixture(autouse=True)
def isolated(monkeypatch,tmp_path):
    monkeypatch.setattr(rt,'DATA',tmp_path)
    monkeypatch.delenv('DEEPSEEK_API_KEY',raising=False)


def test_access(clients):
    assert clients['teacher'].get(A).status_code==403
    client=clients['admin']
    assert client.get(A,headers={'origin':'https://other.invalid'}).status_code==403
    assert client.post(A+'/probe',json={'key':'nonsecret-canary'}).status_code==422
    assert 'nonsecret-canary' not in client.post(A+'/probe',json={'key':'nonsecret-canary'}).text
    assert client.post(P+'/admin/model-configs',json={'model':'x','endpoint':'http://localhost:11434'}).status_code==422
    assert client.post(P+'/admin/model-configs',json={'model':'x','secret_env':'OPENAI_API_KEY'}).status_code==422
    assert client.put(A+'/policy',json={'mode':'mixed','limits':{'global':0,'student':1,'teacher':2}}).status_code==409


@pytest.mark.skipif(os.name!='nt',reason='Windows DPAPI')
def test_credentials(clients,monkeypatch):
    client=clients['admin']
    monkeypatch.setattr(ai_setup,'tags',lambda:[])
    monkeypatch.setattr(models,'call_model',lambda *a,**kw:{'ok':True,'answer':2,'question':'1+1'})
    body={'provider':'deepseek','key':'nonsecret-canary','model':'test','save':True}
    assert client.post(A+'/probe',json=body).json()['exercise_ok']
    assert rt.secret('DEEPSEEK_API_KEY')==body['key']
    assert body['key'].encode() not in (rt.DATA/'ai-runtime.sqlite').read_bytes()
    assert body['key'] not in client.get(A).text
    assert client.delete(A+'/keys/deepseek').is_success
    assert not rt.secret('DEEPSEEK_API_KEY')


def test_limit(clients):
    client=clients['admin']
    assert client.put(A+'/policy',json={'mode':'active','limits':{'global':1,'student':1,'teacher':2}}).is_success
    rt.finish(rt.reserve('deepseek','demo'),{'total_tokens':30},True)
    with pytest.raises(models.HTTPException) as e:
        rt.reserve('openai','demo')
    assert e.value.status_code==429
    assert rt.daily()[0]['tokens']==30
    rt.finish(rt.reserve('ollama','demo'),ok=True)


def test_local_registration(clients,monkeypatch):
    client=clients['admin']
    r=client.post(P+'/admin/model-configs',json={'model':'qwen3:0.6b','endpoint':rt.LOCAL})
    assert r.status_code==201
    monkeypatch.setattr(ai_setup,'tags',lambda:None)
    assert client.post(P+'/admin/model-configs/'+r.json()['id']+'/evaluate').json()['code']=='LOCAL_OFFLINE'
    assert client.post(P+'/admin/model-configs/'+r.json()['id']+'/activate').status_code==409

@pytest.mark.parametrize('provider', ['openai','deepseek','dashscope'])
def test_provider_contract(clients,monkeypatch,provider):
    captured=[]
    class Client:
        def __init__(self,**kw):
            assert not kw['follow_redirects']
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def post(self,url,headers,json):
            captured.append(url)
            assert headers['Authorization']=='Bearer test-canary'
            class Reply:
                status_code=200
                def json(self):
                    return {'choices':[{'message':{'content':'{"ok":true,"question":"1+1","answer":2}'}}],
                            'usage':{'total_tokens':15}}
            return Reply()
    monkeypatch.setattr(models.httpx,'Client',Client)
    r=clients['admin'].post(A+'/probe',json={'model':'example','provider':provider,'key':'test-canary'})
    assert r.json()['exercise_ok'] and 'test-canary' not in r.text
    assert captured==[rt.PROVIDERS[provider][1]+'/chat/completions']
    assert rt.daily()[0]['tokens']==15
    with rt.store() as db:
        assert db.execute('select role from calls').fetchone()[0]=='admin'


def test_mode_and_daily(monkeypatch):
    monkeypatch.setattr(rt,'actor',rt.ContextVar('case',default={'identity':('u1','student')}))
    rt.put('student',1)
    rt.finish(rt.reserve('openai','model'),ok=True)
    with pytest.raises(models.HTTPException) as exc:rt.reserve('deepseek','other')
    assert exc.value.status_code==429
    rt.actor.set({'identity':('u2','student')})
    rt.finish(rt.reserve('deepseek','model'),ok=True)
    rt.put('mode','local')
    with pytest.raises(models.HTTPException) as exc:rt.reserve('dashscope','web-search')
    assert exc.value.detail['code']=='LOCAL_ONLY'
    rt.finish(rt.reserve('ollama','local'),ok=True)


def test_search_and_mixed_fail_closed(clients):
    assert clients['admin'].put(A+'/search/dashscope',json={'key':''}).is_success
    from app.services.web_evidence import search_status
    assert search_status()['provider']=='dashscope'
    from app.core.db import transaction
    rt.put('mode','mixed')
    with transaction() as db, pytest.raises(models.HTTPException):
        rt.local_tutor(db,{'id':'cloud'})


@pytest.mark.parametrize('reason,content,code',[
    ('length','{"partial":','MODEL_OUTPUT_TRUNCATED'),
    ('stop','bad json','MODEL_JSON_INVALID'),
])
def test_usage_survives_invalid_output(monkeypatch,reason,content,code):
    class Client:
        def __init__(self,**kwargs):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def post(self,*args,**kwargs):
            return models.httpx.Response(200,json={
                'choices':[{'finish_reason':reason,'message':{'content':content}}],
                'usage':{'prompt_tokens':479,'completion_tokens':650,'total_tokens':1129}})
    monkeypatch.setattr(models.httpx,'Client',Client)
    cfg=dict(endpoint=rt.PROVIDERS['dashscope'][1],model='qwen-plus')
    with pytest.raises(models.HTTPException) as exc:
        models.call_model(cfg,'synthetic',probe=True,override='synthetic')
    assert exc.value.detail['code']==code
    assert rt.daily()[0]['failures']==1
    assert rt.daily()[0]['tokens']==1129
