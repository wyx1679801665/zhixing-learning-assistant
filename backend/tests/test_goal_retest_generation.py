from app.core.db import transaction,one,rows,run,dump
from app.services.cloud_questions import _validate
from test_platform import classroom,resource,goal

P='/api/v1'

def test_retest_generates_full_fresh_coverage_and_preserves_open_paper(clients,monkeypatch):
    cid,_=classroom(clients);resource(clients,cid);gid=goal(clients,cid);s=clients['student']
    from app.services.assessment_sessions import recover_history,expose
    from app.services.topic_bank import question_bank
    with transaction() as db:
        bank,_=question_bank(db,'retest')
        expose(db,'student',bank)
        original=one(db,'SELECT count(*) n FROM diagnoses WHERE goal_id=:g',g=gid)['n']
    calls=[]
    def generate(skills,**kwargs):
        calls.extend(skills)
        return [q for skill in skills for q in _validate([{'prompt':'新场景理解题 '+skill['name'],'options':['甲','乙','丙','丁'],'answer':0,'explanation':'结合条件选择甲。'}],skill['id'],1)]
    monkeypatch.setattr('app.services.cloud_questions.generate_for_skills',generate)
    assert s.post(P+f'/goals/{gid}/diagnoses/retest').status_code==409
    r=s.post(P+f'/goals/{gid}/diagnoses/retest',json={'cloud_consent':True})
    assert r.status_code==201,r.text
    assert calls
    did=r.json()['id']
    assert s.post(P+f'/goals/{gid}/diagnoses/retest',json={'cloud_consent':True}).json()['id']==did
    paper=s.get(P+'/diagnoses/'+did).json()
    assert all('answer' not in q for q in paper['questions'])
    with transaction() as db:
        assert one(db,'SELECT count(*) n FROM diagnoses WHERE goal_id=:g',g=gid)['n']==original+1

def test_incomplete_model_generation_does_not_create_paper(clients,monkeypatch):
    cid,_=classroom(clients);resource(clients,cid);gid=goal(clients,cid)
    from app.services.assessment_sessions import expose
    from app.services.topic_bank import question_bank
    with transaction() as db:
        bank,_=question_bank(db,'retest');expose(db,'student',bank)
        before=one(db,'SELECT count(*) n FROM diagnoses WHERE goal_id=:g',g=gid)['n']
    monkeypatch.setattr('app.services.cloud_questions.generate_for_skills',lambda *a,**k:[])
    r=clients['student'].post(P+f'/goals/{gid}/diagnoses/retest',json={'cloud_consent':True})
    assert r.status_code==503,r.text
    with transaction() as db:assert one(db,'SELECT count(*) n FROM diagnoses WHERE goal_id=:g',g=gid)['n']==before
