from datetime import datetime,timedelta,timezone
from app.core.db import transaction,one,insert,now


def prepare_bound_attempt(clients,monkeypatch):
    t=clients['teacher'];s=clients['student'];admin=clients['admin']
    cid=t.post('/api/v1/classes',json={'name':'合成评分测试'}).json()['id']
    invite=t.post(f'/api/v1/classes/{cid}/invites',json={'max_uses':2}).json()['code']
    s.post('/api/v1/class-invites/'+invite+'/join')
    task=t.post('/api/v1/teacher/tasks',json={'class_id':cid,'title':'合成单题','description':'测试',
        'minutes':10,'due_at':(datetime.now(timezone.utc)+timedelta(days=2)).isoformat(),
        'questions':[{'id':'q','skill':'recursion','prompt':'说明递归结束条件','kind':'subjective'}]}).json()['id']
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_BINDINGS','1')
    draft=t.post(f'/api/v1/teacher/tasks/{task}/open-rubric-drafts',json={'dimensions':{'coverage':10},'total':10}).json()
    admin.post('/api/v1/admin/open-rubrics/'+draft['id']+'/reviews',json={'content_hash':draft['content_hash'],
        'checks':{k:True for k in ('correctness','coverage','no_answer_leak','alignment','teaching_support')},'evidence':'合成测试，不是实际素材审核批准'})
    # Publish legacy-shaped task first, then seed binding only in isolated DB.
    assert t.post(f'/api/v1/teacher/tasks/{task}/publish').status_code==200
    attempt=s.post(f'/api/v1/tasks/{task}/attempts',json={'answers':{'q':'存在终止分支'},'minutes':1}).json()['id']
    url=f'/api/v1/teacher/submissions/{attempt}/open-rubric-review'
    assert t.get(url).json()['mode']=='legacy'
    feedback=f'/api/v1/submissions/{attempt}/open-rubric-feedback'
    assert s.get(feedback).json()=={'status':'legacy'}
    with transaction() as db:
        owner=one(db,'SELECT owner_id FROM tasks WHERE id=:i',i=task)['owner_id']
        rubric=one(db,'SELECT * FROM open_rubric_versions WHERE id=:i',i=draft['id'])
        insert(db,'task_open_rubric_bindings',task_id=task,question_id='q',rubric_id=draft['id'],prompt_hash=rubric['prompt_hash'],actor_id=owner,created_at=now())
    url=f'/api/v1/teacher/submissions/{attempt}/open-rubric-review'
    assert t.get(url).json()['mode']=='dimensions'
    assert s.get(feedback).json()=={'status':'pending_review','mastery_updated':False}
    assert clients['teacher2'].get(url).status_code==404
    assert s.get(url).status_code==403
    return t,s,admin,task,draft,attempt,url,feedback


