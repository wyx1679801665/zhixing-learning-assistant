import json
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from app.core.db import transaction, one, run, dump
from test_subjective_question_bank import payload
from test_stage3 import publish

P = '/api/v1'
CHECKS = {k: True for k in ('correctness', 'coverage', 'no_answer_leak', 'alignment', 'teaching_support')}


def prepare(clients, monkeypatch):
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_BINDINGS', '1')
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_PUBLICATION', '1')
    t, s = clients['teacher'], clients['student']
    bank = publish(clients, body=payload())
    selected = next(r for r in t.get(P+'/question-bank/pickable').json() if r['id'] == bank)
    cid = t.post(P+'/classes', json={'name': '多知识点主观题隔离测试'}).json()['id']
    invite = t.post(f'{P}/classes/{cid}/invites', json={'max_uses': 2}).json()['code']
    assert s.post(P+'/class-invites/'+invite+'/join').status_code == 200
    question = {**selected['content'], 'id': 'scope-q', 'bank_version_id': bank}
    body = dict(class_id=cid, title='解释函数与递归', description='说明调用机制及终止条件', minutes=10,
                due_at=(datetime.now(timezone.utc)+timedelta(days=2)).isoformat(), questions=[question])
    response = t.post(P+'/teacher/tasks', json=body)
    assert response.status_code == 201, response.text
    task = response.json()['id']
    return task, bank


def test_bank_snapshot_to_approved_score_only_task(clients, monkeypatch):
    task, bank = prepare(clients, monkeypatch)
    t, s, admin = clients['teacher'], clients['student'], clients['admin']
    base = f'{P}/teacher/tasks/{task}'
    assert t.post(base+'/publish').status_code == 409
    draft = t.post(base+'/open-rubric-drafts', json={'from_question': True})
    assert draft.status_code == 201, draft.text
    draft = draft.json()
    detail = admin.get(P+'/admin/open-rubrics/'+draft['id']).json()
    rubric = json.loads(detail['version']['payload'])
    assert rubric['skill_scope'] == ['functions', 'recursion']
    assert rubric['dimension_skills'] == {'调用机制': ['functions'], '递归终止': ['recursion'], '表达清晰': []}
    assert rubric['total'] == 12
    review = admin.post(P+'/admin/open-rubrics/'+draft['id']+'/reviews', json={
        'content_hash': draft['content_hash'], 'checks': CHECKS, 'evidence': '隔离测试逐项核对，不是正式教学素材批准'})
    assert review.status_code == 201, review.text
    assert t.post(base+'/open-rubric-binding', json={'rubric_id': draft['id']}).status_code == 200
    before = t.get(base).json()
    for key, value in [('additional_skills', []), ('answer', '更改参考答案'), ('rubric_dimensions', [])]:
        altered = deepcopy(before['questions'])
        altered[0][key] = value
        assert t.patch(base, json={'version': before['version'], 'questions': altered}).status_code == 409
    # Bank retirement must not rewrite an already copied task or its review.
    assert admin.post(f'{P}/question-bank/{bank}/review', json={'action': 'disable', 'comment': '测试来源停用，保留任务快照'}).status_code == 200
    assert t.post(base+'/publish').status_code == 200
    student_task = next(r for r in s.get(P+'/learners/me/tasks').json() if r['id'] == task)
    q = student_task['questions'][0]
    assert q['additional_skills'] == ['recursion']
    assert not set(q) & {'answer', 'explanation', 'rubric_dimensions'}
    attempt = s.post(f'{P}/tasks/{task}/attempts', json={'answers': {'scope-q': '调用保留上下文；递归须终止并缩小规模。'}, 'minutes': 1})
    assert attempt.status_code == 200, attempt.text
    aid = attempt.json()['id']
    assert t.post(f'{P}/teacher/submissions/{aid}/review', json={'score': 1, 'comment': '尝试旧评分入口'}).status_code == 409
    grade_url = f'{P}/teacher/submissions/{aid}/open-rubric-review'
    result = t.post(grade_url, json={'expected_version': 0, 'marks': {
        name: {'score': max_, 'evidence': '测试维度依据'} for name, max_ in rubric['dimensions'].items()
    }}, headers={'Idempotency-Key': 'snapshot-grade'})
    assert result.status_code == 201, result.text
    feedback = s.get(f'{P}/submissions/{aid}/open-rubric-feedback').json()
    assert feedback['earned'] == '12' and feedback['maximum'] == '12' and feedback['mastery_updated'] is False
    with transaction() as db:
        assert one(db, 'SELECT COUNT(*) n FROM observations WHERE attempt_id=:i', i=aid)['n'] == 0
        stored = json.loads(one(db, 'SELECT questions FROM tasks WHERE id=:i', i=task)['questions'])
        stored[0]['additional_skills'] = ['stack']
        run(db, 'UPDATE tasks SET questions=:q WHERE id=:i', q=dump(stored), i=task)
    assert s.get(f'{P}/submissions/{aid}/open-rubric-feedback').json()['status'] == 'review_unavailable'
    assert t.post(grade_url, json={'expected_version': 1, 'marks': {}}, headers={'Idempotency-Key': 'tampered-scope'}).status_code == 409


def test_changed_scope_invalidates_pending_review_and_bad_mapping_is_rejected(clients, monkeypatch):
    task, _ = prepare(clients, monkeypatch)
    t, admin = clients['teacher'], clients['admin']
    base = f'{P}/teacher/tasks/{task}'
    bad = t.post(base+'/open-rubric-drafts', json={'dimensions': {'内容': 10}, 'total': 10,
                                                 'dimension_skills': {'内容': ['functions']}})
    assert bad.status_code == 422
    draft = t.post(base+'/open-rubric-drafts', json={'from_question': True}).json()
    before = t.get(base).json()
    questions = before['questions']
    questions[0]['additional_skills'] = ['stack']
    questions[0]['rubric_dimensions'][1]['skills'] = ['stack']
    assert t.patch(base, json={'version': before['version'], 'questions': questions}).status_code == 200
    assert t.get(base+'/open-rubric-drafts').json()[0]['matches_current'] is False
    review = admin.post(P+'/admin/open-rubrics/'+draft['id']+'/reviews', json={
        'content_hash': draft['content_hash'], 'checks': CHECKS, 'evidence': '测试不能批准已变化的题目映射'})
    assert review.status_code == 409
    assert admin.get(P+'/admin/open-rubrics/'+draft['id']).json()['current_prompt_matches'] is False
