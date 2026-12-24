"""Three goal contrasts against real draft catalogue identities, isolated database only."""
import json,os
from pathlib import Path
from datetime import date,timedelta
import pytest
from app.core.db import transaction,run
from test_platform import P

ROOT=Path(__file__).resolve().parents[2]
def data(name):
    return json.loads((ROOT/'docs/curriculum'/name).read_text(encoding='utf-8-sig'))

CPP='public-C06-K001'
GEO='public-C28-K001'
MOVE='public-C28-K002'

def seed_route_fixture():
    bank=data('original-foundations-bank.json')['questions']
    # Include distractors from both courses, not just expected answers.
    qs=[q for q in bank if q['course_id'] in ('public-C06','public-C28') and q['phase']=='diagnostic']
    ids={q['skill_id'] for q in qs}
    with transaction() as db:
        for course,name in {(q['course_id'],q['course_name']) for q in qs}:
            run(db,"INSERT INTO curriculum_catalog_courses VALUES (:c,:n,1,'test',0,'quiz','published','fixture')",c=course,n=name)
        for q in qs:
            params=dict(k=q['skill_id'],c=q['course_id'],n=q['skill_name'])
            run(db,"INSERT INTO curriculum_catalog_skills VALUES (:k,:c,:n,'approved')",**params)
            run(db,"INSERT INTO learning_questions VALUES (:k,:c,'teacher','now')",**params)
            run(db,"INSERT INTO learning_question_versions(id,question_id,course_id,skill_id,version,phase,prompt,options,answer,explanation,source,status,created_at) VALUES (:k,:k,:c,:k,1,'diagnostic',:p,:o,:a,:e,'fixture','published','now')",**params,p=q['prompt'],o=json.dumps(q['options']),a=q['answer'],e=q['explanation'])
        run(db,"INSERT INTO curriculum_relation_versions VALUES ('rel','hash','fixture',0,1,'now')")
        for edge in data('curriculum-relations.json')['skill_edges']:
            if edge['kind']=='required' and {edge['before_id'],edge['after_id']}<=ids:
                run(db,"INSERT INTO curriculum_skill_prerequisites VALUES ('rel',:b,:a,'required','fixture')",b=edge['before_id'],a=edge['after_id'])

@pytest.mark.parametrize('text,targets,expected',[
    ('用 C++ 编写二维点平移函数，解释平移前后坐标如何变化',[CPP,MOVE],{CPP,GEO,MOVE}),
    ('只解释二维点的平移原理，不涉及编程',[MOVE],{GEO,MOVE}),
    ('只学习 C++ 引用的基本语义',[CPP],{CPP})])
def test_route_contrast(clients,monkeypatch,text,targets,expected):
    seed_route_fixture()
    from app.core.db import insert,now
    with transaction() as db:
        insert(db,'model_configs',id='contrast-model',model='synthetic',endpoint='https://example.invalid',secret_env='NO_REAL_KEY',created_at=now())
    def advisor(agent,payload):
        # Select request-local aliases by server-owned catalogue names.
        from app.services.engineering_goals import catalog
        with transaction() as db: names={row['id']:row['name'] for row in catalog(db)}
        selected=[row['id'] for row in payload['catalog'] if row['name'] in {names[k] for k in targets}]
        return {'goal_type':'project','scope_kind':'catalog','skill_ids':selected,
                'summary':'按目标选择必要基础内容。','milestones':['完成目标示例'],
                'uncovered_capabilities':[],'clarifications':[],'due_date':None,'weekly_minutes':None,'preference':'text'},'contrast-model'
    monkeypatch.setattr('app.services.engineering_goals.model_call',advisor)
    monkeypatch.setattr('app.services.goal_interpretation.prepare_learning_materials',lambda *args:{})
    s=clients['student'];r=s.post(P+'/goals/interpret',json={'text':text,'cloud_consent':True})
    assert r.status_code==200,r.text
    proposal=r.json()
    assert {n['id'] for n in proposal['skills']}==expected,proposal
    r=s.post(P+'/goals/from-interpretation',json={'proposal_id':proposal['proposal_id'],'due_date':str(date.today()+timedelta(days=30)),'weekly_minutes':90})
    assert r.status_code==201,r.text
    diag=s.post(P+'/goals/'+r.json()['id']+'/diagnoses')
    assert diag.status_code==201,diag.text
    assert {q['skill'].removeprefix('catalog:') for q in diag.json()['questions']}==expected
    paper=diag.json()
    submitted=s.post(P+'/diagnoses/'+paper['id']+'/submit',json={'answers':{q['id']:'0' for q in paper['questions']}})
    assert submitted.status_code==200,submitted.text
    queued=s.post(P+'/goals/'+r.json()['id']+'/planning-runs',headers={'Idempotency-Key':'contrast-path'})
    assert queued.status_code==202,queued.text
    record=s.get(P+'/runs/'+queued.json()['run_id']).json()
    assert record['status']=='succeeded',record
    path=s.get(P+'/paths/'+record['result_id']).json()
    tasks=path['validation']['execution']
    normalized=lambda ident:ident.removeprefix('catalog:')
    assert {normalized(t['skill_id']) for t in tasks}==expected
    position={normalized(t['skill_id']):i for i,t in enumerate(tasks)}
    for task in tasks:
        for prerequisite in task['prerequisites']:
            if normalized(prerequisite) in position:
                assert position[normalized(prerequisite)]<position[normalized(task['skill_id'])]
    if GEO in expected and MOVE in expected:
        geometry=next(t for t in tasks if normalized(t['skill_id'])==GEO)
        movement=next(t for t in tasks if normalized(t['skill_id'])==MOVE)
        assert max(d['date'] for d in geometry['dates'])<=min(d['date'] for d in movement['dates'])
