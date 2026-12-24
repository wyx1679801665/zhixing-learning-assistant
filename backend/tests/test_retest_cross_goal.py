import pytest
from app.core.db import transaction,insert,one,run,dump
from app.services.cloud_questions import _validate

P='/api/v1'

def setup_goal(ident,student,theme):
    with transaction() as db:
        insert(db,'goals',id=ident,student_id=student,title=theme,skills=dump([ident+'-target']),weekly_minutes=60,due_date='2027-01-01',created_at='2026-12-03')
        insert(db,'attempts',id=ident+'-attempt',student_id=student,answers='{}',feedback='[]',status='scored',minutes=1,score=0,created_at='2026-12-03')
        insert(db,'diagnoses',id=ident+'-initial',goal_id=ident,student_id=student,questions='[]',goal_version=1,bank_version='curated-v1',attempt_id=ident+'-attempt',created_at='2026-12-03')

def configure(monkeypatch,theme,calls):
    def graph(db,goal_id):
        return [{'id':goal_id+'-before','name':theme+'基础','prerequisites':[]},
                {'id':goal_id+'-target','name':theme+'应用','prerequisites':[goal_id+'-before']}],'test'
    def generate(skills,**kwargs):
        calls.extend(s['id'] for s in skills)
        return [_validate([{'prompt':theme+'具体场景'+s['id'],'options':['甲','乙','丙','丁'],'answer':0,'explanation':'按给定条件选择甲'}],s['id'],1)[0] for s in skills]
    monkeypatch.setattr('app.services.goal_retest.graph_snapshot',graph)
    monkeypatch.setattr('app.services.goal_retest.question_bank',lambda *a:([],'test'))
    monkeypatch.setattr('app.services.cloud_questions.generate_for_skills',generate)

@pytest.mark.parametrize('theme',['数据库事务','网络协议','图形变换','数据分析','智能体开发'])
def test_cross_account_and_topic_isolation(clients,monkeypatch,theme):
    calls=[];configure(monkeypatch,theme,calls)
    setup_goal('first','student',theme);setup_goal('second','student2',theme)
    assert clients['student2'].post(P+'/goals/first/diagnoses/retest',json={'cloud_consent':True}).status_code in (403,404)
    assert clients['teacher'].post(P+'/goals/first/diagnoses/retest',json={'cloud_consent':True}).status_code==403
    assert not calls
    ids=[]
    for student,goal in [('student','first'),('student2','second')]:
        assert clients[student].post(P+'/goals/'+goal+'/diagnoses/retest').status_code==409
        r=clients[student].post(P+'/goals/'+goal+'/diagnoses/retest',json={'cloud_consent':True})
        assert r.status_code==201,r.text
        ids.append(r.json()['id'])
        with transaction() as db:
            paper=one(db,'SELECT * FROM diagnoses WHERE id=:i',i=r.json()['id'])
            import json
            assert {q['skill'] for q in json.loads(paper['questions'])}=={goal+'-before',goal+'-target'}
            assert paper['student_id']==student
        assert clients[student].post(P+'/goals/'+goal+'/diagnoses/retest').json()['id']==r.json()['id']
    assert ids[0]!=ids[1] and len(calls)==4

def test_cache_recovers_only_missing_skill_and_goal_change_blocks_save(clients,monkeypatch):
    calls=[];configure(monkeypatch,'软件测试',calls);setup_goal('cache','student','软件测试')
    original=__import__('app.services.cloud_questions',fromlist=['generate_for_skills']).generate_for_skills
    def partial(skills,**kwargs):
        if skills[0]['id'].endswith('target'):return []
        return original(skills,**kwargs)
    monkeypatch.setattr('app.services.cloud_questions.generate_for_skills',partial)
    assert clients['student'].post(P+'/goals/cache/diagnoses/retest',json={'cloud_consent':True}).status_code==503
    calls.clear();monkeypatch.setattr('app.services.cloud_questions.generate_for_skills',original)
    assert clients['student'].post(P+'/goals/cache/diagnoses/retest',json={'cloud_consent':True}).status_code==201
    assert calls==['cache-target']