def test_opt_in_grade_is_idempotent_correctable_and_does_not_update_mastery(clients,monkeypatch):
    t,s,admin,task,draft,attempt,url,feedback=prepare_bound_attempt(clients,monkeypatch)
    body={'expected_version':0,'marks':{'coverage':{'score':8,'evidence':'合成评分依据'}}}
    headers={'Idempotency-Key':'grade-one'}
    assert s.post(url,json=body,headers=headers).status_code==403
    first=t.post(url,json=body,headers=headers);assert first.status_code==201,first.text
    assert t.get(url).json()['latest']['version']==1
    feedback=f'/api/v1/submissions/{attempt}/open-rubric-feedback'
    public=s.get(feedback)
    assert public.status_code==200 and public.json()['earned']=='8'
    assert set(public.json())=={'status','version','earned','maximum','created_at','mastery_updated'}
    assert clients['student2'].get(feedback).status_code==404
    assert t.get(feedback).status_code==403
    assert clients['teacher2'].post(url,json=body,headers=headers).status_code==404
    assert t.post(url,json=body).status_code==422
    conflict={'expected_version':0,'marks':{'coverage':{'score':7,'evidence':'另一个分值'}}}
    assert t.post(url,json=conflict,headers=headers).status_code==409
    assert t.post(url,json=body,headers=headers).json()==first.json()
    assert t.post(url,json=body,headers={'Idempotency-Key':'stale'}).status_code==409
    correction={'expected_version':1,'marks':{'coverage':{'score':5,'evidence':'合成更正依据'}}}
    assert t.post(url,json=correction,headers={'Idempotency-Key':'grade-two'}).json()['version']==2
    assert s.get(feedback).json()['version']==2 and s.get(feedback).json()['earned']=='5'
    invalid={'expected_version':2,'marks':{'coverage':{'score':11,'evidence':'越界合成评分'}}}
    assert t.post(url,json=invalid,headers={'Idempotency-Key':'invalid'}).status_code==422
    reject={'content_hash':draft['content_hash'],
        'checks':{k:False for k in ('correctness','coverage','no_answer_leak','alignment','teaching_support')},'evidence':'合成撤回，不构成实际素材审核'}
    assert admin.post('/api/v1/admin/open-rubrics/'+draft['id']+'/reviews',json=reject).status_code==201
    assert s.get(feedback).json()=={'status':'review_unavailable','mastery_updated':False}
    new_grade={'expected_version':2,'marks':{'coverage':{'score':6,'evidence':'审核撤回后不得新评分'}}}
    assert t.post(url,json=new_grade,headers={'Idempotency-Key':'rejected'}).status_code==409
    # An authorized replay only retrieves its historical result after withdrawal.
    assert t.post(url,json=body,headers=headers).json()==first.json()
    monkeypatch.delenv('ZHIXING_OPEN_RUBRIC_BINDINGS')
    assert s.get(feedback).json()=={'status':'disabled','mastery_updated':False}
    assert t.get(url).json()['mode']=='disabled'
    assert t.post(url,json=new_grade,headers={'Idempotency-Key':'off'}).status_code==404
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_BINDINGS','1')
    assert t.post(f'/api/v1/teacher/submissions/{attempt}/review',json={'score':1,'comment':'绕过'}).status_code==409
    with transaction() as db:
        assert one(db,'SELECT count(*) n FROM open_rubric_grades WHERE attempt_id=:i',i=attempt)['n']==2
        assert one(db,'SELECT count(*) n FROM observations WHERE attempt_id=:i',i=attempt)['n']==0
        assert one(db,'SELECT status FROM attempts WHERE id=:i',i=attempt)['status']=='pending_review'


import pytest
@pytest.mark.parametrize('same_key',[False,True])
def test_concurrent_grade_requests_are_serialized(clients,monkeypatch,same_key):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from fastapi.testclient import TestClient
    from app.main import app
    t,s,admin,task,draft,attempt,url,feedback=prepare_bound_attempt(clients,monkeypatch)
    barrier=Barrier(2)
    def submit(index):
        with TestClient(app) as client:
            client.cookies.update(t.cookies)
            barrier.wait(timeout=10)
            return client.post(url,json={'expected_version':0,'marks':{'coverage':{'score':8,'evidence':'并发合成评分依据'}}},
                headers={'Idempotency-Key':'shared' if same_key else 'concurrent-'+str(index)})
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(submit,[0,1]))
    assert sorted(r.status_code for r in results)==([201,201] if same_key else [201,409])
    if same_key:assert results[0].json()==results[1].json()
    with transaction() as db:
        assert one(db,'SELECT count(*) n FROM open_rubric_grades WHERE attempt_id=:i',i=attempt)['n']==1
        assert one(db,'SELECT count(*) n FROM observations WHERE attempt_id=:i',i=attempt)['n']==0
    assert s.get(feedback).json()['version']==1

def test_bound_question_skill_change_prevents_grade(clients,monkeypatch):
    import json
    from app.core.db import run,dump
    t,s,admin,task,draft,attempt,url,feedback=prepare_bound_attempt(clients,monkeypatch)
    with transaction() as db:
        questions=json.loads(one(db,'SELECT questions FROM tasks WHERE id=:i',i=task)['questions'])
        questions[0]['skill']='stack'
        run(db,'UPDATE tasks SET questions=:q WHERE id=:i',q=dump(questions),i=task)
    response=t.post(url,json={'expected_version':0,'marks':{'coverage':{'score':8,'evidence':'旧评分不能用于新知识点'}}},headers={'Idempotency-Key':'changed-skill'})
    assert response.status_code==409,response.text
    with transaction() as db:
        assert one(db,'SELECT count(*) n FROM open_rubric_grades WHERE attempt_id=:i',i=attempt)['n']==0

