from app.core.db import transaction,one

BODY={'topic':{'id':'lifecycle','name':'软件生命周期'},'source':{'title':'隔离正文','excerpt':'需求阶段记录用户需要和验收条件，设计阶段记录架构和接口。'}}


def test_admin_preview_has_no_learning_writes(clients,monkeypatch):
    monkeypatch.setattr('app.services.diagnostic_alignment.review',lambda *a:(False,'SOURCE_NOT_RELEVANT'))
    with transaction() as db:before={t:one(db,'SELECT count(*) n FROM '+t)['n'] for t in ('diagnoses','attempts','observations','goals','paths')}
    r=clients['admin'].post('/api/v1/admin/diagnostics/alignment-preview',json=BODY)
    assert r.status_code==200
    assert r.json()['preview_only'] and not r.json()['accepted']
    assert not r.json()['paper_created'] and not r.json()['learning_evidence_written'] and not r.json()['published']
    with transaction() as db:assert before=={t:one(db,'SELECT count(*) n FROM '+t)['n'] for t in before}


def test_student_and_teacher_cannot_use_preview(clients,monkeypatch):
    def forbidden(*a):raise AssertionError('Unauthorized model call')
    monkeypatch.setattr('app.services.diagnostic_alignment.review',forbidden)
    for role in ('student','teacher'):
        assert clients[role].post('/api/v1/admin/diagnostics/alignment-preview',json=BODY).status_code==403


def test_invalid_answer_rejected_before_model(clients,monkeypatch):
    def forbidden(*a):raise AssertionError('Invalid input reached model')
    monkeypatch.setattr('app.services.diagnostic_alignment.review',forbidden)
    body={**BODY,'question':{'prompt':'测试','options':['甲','乙'],'answer':8,'explanation':'测试'}}
    assert clients['admin'].post('/api/v1/admin/diagnostics/alignment-preview',json=body).status_code==422
