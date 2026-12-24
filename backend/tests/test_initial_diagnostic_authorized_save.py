import pytest
from fastapi import HTTPException
from app.core.db import transaction,insert,one,dump


@pytest.mark.parametrize('changed',[False,True])
def test_authorized_source_is_rechecked_before_paper_save(clients,monkeypatch,changed):
    with transaction() as db:
        insert(db,'goals',id='authorized-save',student_id='student',title='模块设计',skills=dump(['design']),weekly_minutes=60,due_date='2027-01-01',created_at='2026-12-08')
    monkeypatch.setattr('app.api.goals.graph_snapshot',lambda *a:([{'id':'design','name':'模块设计','prerequisites':[]}],'fixture'))
    monkeypatch.setattr('app.api.goals.question_bank',lambda *a:([],'fixture'))
    source={'resource_id':'r','resource_version_id':'v','excerpt':'private-source-body'}
    monkeypatch.setattr('app.services.diagnostic_materials.candidates',lambda *a:{'design':[source]})
    def generate(nodes,report,local_sources):
        assert local_sources=={'design':[source]}
        return [{'id':'q','skill':'design','prompt':'接口契约的作用是什么？','options':['约定交互','签到','报名','采购'],
            'answer':'0','explanation':'约定模块之间的交互。','source':{'kind':'authorized_material','resource_id':'r','resource_version_id':'v'},'_authorized_evidence':source}]
    monkeypatch.setattr('app.services.public_diagnostic.fill_missing',generate)
    checks=[]
    def validate(db,user,evidence):
        checks.append(evidence)
        if changed:raise HTTPException(409,{'code':'DIAGNOSTIC_SOURCE_CHANGED','message':'资料已变化'})
    monkeypatch.setattr('app.services.diagnostic_materials.validate',validate)
    def persist(db,user,goal,questions):assert questions==[]
    monkeypatch.setattr('app.services.content_gap_filler.persist_generated',persist)
    response=clients['student'].post('/api/v1/goals/authorized-save/diagnoses')
    assert response.status_code==(409 if changed else 201),response.text
    assert checks==[source]
    assert 'private-source-body' not in response.text
    with transaction() as db:
        count=one(db,"SELECT count(*) n FROM diagnoses WHERE goal_id='authorized-save'")['n']
        assert count==(0 if changed else 1)
        if not changed:
            paper=one(db,"SELECT questions FROM diagnoses WHERE goal_id='authorized-save'")['questions']
            assert '_authorized_evidence' not in paper and 'private-source-body' not in paper