def test_opt_in_publish_grade_and_correction_without_mastery(clients,monkeypatch):
    from app.core.db import run
    t,s,admin,old_task,old_draft,old_attempt,url,feedback=prepare_bound_attempt(clients,monkeypatch)
    with transaction() as db:cid=one(db,'SELECT class_id FROM tasks WHERE id=:i',i=old_task)['class_id']
    task=t.post('/api/v1/teacher/tasks',json={'class_id':cid,'title':'正式连接合成任务','description':'隔离测试',
        'minutes':10,'due_at':(datetime.now(timezone.utc)+timedelta(days=2)).isoformat(),
        'questions':[{'id':'q','skill':'recursion','prompt':'解释递归如何终止','kind':'subjective'}]}).json()['id']
    draft=t.post(f'/api/v1/teacher/tasks/{task}/open-rubric-drafts',json={'dimensions':{'coverage':10},'total':10}).json()
    checks={k:True for k in ('correctness','coverage','no_answer_leak','alignment','teaching_support')}
    assert admin.post('/api/v1/admin/open-rubrics/'+draft['id']+'/reviews',json={'content_hash':draft['content_hash'],'checks':checks,'evidence':'合成正式链路测试，不是正式内容审核'}).status_code==201
    assert t.post(f'/api/v1/teacher/tasks/{task}/open-rubric-binding',json={'rubric_id':draft['id']}).status_code==200
    assert t.post(f'/api/v1/teacher/tasks/{task}/publish').status_code==409
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_PUBLICATION','1')
    assert t.get(f'/api/v1/teacher/tasks/{task}/open-rubric-status').json()['publication_allowed'] is True
    assert t.post(f'/api/v1/teacher/tasks/{task}/publish').status_code==200
    attempt=s.post(f'/api/v1/tasks/{task}/attempts',json={'answers':{'q':'输入趋向结束条件'},'minutes':1}).json()['id']
    for version,score in [(0,8),(1,5)]:
        grade=t.post(f'/api/v1/teacher/submissions/{attempt}/open-rubric-review',json={'expected_version':version,'marks':{'coverage':{'score':score,'evidence':'合成评分与更正依据'}}},headers={'Idempotency-Key':'formal-'+str(version)})
        assert grade.status_code==201,grade.text
        with transaction() as db:
            a=one(db,'SELECT status,score FROM attempts WHERE id=:i',i=attempt)
            assert a['status']=='scored' and a['score'] is None
            assert one(db,'SELECT count(*) n FROM observations WHERE attempt_id=:i',i=attempt)['n']==0
        public=s.get(f'/api/v1/submissions/{attempt}/open-rubric-feedback').json()
        assert public['earned']==str(score)
        listing=t.get('/api/v1/teacher/tasks').json()
        submission=next(row for row in listing if row['id']==task)['submissions'][0]
        assert submission['score'] is None
        assert submission['open_rubric_feedback']['earned']==str(score)


@pytest.mark.parametrize('change',['skill','prompt','kind','mode'])
def test_feedback_hides_score_when_current_task_binding_changes(clients,monkeypatch,change):
    import json
    from app.core.db import run,dump
    t,s,admin,task,draft,attempt,url,feedback=prepare_bound_attempt(clients,monkeypatch)
    assert t.post(url,json={'expected_version':0,'marks':{'coverage':{'score':8,'evidence':'合成评分依据'}}},headers={'Idempotency-Key':'before-change'}).status_code==201
    assert s.get(feedback).json()['earned']=='8'
    with transaction() as db:
        current=one(db,'SELECT * FROM tasks WHERE id=:i',i=task)
        if change=='mode':run(db,"UPDATE tasks SET mode='text' WHERE id=:i",i=task)
        else:
            qs=json.loads(current['questions']);qs[0][change]={'skill':'stack','prompt':'另一个题目','kind':'single'}[change]
            run(db,'UPDATE tasks SET questions=:q WHERE id=:i',q=dump(qs),i=task)
    assert s.get(feedback).json()=={'status':'review_unavailable','mastery_updated':False}
    tasks=s.get('/api/v1/learners/me/tasks').json()
    assert next(row for row in tasks if row['id']==task)['attempt']['score'] is None
    listing=t.get('/api/v1/teacher/tasks').json()
    assert next(row for row in listing if row['id']==task)['submissions'][0]['open_rubric_feedback']['status']=='review_unavailable'