def test_goal_version_change_during_generation_prevents_stale_paper(clients,monkeypatch):
    calls=[];configure(monkeypatch,'课程设计',calls);setup_goal('changed','student','课程设计')
    original=__import__('app.services.cloud_questions',fromlist=['generate_for_skills']).generate_for_skills
    def generate(skills,**kwargs):
        with transaction() as db:run(db,'UPDATE goals SET version=2 WHERE id="changed"')
        return original(skills,**kwargs)
    monkeypatch.setattr('app.services.cloud_questions.generate_for_skills',generate)
    r=clients['student'].post(P+'/goals/changed/diagnoses/retest',json={'cloud_consent':True})
    assert r.status_code==409,r.text
    with transaction() as db:assert one(db,'SELECT count(*) n FROM diagnoses WHERE goal_id="changed"')['n']==1

def test_bound_course_uses_extended_prerequisite_scope(clients,monkeypatch):
    calls=[];configure(monkeypatch,'课程学习',calls);setup_goal('course','student','课程学习')
    monkeypatch.setattr('app.services.goal_retest.binding',lambda *a:{'course_id':'catalog','mappings':'[]'})
    monkeypatch.setattr('app.services.goal_retest.course_bank',lambda *a:[])
    def extend(db,course,mappings,graph):
        return [{**node,'prerequisites':node['prerequisites']+(['extra'] if node['id']=='course-target' else [])} for node in graph]+[{'id':'extra','name':'跨章节先修','prerequisites':[]}]
    monkeypatch.setattr('app.services.curriculum_structure.extend_graph',extend)
    r=clients['student'].post(P+'/goals/course/diagnoses/retest',json={'cloud_consent':True})
    assert r.status_code==201,r.text
    assert set(calls)=={'course-target','course-before','extra'}


def test_more_than_twenty_skills_are_not_silently_truncated(clients,monkeypatch):
    calls=[];configure(monkeypatch,'综合工程',calls);setup_goal('large','student','综合工程')
    graph=[{'id':'large-target','name':'综合应用','prerequisites':['node-'+str(i) for i in range(21)]}]+[
        {'id':'node-'+str(i),'name':'基础'+str(i),'prerequisites':[]} for i in range(21)]
    monkeypatch.setattr('app.services.goal_retest.graph_snapshot',lambda *a:(graph,'test'))
    r=clients['student'].post(P+'/goals/large/diagnoses/retest',json={'cloud_consent':True})
    assert r.status_code==201,r.text
    assert len(calls)==22 and set(calls)=={n['id'] for n in graph}


def test_same_student_other_goal_exposure_is_excluded(clients,monkeypatch):
    calls=[];configure(monkeypatch,'网络安全',calls);setup_goal('fresh','student','网络安全')
    from app.services.assessment_sessions import expose
    with transaction() as db:
        expose(db,'student',[{'id':'external','skill':'unrelated','prompt':'另一个目标已展示的问题'}])
    bank=[{'id':'bank','skill':'fresh-target','prompt':'另一个目标已展示的问题','options':['甲','乙','丙','丁'],'answer':'0'}]
    monkeypatch.setattr('app.services.goal_retest.question_bank',lambda *a:(bank,'test'))
    r=clients['student'].post(P+'/goals/fresh/diagnoses/retest',json={'cloud_consent':True})
    assert r.status_code==201,r.text
    assert 'fresh-target' in calls
    with transaction() as db:
        import json
        q=json.loads(one(db,'SELECT questions FROM diagnoses WHERE id=:i',i=r.json()['id'])['questions'])
        assert all(x['prompt']!='另一个目标已展示的问题' for x in q)


def test_binding_change_during_generation_blocks_save(clients,monkeypatch):
    calls=[];configure(monkeypatch,'数据库',calls);setup_goal('binding','student','数据库')
    checks=[]
    def binding(*args):
        checks.append(True)
        return None if len(checks)==1 else {'course_id':'new-course','mappings':'[]'}
    monkeypatch.setattr('app.services.goal_retest.binding',binding)
    r=clients['student'].post(P+'/goals/binding/diagnoses/retest',json={'cloud_consent':True})
    assert r.status_code==409,r.text
    with transaction() as db:assert one(db,'SELECT count(*) n FROM diagnoses WHERE goal_id="binding"')['n']==1
