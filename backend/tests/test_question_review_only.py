import pytest
from app.core.db import transaction,one
from test_chapter_structure import seed,A,P


@pytest.mark.parametrize('state',['passed','failed','unavailable'])
def test_review_only_never_publishes_and_checks_permissions(clients,monkeypatch,state):
    seed();admin=clients['admin']
    response=admin.post(P+'/learning/questions',json={'course_id':A,'skill_id':'s1','prompt':'测试内容的正确选择是什么？','options':['正确','错误'],'answer':0,'explanation':'这是测试依据','source':'隔离原创测试','phase':'practice'})
    assert response.status_code==201,response.text
    ident=response.json()['id']
    review={'status':state,'issues':['题目须复核'] if state=='failed' else []}
    monkeypatch.setattr('app.services.curriculum_governance.review_question_content',lambda *a:review)
    url=P+'/learning/questions/'+ident
    assert clients['student'].post(url+'/review-content').status_code==403
    assert clients['teacher'].post(url+'/review-content').status_code==403
    result=admin.post(url+'/review-content')
    assert result.status_code==200,result.text
    assert result.json()['published'] is False and result.json()['teaching_validation']['status']==state
    with transaction() as db:assert one(db,'SELECT status FROM learning_question_versions WHERE id=:i',i=ident)['status']=='draft'
    result=admin.post(url+'/publish',json={})
    assert result.status_code=={'passed':200,'failed':422,'unavailable':503}[state],result.text
    with transaction() as db:assert one(db,'SELECT status FROM learning_question_versions WHERE id=:i',i=ident)['status']==('published' if state=='passed' else 'draft')


def test_changed_draft_discards_outdated_review(clients,monkeypatch):
    from app.core.db import run
    seed();admin=clients['admin']
    response=admin.post(P+'/learning/questions',json={'course_id':A,'skill_id':'s1','prompt':'原题的正确选择是什么？','options':['甲','乙'],'answer':0,'explanation':'原题的测试依据','source':'隔离原创测试','phase':'practice'})
    ident=response.json()['id']
    def changed(*args):
        with transaction() as db:run(db,"UPDATE learning_question_versions SET status='disabled' WHERE id=:i",i=ident)
        return {'status':'passed','issues':[]}
    monkeypatch.setattr('app.services.curriculum_governance.review_question_content',changed)
    response=admin.post(P+'/learning/questions/'+ident+'/review-content')
    assert response.status_code==409 and response.json()['code']=='QUESTION_REVISION_CHANGED'
    with transaction() as db:
        assert one(db,'SELECT status FROM learning_question_versions WHERE id=:i',i=ident)['status']=='disabled'
        assert one(db,"SELECT count(*) n FROM curriculum_validation_events WHERE method='automatic_teaching_v1'")['n']==0
