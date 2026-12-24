import json
import pytest
from app.core.db import transaction,insert,one,rows,dump,DATA
from app.services import supplement_package as service

P='/api/v1/admin/goal-supplement-units/root/package'


def content(name,prerequisites=None):
    return {'addressed_capability':name,'course':'示例工程课程','chapter':'工程章节','knowledge':name,
            'prerequisites':prerequisites or [],'body':('这是用于理解任务的基础知识。学习者应根据条件分析结果，记录推理过程，并核对限制与适用范围。'*10),
            'questions':[{'phase':p,'prompt':p+' '+name+'的正确学习方法是什么？','options':['分析条件并验证结果','忽略条件猜测结果'],
                          'answer':0,'explanation':'应分析条件并验证结果。'} for p in ('diagnostic','practice','retest')]}


def seed():
    with transaction() as db:
        insert(db,'project_goal_proposals',id='proposal',student_id='student',description='工程学习',mode='unified',analysis='{}',created_at='2026-12-03')
        insert(db,'goal_supplement_units',id='root',proposal_id='proposal',student_id='student',ordinal=0,
               payload=dump(content('目标能力',['基础能力'])),status='approved',reviewer_id='admin',review_comment='已审核',created_at='2026-12-03')


def generate(clients,monkeypatch):
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *a:({'unit':content('基础能力')},'test'))
    r=clients['admin'].post(P+'/prerequisites/0/generate')
    assert r.status_code==200,r.text
    return r.json()


def approve(clients,data):
    child=data['plan']['prerequisites'][0]['unit_id']
    r=clients['admin'].post('/api/v1/admin/goal-supplement-units/'+child+'/review',json={'approved':True,'comment':'核对正文、三类题与依赖'})
    assert r.status_code==200,r.text
    return clients['admin'].post(P).json()


def test_package_complete_workflow_and_idempotence(clients,monkeypatch):
    seed()
    assert clients['student'].post(P).status_code==403
    first=clients['admin'].post(P).json()
    assert first==clients['admin'].post(P).json()
    assert first['issues']
    assert clients['admin'].post(P+'/publish',json={'version':first['version'],'confirmed':True}).status_code==409
    generated=generate(clients,monkeypatch)
    assert clients['admin'].post(P+'/prerequisites/0/generate').status_code==409
    child=generated['plan']['prerequisites'][0]['unit_id']
    assert len(clients['admin'].get('/api/v1/admin/goal-supplement-units').json())==1
    approved=approve(clients,generated)
    assert not approved['issues']
    assert clients['admin'].post('/api/v1/admin/goal-supplement-units/'+child+'/package').status_code==409
    assert clients['admin'].post('/api/v1/admin/goal-supplement-units/'+child+'/publish',json={'confirmed':True}).status_code==409
    result=clients['admin'].post(P+'/publish',json={'version':approved['version'],'confirmed':True})
    assert result.status_code==200,result.text
    with transaction() as db:
        assert one(db,'SELECT count(*) n FROM goal_supplement_publications')['n']==2
        assert one(db,'SELECT count(*) n FROM learning_question_versions')['n']==6
        assert one(db,"SELECT count(*) n FROM curriculum_catalog_courses WHERE id='supplement-course-root'")['n']==1
        assert one(db,"SELECT before_id FROM curriculum_skill_prerequisites WHERE after_id='supplement-skill-root'")['before_id']=='supplement-skill-'+child
    assert clients['admin'].post(P+'/publish',json={'version':approved['version'],'confirmed':True}).status_code==409


def test_failure_retry_edit_and_dependency_gate(clients,monkeypatch):
    seed();first=clients['admin'].post(P).json()
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *a:({'unit':{}},'test'))
    assert clients['admin'].post(P+'/prerequisites/0/generate').status_code==503
    failed=clients['admin'].post(P).json()
    assert failed['plan']['prerequisites'][0]['state']=='failed'
    assert failed['plan']['prerequisites'][0]['unit_id']==first['plan']['prerequisites'][0]['unit_id']
    generated=generate(clients,monkeypatch);approved=approve(clients,generated)
    edited=clients['admin'].patch(P+'/prerequisites/0',json={'version':approved['version'],'payload':content('基础能力',['更早基础'])})
    assert edited.status_code==200,edited.text
    assert edited.json()['plan']['prerequisites'][0]['draft']['status']=='pending_review'
    reviewed=approve(clients,edited.json())
    assert any('更早' in x for x in reviewed['issues'])
    assert clients['admin'].post(P+'/publish',json={'version':reviewed['version'],'confirmed':True}).status_code==409


def test_atomic_rollback_removes_prerequisite_rows_and_files(clients,monkeypatch):
    seed();clients['admin'].post(P)
    data=approve(clients,generate(clients,monkeypatch))
    original=service.supplement._publish_impl
    before={p.name for p in (DATA/'files').iterdir()}
    def broken(ident,*args,**kwargs):
        if ident=='root':raise ValueError('模拟主单元发布失败')
        return original(ident,*args,**kwargs)
    monkeypatch.setattr(service.supplement,'_publish_impl',broken)
    with pytest.raises(ValueError):service.publish('root',{'id':'admin'},{'version':data['version'],'confirmed':True})
    with transaction() as db:
        assert one(db,'SELECT count(*) n FROM goal_supplement_publications')['n']==0
        assert one(db,"SELECT count(*) n FROM curriculum_catalog_courses WHERE id='supplement-course-root'")['n']==0
        assert one(db,'SELECT count(*) n FROM learning_question_versions')['n']==0
    assert {p.name for p in (DATA/'files').iterdir()}==before


