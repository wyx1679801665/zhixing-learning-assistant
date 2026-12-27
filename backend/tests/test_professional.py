from app.services.python_foundations import import_pack
from app.services.public_catalog import import_catalog

P = '/api/v1/professional'


def test_school_pack(clients):
    a, s, t = (clients[x] for x in ('admin','student','teacher'))
    assert s.get(P).status_code == 403
    assert t.get(P).status_code == 403
    import_pack()
    import_catalog()
    courses = a.get(P).json()
    assert len(courses) == 37 and not any(x['missing'] for x in courses)
    assert sum(len(c['links']) for c in courses) == 40
    assert len({l['skill'] for c in courses for l in c['lessons']}) == 380
    assert sum(l['questions'] for c in courses for l in c['lessons']) == 3000
    body = dict(action='import',ids=[c['id'] for c in courses])
    assert a.post(P,json=body).status_code == 422
    body.update(confirm=True)
    assert len(a.post(P,json=body).json()['changed']) == 37
    assert len(a.post(P,json=body).json()['skipped']) == 37
    revisions = {c['id']:c['current']['revision'] for c in a.get(P).json()}
    body.update(action='publish', revisions=revisions,selectable=True,reusable=True)
    assert t.post(P,json=body).status_code == 403
    assert len(a.post(P,json=body).json()['changed']) == 37
    body.update(action='archive')
    assert a.post(P,json=body).status_code == 409
    body.update(revisions={c['id']:c['current']['revision'] for c in a.get(P).json()})
    assert len(a.post(P,json=body).json()['changed']) == 37
    assert all(c['current']['status']=='archived' for c in a.get(P).json())
