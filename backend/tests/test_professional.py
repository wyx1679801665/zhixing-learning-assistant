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
    quality=P+'/supplements'
    assert s.get(quality).status_code==403
    assert t.put(quality,json={'course':'public-C10','enabled':False}).status_code==403
    groups=a.get(quality).json()
    assert len(groups)==37 and sum(len(g['items']) for g in groups)==380
    for g in groups:
        for item in g['items']:
            assert all(item[k] for k in ['question','answer','task','note','solution'])
    oid='professional-public-C10'
    path='/api/v1/course-offerings/'+oid
    def first():
        return s.get(path).json()['chapters'][0]['lessons'][0]
    assert 'companion' not in first()
    assert s.put(path+'/enrollment').is_success
    lesson=first()
    assert lesson['companion']['video']['title']
    assert s.put(path+'/lessons/'+lesson['id']+'/progress',json={'revision':0,'completed':True}).is_success
    flag=dict(offering=oid,lesson=lesson['id'],issue='分集不匹配')
    for _ in range(2):
        assert s.post(P+'/feedback',json=flag).is_success
    assert a.get(quality).json()[10]['items'][0]['reports']==1
    for enabled in [False,True]:
        assert a.put(quality,json=dict(course='public-C10',enabled=enabled)).is_success
        assert ('companion' in first())==enabled
        assert first()['id']==lesson['id'] and first()['progress']['completed']
    tutor=s.post('/api/v1/learning/courses/public-C10/tutor',headers={'Idempotency-Key':'test-companion'},json=dict(skill_id=lesson['skill_ids'][0],question='系统调用'))
    assert '本节例题' in tutor.json()['sources'][0]['excerpt']


    body.update(action='archive')
    assert a.post(P,json=body).status_code == 409
    body.update(revisions={c['id']:c['current']['revision'] for c in a.get(P).json()})
    assert len(a.post(P,json=body).json()['changed']) == 37
    assert all(c['current']['status']=='archived' for c in a.get(P).json())

