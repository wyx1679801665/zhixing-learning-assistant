from datetime import date,timedelta
import pytest
from app.core.db import transaction,insert,one,now
from app.services import goal_interpretation as svc
from test_route_contrasts import seed_route_fixture,CPP

@pytest.mark.parametrize('account,kind',[('student','course'),('student2','project')])
def test_interpreted_goal_requires_submitted_current_diagnosis(clients,monkeypatch,account,kind):
    seed_route_fixture()
    with transaction() as db:
        insert(db,'model_configs',id='flow-model',model='synthetic',endpoint='https://example.invalid',secret_env='NO_REAL_KEY',created_at=now())
    def model(agent,body):
        chosen=next(s['id'] for s in body['catalog'] if s['name']=='C++类型与引用')
        return {'goal_type':kind,'scope_kind':'catalog','skill_ids':[chosen],
                'summary':'学习C++类型与引用基础。','milestones':['解释引用并完成示例'],
                'uncovered_capabilities':[],'clarifications':[], 'due_date':None,'weekly_minutes':None,'preference':'text'},'flow-model'
    monkeypatch.setattr(svc.project,'model_call',model)
    monkeypatch.setattr(svc,'prepare_learning_materials',lambda *args:{})
    s=clients[account]
    proposal=s.post('/api/v1/goals/interpret',json={'text':'学习C++类型与引用','cloud_consent':True})
    assert proposal.status_code==200,proposal.text
    assert proposal.json()['skill_ids']==[CPP]
    created=s.post('/api/v1/goals/from-interpretation',json={'proposal_id':proposal.json()['proposal_id'],
        'due_date':str(date.today()+timedelta(days=30)),'weekly_minutes':300,'preference':'text'})
    assert created.status_code==201,created.text
    gid=created.json()['id']
    for engine in ('local','cloud'):
        blocked=s.post(f'/api/v1/goals/{gid}/planning-runs?engine={engine}',headers={'Idempotency-Key':'before-'+engine})
        assert blocked.status_code==409 and blocked.json()['code']=='DIAGNOSIS_REQUIRED',blocked.text
    paper=s.post(f'/api/v1/goals/{gid}/diagnoses')
    assert paper.status_code==201,paper.text
    did=paper.json()['id']
    assert s.post(f'/api/v1/goals/{gid}/planning-runs',headers={'Idempotency-Key':'paper-only'}).json()['code']=='DIAGNOSIS_REQUIRED'
    answers={q['id']:'0' for q in paper.json()['questions']}
    submitted=s.post(f'/api/v1/diagnoses/{did}/submit',json={'answers':answers})
    assert submitted.status_code==200,submitted.text
    accepted=s.post(f'/api/v1/goals/{gid}/planning-runs',headers={'Idempotency-Key':'after-submit'})
    assert accepted.status_code==202,accepted.text
    record=s.get('/api/v1/runs/'+accepted.json()['run_id']).json()
    assert record['status']=='succeeded',record
    path=s.get('/api/v1/paths/'+record['result_id']).json()
    assert path['goal_id']==gid
    assert path['status']!='active'
    validation=path['validation']
    assert validation['is_valid'] and all(rule['passed'] for rule in validation['rules'])
    tasks=validation['execution']
    assert tasks and {item['skill_id'].removeprefix('catalog:') for item in tasks}=={CPP}
    assert all(item['instructions'].strip() and item['minutes']>0 for item in tasks)
    from collections import Counter
    days=Counter();weeks=Counter()
    for row in validation['schedule']:
        day=date.fromisoformat(row['date'])
        assert day<=date.today()+timedelta(days=30)
        days[day]+=row['minutes'];weeks[day.isocalendar()[:2]]+=row['minutes']
    assert sum(days.values())==sum(item['minutes'] for item in tasks)>0
    assert max(days.values())<=120 and max(weeks.values())<=300
    other=clients['student2' if account=='student' else 'student']
    assert other.get('/api/v1/paths/'+path['id']).status_code==404
    assert s.post('/api/v1/paths/'+path['id']+'/accept').status_code==200