def test_mapping_scope_and_version_checks(clients,monkeypatch):
    seed();first=clients['admin'].post(P).json()
    assert clients['admin'].patch(P,json={'version':first['version'],'course_id':'missing'}).status_code==422
    assert clients['admin'].patch(P,json={'version':first['version'],'prerequisites':['missing']}).status_code==422
    generated=generate(clients,monkeypatch)
    changed=clients['admin'].patch(P,json={'version':generated['version'],'course_id':None})
    assert changed.status_code==200,changed.text
    assert changed.json()['plan']['prerequisites'][0]['unit_id']==generated['plan']['prerequisites'][0]['unit_id']
    assert changed.json()['plan']['prerequisites'][0]['draft']['payload']==generated['plan']['prerequisites'][0]['draft']['payload']
    assert clients['admin'].patch(P,json={'version':first['version'],'course_id':None}).status_code==409


def test_existing_prerequisite_missing_content_can_be_completed(clients,monkeypatch):
    seed()
    with transaction() as db:
        insert(db,'curriculum_catalog_courses',id='course',name='示例工程课程',category='测试',elective=1,assessment_mode='single_choice',status='published',source_basis='测试')
        insert(db,'curriculum_catalog_skills',id='existing',course_id='course',name='基础能力',status='project_technical_checked')
    initial=clients['admin'].post(P).json()
    assert initial['plan']['course_id']=='course'
    assert initial['plan']['prerequisites'][0]['skill_id']=='existing'
    assert initial['plan']['prerequisites'][0]['needs_content'] is True
    data=approve(clients,generate(clients,monkeypatch))
    result=clients['admin'].post(P+'/publish',json={'version':data['version'],'confirmed':True})
    assert result.status_code==200,result.text
    with transaction() as db:
        assert one(db,"SELECT count(*) n FROM curriculum_catalog_skills WHERE name='基础能力'")['n']==1
        assert service.ready_existing(db,'course','existing')


def test_stale_content_review_is_rejected(clients,monkeypatch):
    seed();clients['admin'].post(P)
    generated=generate(clients,monkeypatch);p=generated['plan']['prerequisites'][0]
    changed=content('基础能力');changed['body']+='补充边界说明。'
    assert clients['admin'].patch(P+'/prerequisites/0',json={'version':generated['version'],'payload':changed}).status_code==200
    assert clients['admin'].post('/api/v1/admin/goal-supplement-units/'+p['unit_id']+'/review',json={'approved':True,'comment':'审核','expected_payload':p['draft']['payload']}).status_code==409


def test_ambiguous_names_require_explicit_selection(clients):
    seed()
    with transaction() as db:
        for i in ('a','b'):
            insert(db,'curriculum_catalog_courses',id=i,name='示例工程课程',category='测试',elective=1,assessment_mode='single_choice',status='published',source_basis='测试')
    first=clients['admin'].post(P).json()
    assert first['plan']['course_ambiguous'] is True
    chosen=clients['admin'].patch(P,json={'version':first['version'],'course_id':'a'}).json()
    assert chosen['plan']['course_id']=='a' and chosen['plan']['course_ambiguous'] is False


def test_cycle_is_reported_before_publication(clients):
    seed()
    with transaction() as db:
        insert(db,'curriculum_catalog_courses',id='course',name='示例工程课程',category='测试',elective=1,assessment_mode='single_choice',status='published',source_basis='测试')
        insert(db,'curriculum_catalog_skills',id='target',course_id='course',name='目标能力',status='project_technical_checked')
        insert(db,'curriculum_catalog_skills',id='before',course_id='course',name='基础能力',status='project_technical_checked')
        service.supplement._publish_prerequisites(db,'before',['target'],['目标能力'],'root')
    data=clients['admin'].post(P).json()
    assert any('循环' in issue for issue in data['issues'])
    assert clients['admin'].post(P+'/publish',json={'version':data['version'],'confirmed':True}).status_code==409


def test_model_mapping_recommendations_are_allowlisted_and_need_confirmation(clients,monkeypatch):
    seed();clients['admin'].post(P)
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *a:({'course_id':'invented','reason':'虚构候选'},'test'))
    assert clients['admin'].post(P+'/recommend').status_code==503
    with transaction() as db:
        insert(db,'curriculum_catalog_courses',id='candidate',name='相关工程课程',category='测试',elective=1,assessment_mode='single_choice',status='published',source_basis='测试')
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *a:({'course_id':'candidate','reason':'请管理员核对课程范围'},'test'))
    suggested=clients['admin'].post(P+'/recommend').json()
    assert suggested['plan']['course_id'] is None
    assert suggested['plan']['recommendation']['selection']['course_id']=='candidate'
    applied=clients['admin'].patch(P,json={'version':suggested['version'],**suggested['plan']['recommendation']['selection']}).json()
    assert applied['plan']['course_id']=='candidate'
    assert 'recommendation' not in applied['plan']