@pytest.mark.parametrize('enabled',[True,False])
def test_legacy_score_cache_is_hidden_in_all_task_read_routes(clients,monkeypatch,enabled):
    from app.core.db import run
    t,s,admin,task,draft,attempt,url,feedback=prepare_bound_attempt(clients,monkeypatch)
    with transaction() as db:
        run(db,"UPDATE attempts SET score=0.99,feedback=:f WHERE id=:i",f='[{"comment":"legacy internal cached feedback"}]',i=attempt)
    if not enabled:monkeypatch.delenv('ZHIXING_OPEN_RUBRIC_BINDINGS')
    tasks=s.get('/api/v1/learners/me/tasks').json()
    shown=next(row for row in tasks if row['id']==task)['attempt']
    assert shown['score'] is None and shown['feedback']==[]
    records=s.get('/api/v1/learning-records').json()['attempts']
    shown=next(row for row in records if row['id']==attempt)
    assert shown['score'] is None and shown['feedback']==[]
    replay=s.post(f'/api/v1/tasks/{task}/attempts',json={'answers':{'q':'replay'},'minutes':1})
    assert replay.status_code==200,replay.text
    assert replay.json()['score'] is None and replay.json()['feedback']==[]
    teacher=t.get('/api/v1/teacher/tasks').json()
    shown=next(row for row in teacher if row['id']==task)['submissions'][0]
    assert shown['score'] is None and shown['feedback']=='[]'
    with transaction() as db:
        assert one(db,'SELECT score FROM attempts WHERE id=:i',i=attempt)['score']==0.99

def test_profile_history_does_not_infer_mastery_from_cached_task_score(clients,monkeypatch):
    import json
    from app.core.db import run,touch
    t,s,admin,task,draft,attempt,url,feedback=prepare_bound_attempt(clients,monkeypatch)
    before=s.get('/api/v1/learners/me/profile').json()
    with transaction() as db:
        run(db,"UPDATE attempts SET score=1,feedback=:f WHERE id=:i",f='[{"comment":"private-rubric-cache-marker"}]',i=attempt)
        touch(db,'student')
    after=s.get('/api/v1/learners/me/profile').json()
    assert after['mastery_state']==before['mastery_state']
    assert after['evidence_quality']['valid_observations']==0
    assert 'private-rubric-cache-marker' not in json.dumps(after)
    history=s.get('/api/v1/learners/me/profile/history')
    assert history.status_code==200 and 'private-rubric-cache-marker' not in history.text
    assert all(not json.loads(row['payload'])['mastery_state'] for row in history.json())

def test_formal_grade_refresh_marker_is_not_repeated_on_retry(clients,monkeypatch):
    t,s,admin,task,draft,attempt,url,feedback=prepare_bound_attempt(clients,monkeypatch)
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_PUBLICATION','1')
    def watermark():
        with transaction() as db:return one(db,"SELECT watermark FROM users WHERE id='student'")['watermark']
    before=watermark()
    body={'expected_version':0,'marks':{'coverage':{'score':8,'evidence':'合成评分刷新依据'}}}
    headers={'Idempotency-Key':'refresh-once'}
    assert t.post(url,json=body,headers=headers).status_code==201
    assert watermark()==before+1
    assert t.post(url,json=body,headers=headers).status_code==201
    assert watermark()==before+1
    profile=s.get('/api/v1/learners/me/profile').json()
    assert profile['evidence_quality']['pending_review']==0
    assert profile['evidence_quality']['valid_observations']==0
