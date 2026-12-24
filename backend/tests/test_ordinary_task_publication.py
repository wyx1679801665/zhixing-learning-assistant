import json
from datetime import datetime, timedelta, timezone
import pytest
from app.core.db import transaction, one, run, dump

P='/api/v1'

@pytest.mark.parametrize('mode,text',[('text','本次学习记录'),('link','https://example.org/work'),('checkin','')])
def test_ordinary_tasks_publish_without_admin_or_rubric(clients,monkeypatch,mode,text):
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_BINDINGS','0')
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_PUBLICATION','0')
    teacher,student=clients['teacher'],clients['student']
    cid=teacher.post(P+'/classes',json={'name':'普通任务直接发布验收'}).json()['id']
    code=teacher.post(f'{P}/classes/{cid}/invites',json={'max_uses':2}).json()['code']
    assert student.post(P+'/class-invites/'+code+'/join').status_code==200
    # Old clients may send a question left over after switching completion modes.
    leftover=[{'id':'old','skill':'functions','kind':'subjective','prompt':'遗留主观题',
               'additional_skills':['recursion'], 'rubric_dimensions':[{'name':'旧维度','maximum':5,'skills':['functions']}]}]
    created=teacher.post(P+'/teacher/tasks',json={'class_id':cid,'title':'直接发布'+mode,
        'description':'普通任务，无需评分审核','mode':mode,'minutes':5,
        'due_at':(datetime.now(timezone.utc)+timedelta(days=5)).isoformat(),'questions':leftover})
    assert created.status_code==201,created.text
    id=created.json()['id'];url=f'{P}/teacher/tasks/{id}'
    assert teacher.get(url).json()['questions']==[]
    with transaction() as db:
        assert json.loads(one(db,'SELECT questions FROM tasks WHERE id=:i',i=id)['questions'])==[]
        # Simulate an old persisted draft with leftover subjective question fields.
        run(db,'UPDATE tasks SET questions=:q WHERE id=:i',q=dump(leftover),i=id)
    preview=teacher.get(url+'/publish-preview')
    assert preview.status_code==200,preview.text
    assert preview.json()['question_count']==0
    assert clients['teacher2'].post(url+'/publish').status_code==404
    published=teacher.post(url+'/publish')
    assert published.status_code==200,published.text
    task=next(t for t in student.get(P+'/learners/me/tasks').json() if t['id']==id)
    assert task['questions']==[]
    assert student.put(f'{P}/tasks/{id}/draft',json={'text':text,'answers':{},'minutes':1}).status_code==200
    submitted=student.post(f'{P}/tasks/{id}/attempts',json={'text':text,'answers':{},'minutes':1})
    assert submitted.status_code==200,submitted.text
    assert submitted.json()['status']=='scored' and submitted.json()['score'] is None
    assert student.post(f'{P}/tasks/{id}/attempts',json={'text':text,'answers':{},'minutes':1}).json()['id']==submitted.json()['id']
    assert teacher.post(f"{P}/teacher/submissions/{submitted.json()['id']}/review",json={'score':1,'comment':'不能给普通任务写入掌握度'}).status_code==409
    with transaction() as db:
        aid=submitted.json()['id']
        assert one(db,'SELECT COUNT(*) n FROM observations WHERE attempt_id=:i',i=aid)['n']==0
        assert one(db,'SELECT COUNT(*) n FROM task_open_rubric_bindings WHERE task_id=:i',i=id)['n']==0
        assert one(db,'SELECT status FROM assignments WHERE task_id=:i',i=id)['status']=='completed'
        for action in ('task_answer_draft_saved','task_answer_submitted'):
            event=one(db,'SELECT count(*) n FROM audit_logs WHERE target_id=:i AND action=:a',i=id,a=action)
            assert event['n']==1
