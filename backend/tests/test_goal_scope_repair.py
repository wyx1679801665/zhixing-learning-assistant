from app.services import goal_interpretation as svc
import pytest

@pytest.mark.parametrize('first,second,expected,count',[
(['real'],['bad'],'course',1),(['bad'],['real'],'course',2),
([],[],'unclear',2),(['bad'],['bad'],'unclear',2)])
def test_bounded_scope_repair(monkeypatch,first,second,expected,count):
    calls=[]
    def model(agent,body):
        calls.append(body)
        return {'goal_type':'course','scope_kind':'catalog','skill_ids':first if len(calls)==1 else second},'config'
    monkeypatch.setattr(svc.project,'model_call',model)
    result,_=svc.interpret_model({'catalog':[{'id':'real'}]})
    assert result['goal_type']==expected and len(calls)==count
    if expected=='unclear':assert result['skill_ids']==[] and result['clarifications']
    else:assert result['skill_ids']==['real']

def test_short_references_restore_only_server_catalog_id(monkeypatch):
    def model(agent,body):
        assert body['catalog']==[{'id':'C1','name':'C++基础'}]
        return {'goal_type':'course','scope_kind':'catalog','skill_ids':['C1'],
                'material_estimates':{'C1':{'pages':4}}},'config'
    monkeypatch.setattr(svc.project,'model_call',model)
    result,_=svc.interpret_model({'catalog':[{'id':'long-real-id','name':'C++基础'}]})
    assert result['skill_ids']==['long-real-id']
    assert result['material_estimates']=={'long-real-id':{'pages':4}}

@pytest.mark.parametrize('response',[
 None,[],{'goal_type':'course','scope_kind':'catalog','skill_ids':'C1'},
 {'goal_type':'course','scope_kind':'catalog','skill_ids':['C1','C1']},
 {'goal_type':'course','scope_kind':'none','skill_ids':[]},
 {'goal_type':'project','scope_kind':'graph','skill_ids':['G1']},
 {'goal_type':'knowledge','scope_kind':'catalog','skill_ids':['G1']},
 {'goal_type':'unclear','scope_kind':'catalog','skill_ids':['C1']}])
def test_malformed_scope_never_becomes_a_match(monkeypatch,response):
    calls=[]
    monkeypatch.setattr(svc.project,'model_call',lambda agent,body:(calls.append(body) or response,'config'))
    result,_=svc.interpret_model({'catalog':[{'id':'catalog-real'}],'graph_skills':[{'id':'graph-real'}]})
    assert result['goal_type']=='unclear' and result['skill_ids']==[] and len(calls)==2

@pytest.mark.parametrize('kind,namespace,ids',[
 ('project','none',[]),('project','catalog',[]),('unclear','none',[]),
 ('knowledge','graph',['G1']),('knowledge','catalog',['C1'])])
def test_supported_goal_types(monkeypatch,kind,namespace,ids):
    calls=[]
    monkeypatch.setattr(svc.project,'model_call',lambda agent,body:(calls.append(body) or {'goal_type':kind,'scope_kind':namespace,'skill_ids':ids},'config'))
    result,_=svc.interpret_model({'catalog':[{'id':'catalog-real'}],'graph_skills':[{'id':'graph-real'}]})
    assert result['goal_type']==kind and len(calls)==1
    assert result['skill_ids']==(['graph-real'] if ids==['G1'] else ['catalog-real'] if ids else [])

@pytest.mark.parametrize('description',['学习C++','学习RAG','学习形式语义学','建设一个网络应用','我不知道想学什么'])
def test_invalid_model_scope_becomes_private_unsavable_draft(clients,monkeypatch,description):
    import json
    from app.core.db import transaction,insert,one,now
    with transaction() as db:
        insert(db,'model_configs',id='scope-model',model='synthetic',endpoint='https://example.invalid',secret_env='NO_REAL_KEY',created_at=now())
    calls=[]
    def model(agent,body):
        calls.append(body)
        return {'goal_type':'course','scope_kind':'catalog','skill_ids':['invented']},'scope-model'
    monkeypatch.setattr(svc.project,'model_call',model)
    result=clients['student'].post('/api/v1/goals/interpret',json={'text':description,'cloud_consent':True})
    assert result.status_code==200,result.text
    proposal=result.json()
    assert proposal['goal_type']=='unclear' and proposal['can_save'] is False and not proposal['skills']
    assert len(calls)==2 and proposal['needs_clarification']
    body={'proposal_id':proposal['proposal_id'],'due_date':'2027-03-14','weekly_minutes':300}
    assert clients['student'].post('/api/v1/goals/from-interpretation',json=body).status_code==409
    assert clients['student2'].post('/api/v1/goals/from-interpretation',json=body).status_code==404
    with transaction() as db:
        saved=one(db,'SELECT * FROM project_goal_proposals WHERE id=:i',i=proposal['proposal_id'])
        assert saved['description']==description and saved['student_id']=='student'
        assert json.loads(saved['analysis'])['can_save'] is False
        assert one(db,'SELECT count(*) n FROM goals')['n']==0

def test_unclear_goal_always_offers_actionable_question(monkeypatch):
    response={'goal_type':'unclear','scope_kind':'none','skill_ids':[],'clarifications':[]}
    monkeypatch.setattr(svc.project,'model_call',lambda agent,body:(response,'config'))
    result,_=svc.interpret_model({'catalog':[]})
    assert result['clarifications'] and result['skill_ids']==[]

@pytest.mark.parametrize('code',['MODEL_TIMEOUT','MODEL_RATE_LIMIT','MODEL_AUTH_ERROR','MODEL_SCHEMA_INVALID'])
@pytest.mark.parametrize('during_repair',[False,True])
def test_provider_failure_preserves_existing_analysis(clients,monkeypatch,code,during_repair):
    import json
    from fastapi import HTTPException
    from app.core.db import transaction,insert,one,now,dump
    original={'can_save':True,'goal_type':'course','skill_ids':['previous-real'],
              'draft_settings':{'due_date':'2027-03-14','weekly_minutes':300},'draft_version':3}
    with transaction() as db:
        insert(db,'project_goal_proposals',id='preserved',student_id='student',description='学习C++',mode='unified',analysis=dump(original),created_at=now())
    calls=[]
    def model(agent,body):
        calls.append(body)
        if during_repair and len(calls)==1:
            return {'goal_type':'course','scope_kind':'catalog','skill_ids':['invented']},'unused'
        raise HTTPException(503,{'code':code,'message':'合成供应商故障，请稍后重试'})
    monkeypatch.setattr(svc.project,'model_call',model)
    result=clients['student'].post('/api/v1/goals/interpret',json={'text':'学习C++','draft_id':'preserved','cloud_consent':True})
    assert result.status_code==503 and result.json()['code']==code
    assert len(calls)==(2 if during_repair else 1)
    with transaction() as db:
        saved=one(db,'SELECT * FROM project_goal_proposals WHERE id=:i',i='preserved')
        assert json.loads(saved['analysis'])==original and saved['description']=='学习C++'
        assert one(db,'SELECT count(*) n FROM goals')['n']==0
