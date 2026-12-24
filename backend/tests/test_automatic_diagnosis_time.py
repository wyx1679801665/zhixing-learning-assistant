from datetime import datetime,timedelta,timezone
from app.core.db import transaction,run
from test_platform import P,classroom,resource,QUESTIONS


def test_diagnosis_uses_server_elapsed_time_instead_of_submitted_minutes(clients):
    cid,_=classroom(clients)
    resource(clients,cid)
    student=clients['student']
    due=(datetime.now(timezone.utc)+timedelta(days=10)).date().isoformat()
    goal=student.post(P+'/goals',json={'title':'Python函数递归自动计时验收','weekly_minutes':300,
                                       'due_date':due,'class_id':cid}).json()
    created=student.post(P+f"/goals/{goal['id']}/diagnoses")
    assert created.status_code==201,created.text
    paper=created.json()
    for engine in ('local','cloud'):
        blocked=student.post(P+f"/goals/{goal['id']}/planning-runs?engine={engine}",
                             headers={'Idempotency-Key':'before-diagnosis-'+engine})
        assert blocked.status_code==409
        assert blocked.json()['code']=='DIAGNOSIS_REQUIRED'
    with transaction() as db:
        run(db,'UPDATE diagnoses SET created_at=:t WHERE id=:i',
            t=(datetime.now(timezone.utc)-timedelta(seconds=125)).isoformat(),i=paper['id'])
    correct={q['id']:q['options'][int(q['answer'])] for q in QUESTIONS}
    answers={q['id']:str(next(i for i,x in enumerate(q['options']) if x!=correct[q['id']])) for q in paper['questions']}
    submitted=student.post(P+f"/diagnoses/{paper['id']}/submit",json={'answers':answers,'minutes':1000})
    assert submitted.status_code==200,submitted.text
    assert submitted.json()['minutes']==3
    assert student.post(P+f"/diagnoses/{paper['id']}/submit",json={'answers':answers}).json()['minutes']==3
    ready=student.post(P+f"/goals/{goal['id']}/planning-runs",
                       headers={'Idempotency-Key':'after-diagnosis'})
    assert ready.status_code==202,ready.text
    run_record=student.get(P+'/runs/'+ready.json()['run_id']).json()
    assert run_record['status']=='succeeded',run_record
    with transaction() as db:
        run(db,'UPDATE diagnoses SET attempt_id=NULL WHERE id=:i',i=paper['id'])
    blocked_accept=student.post(P+'/paths/'+run_record['result_id']+'/accept')
    assert blocked_accept.status_code==409
    assert blocked_accept.json()['code']=='DIAGNOSIS_REQUIRED'
