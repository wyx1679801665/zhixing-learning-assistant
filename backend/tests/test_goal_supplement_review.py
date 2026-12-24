from app.core.db import insert, one, transaction
from fastapi import HTTPException
import pytest
import json

P='/api/v1'


def test_engineering_supplement_is_persisted_and_reviewed_without_publishing(clients,monkeypatch):
    with transaction() as db:
        insert(db,'project_goal_proposals',id='supplement-proposal',student_id='student',
               description='建设图形渲染工程',mode='cloud',model_config_id=None,
               analysis='{"skills":[],"uncovered_capabilities":["渲染"]}',created_at='2026-11-28')
    unit={'addressed_capability':'渲染','course':'图形学','chapter':'渲染基础','knowledge':'光照模型',
          'prerequisites':[],'body':'光照模型的学习正文。'*25,
          'questions':[{'phase':phase,'prompt':phase+'：光照模型用于什么？',
                        'options':['计算明暗','管理账号'],'answer':0,'explanation':'光照决定表面明暗。'}
                       for phase in ('diagnostic','practice','retest')]}
    requests=[]
    def model(agent,task):
        requests.append(task)
        return {'units':[unit]},'test-model'
    monkeypatch.setattr('app.services.goal_supplement.model_call',model)
    created=clients['student'].post(P+'/goals/interpretations/supplement-proposal/supplement',json={'cloud_consent':True})
    assert created.status_code==201,created.text
    assert requests[0]['operation']=='missing-curriculum-draft-v2'
    assert '只生成1个' in requests[0]['instruction']
    assert requests[0]['missing']==['渲染']
    assert requests[0]['output']['units'][0]['addressed_capability']
    assert len(requests[0]['output']['units'][0]['questions'])==3
    assert 'answer' not in str(created.json())
    assert clients['student2'].get(P+'/goals/interpretations/supplement-proposal/supplement').status_code==404
    status=clients['student'].get(P+'/goals/interpretations/supplement-proposal/supplement').json()
    assert status['items'][0]['status']=='pending_review'
    assert status['items'][0]['addressed_capability']=='渲染'
    saved=clients['student'].post(P+'/engineering-goals/drafts',json={'draft_id':'supplement-proposal','description':'建设图形渲染工程','due_date':'2027-02-10','weekly_minutes':360})
    assert saved.status_code==201,saved.text
    reopened=clients['student'].get(P+'/engineering-goals/drafts').json()
    assert next(d for d in reopened if d['id']=='supplement-proposal')['settings']['due_date']=='2027-02-10'
    assert 'payload' not in str(status)
    assert 'answer' not in str(status)
    assert clients['student'].get(P+'/admin/goal-supplement-units').status_code==403
    queue=clients['admin'].get(P+'/admin/goal-supplement-units').json()
    assert queue[0]['payload']['questions'][0]['answer']==0
    reviewed=clients['admin'].post(P+'/admin/goal-supplement-units/'+queue[0]['id']+'/review',
        json={'approved':True,'comment':'已核对内容，等待正式课程发布'})
    assert reviewed.status_code==200,reviewed.text
    assert clients['student'].get(P+'/goals/interpretations/supplement-proposal/supplement').json()['items'][0]['status']=='approved'
    with transaction() as db:
        assert one(db,"SELECT COUNT(*) AS n FROM curriculum_catalog_skills WHERE name='光照模型'")['n']==0


