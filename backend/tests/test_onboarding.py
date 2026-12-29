from app.api import onboarding as ob
from app.services.python_foundations import import_pack
from uuid import uuid4

P='/api/v1/admin/onboarding/'

def test_resources(clients,monkeypatch):
    a=clients['admin']
    for role in ('teacher','student'):
        assert clients[role].get(P+'status').status_code==403
    assert a.get(P+'status',headers={'X-Real-IP':'127.0.0.1'}).status_code==403
    def check():
        return a.get(P+'status').json()
    def body():
        return dict(scope='all',confirm=True,request_id=uuid4().hex,fingerprint=check()['fingerprint'])
    stale=body()
    import_pack()
    assert a.post(P+'start',json=stale).status_code==409
    s=check()
    assert (s['ready'],s['waiting'],s['issues'])==(84,2916,0)
    b=body()
    assert a.post(P+'start',json={**b,'confirm':False}).status_code==422
    with monkeypatch.context() as m:
        m.setattr(ob.backup,'create',lambda **kw:(_ for _ in ()).throw(OSError()))
        a.post(P+'start',json=b).raise_for_status()
    s=check()
    assert s['job']['state']=='failed' and s['existing']==0
    retry=dict(**body(),previous=s['job']['id'])
    a.post(P+'retry',json=retry).raise_for_status()
    s=check()
    assert s['job']['state']=='done',s
    assert s['published']==0 and s['drafts']==37 and s['existing']==3000
    assert s['linked']==s['guides']==s['videos']==380
    assert a.post(P+'retry',json=retry).json()['id']==s['job']['id']
    a.post(P+'start',json=body()).raise_for_status()
    s=check()
    assert s['job']['added']==s['job']['created']==0
    assert a.post(P+'skip').json()['skipped']


def test_interruption_and_batch(clients,monkeypatch):
    a=clients['admin']
    def plan():
        return dict(scope='questions',batch='B01',request_id=uuid4().hex,confirm=True,
                    fingerprint=a.get(P+'status').json()['fingerprint'])
    with monkeypatch.context() as m:
        m.setattr(ob,'execute',lambda *args:None)
        old=a.post(P+'start',json=plan()).json()
        try:
            assert a.post(P+'start',json=plan()).status_code==409
        finally:
            ob.running.discard(old['id'])
    assert a.get(P+'progress').json()['job']['state']=='interrupted'
    assert a.post(P+'retry',json=plan()).status_code==422
    a.post(P+'retry',json=dict(**plan(),previous=old['id'])).raise_for_status()
    s=a.get(P+'status').json()
    assert s['job']['state']=='done' and s['existing']==500 and s['drafts']==0
    assert s['ready']==2500 and s['catalog']==37
    assert a.get(P+'progress?id='+old['id']).json()['job']['state']=='interrupted'


def test_partial_batch_and_preserve(clients,monkeypatch):
    a=clients['admin']
    def plan():
        return dict(scope='all',request_id=uuid4().hex,confirm=True,
                    fingerprint=a.get(P+'status').json()['fingerprint'])
    load=ob.bank.load
    def partial(body,user):
        if body.batch=='B02':
            raise OSError()
        return load(body,user)
    with monkeypatch.context() as m:
        m.setattr(ob.bank,'load',partial)
        a.post(P+'start',json=plan()).raise_for_status()
    s=a.get(P+'status').json()
    assert s['existing']==500 and s['job']['state']=='failed'
    a.post(P+'retry',json=dict(**plan(),previous=s['job']['id'])).raise_for_status()
    s=a.get(P+'status').json()
    assert s['existing']==3000 and s['job']['added']==2500
    with ob.transaction() as db:
        db.exec_driver_sql("UPDATE course_offerings SET title='保留本校修订' WHERE id='professional-public-C10'")
    a.post(P+'start',json=plan()).raise_for_status()
    with ob.transaction() as db:
        assert db.exec_driver_sql("SELECT title FROM course_offerings WHERE id='professional-public-C10'").scalar()=='保留本校修订'
