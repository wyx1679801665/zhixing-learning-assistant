"""Failed prerequisite retests preserve learning state and remain recoverable."""
import pytest
from fastapi import HTTPException
from app.core.db import transaction,rows
from test_retest_cross_goal import setup_goal,configure,P


@pytest.mark.parametrize('failure',['unavailable','missing_material','empty'])
def test_failure_preserves_records_and_retry_recovers(clients,monkeypatch,failure):
    calls=[];configure(monkeypatch,'基础应用',calls)
    ident='retry-'+failure
    setup_goal(ident,'student','基础应用')
    from app.services.cloud_questions import generate_for_skills as working
    tables=['goals','diagnoses','attempts','observations','paths','checkins']
    def snapshot():
        with transaction() as db:return {t:rows(db,'SELECT * FROM '+t+' ORDER BY 1') for t in tables}
    before=snapshot()
    def unavailable(*args,**kwargs):
        if failure=='empty':return []
        raise HTTPException(503,{'code':'MODEL_UNAVAILABLE' if failure=='unavailable' else 'MATERIAL_MISSING','message':'隔离模拟不可用'})
    monkeypatch.setattr('app.services.cloud_questions.generate_for_skills',unavailable)
    student=clients['student'];url=P+'/goals/'+ident+'/diagnoses/retest'
    assert student.post(url).status_code==409
    assert calls==[]
    response=student.post(url,json={'cloud_consent':True})
    assert response.status_code==503,response.text
    assert response.json()['code']=='RETEST_GENERATION_INCOMPLETE'
    assert snapshot()==before
    monkeypatch.setattr('app.services.cloud_questions.generate_for_skills',working)
    response=student.post(url,json={'cloud_consent':True})
    assert response.status_code==201,response.text
    paper=student.get(P+'/diagnoses/'+response.json()['id']).json()
    assert {q['skill'] for q in paper['questions']}=={ident+'-before',ident+'-target'}
    assert all('answer' not in q for q in paper['questions'])
    after=snapshot()
    for table in tables:
        if table!='diagnoses':assert after[table]==before[table]

