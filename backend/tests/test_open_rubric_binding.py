import hashlib,json
from datetime import datetime,timedelta,timezone
from app.core.db import transaction,one,insert,now,run,dump
from app.services.quality_open_response_rubric import fingerprint


def test_binding_defaults_closed_and_bound_draft_cannot_publish(clients,monkeypatch):
    teacher=clients['teacher']
    cid=teacher.post('/api/v1/classes',json={'name':'隔离绑定测试'}).json()['id']
    task=teacher.post('/api/v1/teacher/tasks',json={'class_id':cid,'title':'合成单题','description':'测试',
        'minutes':10,'due_at':(datetime.now(timezone.utc)+timedelta(days=3)).isoformat(),
        'questions':[{'id':'q','skill':'recursion','prompt':'解释递归条件','kind':'subjective'}]}).json()['id']
    url=f'/api/v1/teacher/tasks/{task}/open-rubric-binding'
    monkeypatch.delenv('ZHIXING_OPEN_RUBRIC_BINDINGS',raising=False)
    assert teacher.post(url,json={'rubric_id':'test'}).status_code==404
    assert teacher.get(f'/api/v1/teacher/tasks/{task}/open-rubric-status').json()['status']=='disabled'
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_BINDINGS','1')
    assert teacher.post(url,json={'rubric_id':'missing'}).status_code==409
    draft=teacher.post(f'/api/v1/teacher/tasks/{task}/open-rubric-drafts',json={'dimensions':{'coverage':10},'total':10})
    assert draft.status_code==201,draft.text
    rubric=draft.json();body={'rubric_id':rubric['id']}
    assert teacher.get('/api/v1/admin/open-rubrics').status_code==403
    queue=clients['admin'].get('/api/v1/admin/open-rubrics')
    assert queue.status_code==200 and any(v['id']==rubric['id'] for v in queue.json())
    detail=clients['admin'].get('/api/v1/admin/open-rubrics/'+rubric['id']).json()
    assert detail['task']['id']==task and detail['version']['content_hash']==rubric['content_hash']
    listed=teacher.get(f'/api/v1/teacher/tasks/{task}/open-rubric-drafts')
    assert listed.status_code==200 and listed.json()[0]['id']==rubric['id']
    assert clients['teacher2'].get(f'/api/v1/teacher/tasks/{task}/open-rubric-drafts').status_code==404
    assert teacher.post(url,json=body).status_code==409
    review_url='/api/v1/admin/open-rubrics/'+rubric['id']+'/reviews'
    checks={k:True for k in ('correctness','coverage','no_answer_leak','alignment','teaching_support')}
    review={'checks':checks,'evidence':'合成测试审核，不是对正式素材的批准','content_hash':rubric['content_hash']}
    assert teacher.post(review_url,json=review).status_code==403
    assert clients['admin'].post(review_url,json={**review,'content_hash':'changed'}).status_code==409
    assert clients['admin'].post(review_url,json=review).status_code==201
    assert clients['teacher2'].post(url,json=body).status_code==404
    assert teacher.post(url,json=body).status_code==200
    assert teacher.post(url,json=body).status_code==200
    assert clients['admin'].post(review_url,json={**review,'checks':{**checks,'coverage':False}}).status_code==201
    assert teacher.post(url,json=body).status_code==409
    assert teacher.post(f'/api/v1/teacher/tasks/{task}/publish').status_code==409

    status=teacher.get(f'/api/v1/teacher/tasks/{task}/open-rubric-status').json()
    assert status['latest_review_passed'] is False and status['publication_allowed'] is False

    # A rejected version stays auditable, but cannot be approved for a changed task.
    for field,value in [('id','changed'),('skill','stack'),('kind','single'),('prompt','改变题干')]:
        question={'id':'q','skill':'recursion','prompt':'解释递归条件','kind':'subjective'}
        question[field]=value
        with transaction() as db:
            run(db,'UPDATE tasks SET questions=:q WHERE id=:i',q=dump([question]),i=task)
        assert clients['admin'].get('/api/v1/admin/open-rubrics/'+rubric['id']).json()['current_prompt_matches'] is False
        assert clients['admin'].post(review_url,json=review).status_code==409
        assert clients['admin'].post(review_url,json={**review,'checks':{**checks,'coverage':False}}).status_code==201
