from app.core.db import transaction,insert,dump
from app.services.diagnostic_candidate_cache import scope,save,load

NODE={'id':'skill','name':'接口契约'}
QUESTION={'id':'q','skill':'skill','prompt':'接口契约作用是什么？','options':['约定交互','签到','报名','采购'],
    'answer':'0','explanation':'明确模块交互。','_evidence':{'title':'正文','url':'https://example.org/lesson','excerpt':'接口契约明确模块之间交换的数据格式和调用约束。'}}

def setup():
    with transaction() as db:
        insert(db,'goals',id='cache-goal',student_id='student',title='接口',skills=dump(['skill']),weekly_minutes=60,due_date='2027-01-01',created_at='2026-12-08')

def test_candidate_is_private_versioned_and_revalidated(monkeypatch):
    setup()
    monkeypatch.setattr('app.services.web_evidence.fetch_page',lambda *a:{'body':QUESTION['_evidence']['excerpt']})
    calls=[]
    def review(*a):calls.append(1);return True,'passed'
    monkeypatch.setattr('app.services.diagnostic_alignment.review',review)
    goal={'id':'cache-goal','version':1}
    with scope(goal,{'id':'student'},'graph'):
        save(QUESTION)
        assert load([NODE])==[QUESTION]
    assert calls==[1]
    for g,u,v in [(goal,{'id':'student2'},'graph'),({'id':'cache-goal','version':2},{'id':'student'},'graph'),(goal,{'id':'student'},'new-graph')]:
        with scope(g,u,v):assert load([NODE])==[]
    assert load([NODE])==[]

def test_changed_source_cannot_reuse_checkpoint(monkeypatch):
    setup()
    monkeypatch.setattr('app.services.web_evidence.fetch_page',lambda *a:{'body':'不同的正文'})
    def forbidden(*a):raise AssertionError('Changed source must not reach model')
    monkeypatch.setattr('app.services.diagnostic_alignment.review',forbidden)
    with scope({'id':'cache-goal','version':1},{'id':'student'},'graph'):
        save(QUESTION)
        assert load([NODE])==[]
