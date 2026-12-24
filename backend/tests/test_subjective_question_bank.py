from app.core.db import transaction, one


def payload():
    return dict(skill='functions', additional_skills=['recursion'],
                kind='subjective', prompt='解释函数调用与递归终止条件之间的关系。', options=[],
                answer='函数调用保存执行上下文，递归还需要终止条件和规模递减。',
                explanation='分别核对函数调用机制与递归终止条件，不以表述长度判分。',
                group='functions-recursion', source='教师原创',
                rubric_dimensions=[dict(name='调用机制', maximum=5, skills=['functions']),
                                   dict(name='递归终止', maximum=5, skills=['recursion']),
                                   dict(name='表达清晰', maximum=2, skills=[])])


def test_subjective_bank_roundtrip_review_and_assessment_isolation(clients):
    teacher, admin = clients['teacher'], clients['admin']
    result = teacher.post('/api/v1/question-bank', json=payload())
    assert result.status_code == 200, result.text
    id = result.json()['id']
    record = next(r for r in teacher.get('/api/v1/question-bank').json() if r['id'] == id)
    assert record['content']['additional_skills'] == ['recursion']
    assert record['content']['rubric_dimensions'] == payload()['rubric_dimensions']
    assert clients['student'].get('/api/v1/question-bank').status_code == 403
    for actor, action in [(teacher, 'submit'), (admin, 'approve'), (admin, 'publish')]:
        response = actor.post(f'/api/v1/question-bank/{id}/review', json=dict(action=action, comment='核对参考答案和维度覆盖后通过'))
        assert response.status_code == 200, response.text
    assert any(r['id'] == id for r in teacher.get('/api/v1/question-bank/pickable').json())
    from test_stage3 import setup, begin
    _, _, _, url = setup(clients)
    session = begin(clients['student'], url)
    assert all(q.get('kind') != 'subjective' and q['id'] != id for q in session['questions'])
    assert teacher.put(f'/api/v1/question-bank/{id}', json=payload()).status_code == 409
    version = teacher.post(f'/api/v1/question-bank/{id}/versions').json()['id']
    with transaction() as db:
        draft = one(db, 'SELECT * FROM bank_versions WHERE id=:i', i=version)
        assert draft['status'] == 'draft' and draft['version'] == 2


def test_subjective_scope_and_dimensions_reject_invalid_mapping(clients):
    teacher = clients['teacher']
    changes = [dict(additional_skills=['functions']),
               dict(additional_skills=['missing-skill']),
               dict(rubric_dimensions=[]),
               dict(rubric_dimensions=[dict(name='内容', maximum=5, skills=['functions'])]),
               dict(rubric_dimensions=[dict(name='内容', maximum=5, skills=['functions', 'recursion', 'stack'])]),
               dict(rubric_dimensions=[dict(name='内容', maximum=5, skills=['functions', 'recursion', 'recursion'])]),
               dict(kind='single', options=['是', '否'], answer='0'),
               dict(answer=' ' * 8)]
    for change in changes:
        result = teacher.post('/api/v1/question-bank', json={**payload(), **change})
        assert result.status_code == 422, (change, result.text)
