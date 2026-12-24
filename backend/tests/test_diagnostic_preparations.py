from app.core.db import transaction,insert,dump,one,run
from app.services.diagnostic_preparation import drain_once
from fastapi import HTTPException

def goal():
    with transaction() as db:
        insert(db,'goals',id='prep-goal',student_id='student',title='诊断准备',skills=dump(['skill']),weekly_minutes=60,due_date='2027-01-01',created_at='2026-12-08')

def test_start_is_idempotent_and_owner_only(clients):
    goal()
    url='/api/v1/goals/prep-goal/diagnostic-preparations'
    first=clients['student'].post(url)
    assert first.status_code==202,first.text
    ident=first.json()['id']
    assert clients['student'].post(url).json()['id']==ident
    assert clients['student2'].get('/api/v1/diagnostic-preparations/'+ident).status_code==404
    assert clients['teacher'].post(url).status_code==403

def test_worker_keeps_recoverable_gap_without_grading(clients,monkeypatch):
    goal()
    ident=clients['student'].post('/api/v1/goals/prep-goal/diagnostic-preparations').json()['id']
    def blocked(*a):raise HTTPException(409,{'code':'DIAGNOSTIC_COVERAGE_GAP','message':'尚缺教学正文'})
    monkeypatch.setattr('app.api.goals.diagnose',blocked)
    drain_once()
    result=clients['student'].get('/api/v1/diagnostic-preparations/'+ident).json()
    assert result['status']=='blocked' and result['error_code']=='DIAGNOSTIC_COVERAGE_GAP'
    with transaction() as db:assert one(db,'SELECT count(*) n FROM attempts')['n']==0

def test_worker_does_not_use_outdated_goal(clients,monkeypatch):
    goal()
    ident=clients['student'].post('/api/v1/goals/prep-goal/diagnostic-preparations').json()['id']
    with transaction() as db:run(db,"UPDATE goals SET version=version+1 WHERE id='prep-goal'")
    def forbidden(*a):raise AssertionError('Outdated goal must not generate')
    monkeypatch.setattr('app.api.goals.diagnose',forbidden)
    drain_once()
    assert clients['student'].get('/api/v1/diagnostic-preparations/'+ident).json()['status']=='invalidated'

def test_completed_job_cannot_open_old_goal_version(clients,monkeypatch):
    goal()
    ident=clients['student'].post('/api/v1/goals/prep-goal/diagnostic-preparations').json()['id']
    monkeypatch.setattr('app.api.goals.diagnose',lambda *a:{'id':'prepared-paper'})
    drain_once()
    assert clients['student'].get('/api/v1/diagnostic-preparations/'+ident).json()['status']=='ready'
    with transaction() as db:run(db,"UPDATE goals SET version=version+1 WHERE id='prep-goal'")
    result=clients['student'].get('/api/v1/diagnostic-preparations/'+ident).json()
    assert result['status']=='invalidated' and result['diagnosis_id'] is None