def test_supplement_timeout_leaves_no_partial_draft_and_can_retry(clients,monkeypatch):
    with transaction() as db:
        insert(db,'project_goal_proposals',id='timeout-proposal',student_id='student',
               description='建设图形渲染工程',mode='cloud',model_config_id=None,
               analysis='{"skills":[],"uncovered_capabilities":["渲染"]}',created_at='2026-11-28')
    def timeout(*args):raise HTTPException(503,{'code':'MODEL_TIMEOUT','message':'模型请求超时'})
    monkeypatch.setattr('app.services.goal_supplement.model_call',timeout)
    failed=clients['student'].post(P+'/goals/interpretations/timeout-proposal/supplement',json={'cloud_consent':True})
    assert failed.status_code==503
    assert clients['student'].get(P+'/goals/interpretations/timeout-proposal/supplement').json()['items']==[]
    unit={'addressed_capability':'渲染','course':'图形学','chapter':'渲染基础','knowledge':'光照模型','prerequisites':[],
          'body':'光照模型的学习正文。'*25,
          'questions':[{'phase':phase,'prompt':phase+'：光照模型用于什么？','options':['计算明暗','管理账号'],
                        'answer':0,'explanation':'光照决定表面明暗。'}
                       for phase in ('diagnostic','practice','retest')]}
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *args:({'units':[{**unit,'questions':unit['questions'][:1]}]},'test-model'))
    invalid=clients['student'].post(P+'/goals/interpretations/timeout-proposal/supplement',json={'cloud_consent':True})
    assert invalid.status_code==503
    assert clients['student'].get(P+'/goals/interpretations/timeout-proposal/supplement').json()['items']==[]
    unrelated={**unit,'addressed_capability':'网络协议'}
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *args:({'units':[unrelated]},'test-model'))
    wrong_scope=clients['student'].post(P+'/goals/interpretations/timeout-proposal/supplement',json={'cloud_consent':True})
    assert wrong_scope.status_code==503 and wrong_scope.json()['code']=='MODEL_SCOPE_INVALID'
    assert clients['student'].get(P+'/goals/interpretations/timeout-proposal/supplement').json()['items']==[]
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *args:({'units':[unit,unit]},'test-model'))
    too_many=clients['student'].post(P+'/goals/interpretations/timeout-proposal/supplement',json={'cloud_consent':True})
    assert too_many.status_code==503
    assert clients['student'].get(P+'/goals/interpretations/timeout-proposal/supplement').json()['items']==[]
    for invalid_unit in (None,[]):
        monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *args:({'units':[invalid_unit]},'test-model'))
        malformed=clients['student'].post(P+'/goals/interpretations/timeout-proposal/supplement',json={'cloud_consent':True})
        assert malformed.status_code==503
        assert malformed.json()['code']=='MODEL_SCHEMA_INVALID'
        assert clients['student'].get(P+'/goals/interpretations/timeout-proposal/supplement').json()['items']==[]
    wrong_phase={**unit,'questions':[{**unit['questions'][0],'phase':[]},*unit['questions'][1:]]}
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *args:({'units':[wrong_phase]},'test-model'))
    malformed=clients['student'].post(P+'/goals/interpretations/timeout-proposal/supplement',json={'cloud_consent':True})
    assert malformed.status_code==503 and malformed.json()['code']=='MODEL_SCHEMA_INVALID'
    assert clients['student'].get(P+'/goals/interpretations/timeout-proposal/supplement').json()['items']==[]
    duplicate_options={**unit,'questions':[{**unit['questions'][0],'options':['计算明暗',' 计算明暗 ']},*unit['questions'][1:]]}
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *args:({'units':[duplicate_options]},'test-model'))
    malformed=clients['student'].post(P+'/goals/interpretations/timeout-proposal/supplement',json={'cloud_consent':True})
    assert malformed.status_code==503 and malformed.json()['code']=='MODEL_SCHEMA_INVALID'
    assert clients['student'].get(P+'/goals/interpretations/timeout-proposal/supplement').json()['items']==[]
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *args:({'units':[unit]},'test-model'))
    retry=clients['student'].post(P+'/goals/interpretations/timeout-proposal/supplement',json={'cloud_consent':True})
    assert retry.status_code==201,retry.text


@pytest.mark.parametrize('goal_text,capability,course',[
    ('构建企业远程接入方案','VPN 协议适配','网络安全'),
    ('实现实时三维场景','光照计算','计算机图形学'),
    ('分析传感器采样数据','线性回归建模','数据分析'),
])
def test_supplement_binds_different_goals_to_their_own_gap(clients,monkeypatch,goal_text,capability,course):
    with transaction() as db:
        insert(db,'project_goal_proposals',id='cross-topic-proposal',student_id='student',
               description=goal_text,mode='cloud',model_config_id=None,
               analysis=json.dumps({'skills':[],'uncovered_capabilities':[capability]},ensure_ascii=False),
               created_at='2026-12-03')
    unit={'addressed_capability':capability,'course':course,'chapter':capability,'knowledge':capability,
          'prerequisites':[],'body':(capability+'的概念、适用条件与验证步骤。')*25,
          'questions':[{'phase':phase,'prompt':phase+'：'+capability+'的适用条件是什么？',
                        'options':['依照场景验证','忽略输入条件'],'answer':0,
                        'explanation':'应结合输入条件与场景验证。'}
                       for phase in ('diagnostic','practice','retest')]}
    calls=[]
    def model(agent,payload):
        calls.append(payload)
        return {'units':[unit]},None
    monkeypatch.setattr('app.services.goal_supplement.model_call',model)
    response=clients['student'].post(P+'/goals/interpretations/cross-topic-proposal/supplement',json={'cloud_consent':True})
    assert response.status_code==201,response.text
    assert calls[0]['missing']==[capability]
    assert response.json()['units'][0]['addressed_capability']==capability
    queue=clients['admin'].get(P+'/admin/goal-supplement-units').json()
    assert queue[0]['payload']['addressed_capability']==capability
    assert queue[0]['status']=='pending_review'
