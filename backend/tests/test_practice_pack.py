from app.core.db import transaction,insert,now
from app.services.python_foundations import import_pack
from app.services.public_catalog import import_catalog
from app.api.practice_pack import FILE
import json

P='/api/v1/practice-pack'

def test_pack(clients,monkeypatch):
    a,s,t=clients['admin'],clients['student'],clients['teacher']
    assert s.get(P).status_code==403
    assert t.post(P+'/import',json={'confirm':True}).status_code==403
    import_pack()
    import_catalog()
    stats=a.get(P+'/preview').json()
    print('preview',stats['counts'],stats['ready'],stats['errors'][:4])
    assert stats['ready']==3000
    op=a.post(P+'/import',json={'confirm':True}).json()['operation']
    assert a.post(P+'/import',json={'confirm':True}).json()['skipped']==3000
    assert t.get(P).json()['total']==0
    assert not a.get('/api/v1/admin/question-candidates').json()['items']
    params=dict(selection=True,status='draft')
    assert t.get(P,params=params).json()=={'refs':[]}
    assert s.get(P,params=params).status_code==403
    all_refs=a.get(P,params=params).json()['refs']
    assert len({r['id'] for r in all_refs})==len(all_refs)==3000
    assert all(set(r)=={'id','revision'} for r in all_refs)
    filt=dict(course='操作系统',kind='单选题',search='进程调度',batch='B01',status='draft')
    page=a.get(P,params=filt).json()
    assert page['total']>0 and all(q['course']=='操作系统' for q in page['items'])
    assert len(a.get(P,params=dict(filt,selection=True)).json()['refs'])==page['total']
    refs=[]
    for kind in ['单选题','填空题','主观题']:
        item=a.get(P,params={'kind':kind}).json()['items'][0]
        refs.append(dict(id=item['id'],revision=1))
    def review(action,items=refs,client=a,**kwargs):
        return client.post(P+'/review',json=dict(action=action,items=items,comment='已核验题干、题源与答案',confirmed=True,**kwargs))
    assert review('publish').status_code==409
    assert review('approve',client=t).status_code==403
    assert review('approve').is_success
    assert review('approve').status_code==409
    for r in refs:r['revision']=2
    assert review('publish',client=t).status_code==403
    pub=review('publish')
    assert pub.is_success,pub.text
    assert a.get(P+'?status=published').json()['total']==3
    assert t.get('/api/v1/question-bank/pickable').json()[0]['content']['kind']=='subjective'
    exercise_subjective(clients,monkeypatch)
    for r in refs[:2]:
        q=a.get(P,params={'search':r['id']}).json()['items'][0]
        url='/api/v1/learning/assessments'
        res=s.post(url,json=dict(course_id=q['course_id'],skill_ids=[q['skill_id']],phase='practice',kind='choice' if q['kind']=='单选题' else 'fill',per_skill=1))
        assert res.is_success,res.text
        path=url+'/'+res.json()['id']
        question=s.get(path).json()['questions'][0]
        assert 'answer' not in question and 'explanation' not in question
        answer=question['options'].index(q['result']) if q['kind']=='单选题' else q['answer']
        done=s.post(path+'/submit',json={'answers':{question['id']:answer}})
        assert done.is_success,done.text
        assert s.get(path).json()['evaluation']['score']==100
    q=a.get(P,params={'batch':'B02','status':'draft','kind':'单选题'}).json()['items'][0]
    url='/api/v1/learning/courses/'+q['course_id']+'/reviewers/teacher'
    assert a.put(url,json={'assigned':True}).is_success
    item=[dict(id=q['id'],revision=1)]
    assert review('edit',item,t,prompt=q['prompt'],options=q['options'],answer=q['answer'],explanation=q['explanation']).is_success
    item[0]['revision']=2
    assert review('approve',item,t).is_success
    assert a.post(P+'/rollback/'+op,json={'confirm':True}).json()['removed']==2996
    assert a.get(P).json()['total']==4


def exercise_subjective(clients,monkeypatch):
    from datetime import datetime,timedelta,timezone
    from test_subjective_task_snapshot import CHECKS,P
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_BINDINGS', '1')
    monkeypatch.setenv('ZHIXING_OPEN_RUBRIC_PUBLICATION', '1')
    t, s = clients['teacher'], clients['student']
    bank=t.get(P+'/question-bank/pickable').json()[0]['id']
    selected = next(r for r in t.get(P+'/question-bank/pickable').json() if r['id'] == bank)
    cid = t.post(P+'/classes', json={'name': '多知识点主观题隔离测试'}).json()['id']
    invite = t.post(f'{P}/classes/{cid}/invites', json={'max_uses': 2}).json()['code']
    assert s.post(P+'/class-invites/'+invite+'/join').status_code == 200
    question = {**selected['content'], 'id': 'scope-q', 'bank_version_id': bank}
    body = dict(class_id=cid, title='解释函数与递归', description='说明调用机制及终止条件', minutes=10,
                due_at=(datetime.now(timezone.utc)+timedelta(days=2)).isoformat(), questions=[question])
    response = t.post(P+'/teacher/tasks', json=body)
    assert response.status_code == 201, response.text
    task = response.json()['id']
    t, s, admin = clients['teacher'], clients['student'], clients['admin']
    base = f'{P}/teacher/tasks/{task}'
    assert t.post(base+'/publish').status_code == 409
    draft = t.post(base+'/open-rubric-drafts', json={'from_question': True})
    assert draft.status_code == 201, draft.text
    draft = draft.json()
    detail = admin.get(P+'/admin/open-rubrics/'+draft['id']).json()
    rubric = json.loads(detail['version']['payload'])
    review = admin.post(P+'/admin/open-rubrics/'+draft['id']+'/reviews', json={
        'content_hash': draft['content_hash'], 'checks': CHECKS, 'evidence': '隔离测试逐项核对，不是正式教学素材批准'})
    assert review.status_code == 201, review.text
    assert t.post(base+'/open-rubric-binding', json={'rubric_id': draft['id']}).status_code == 200
    assert t.post(base+'/publish').status_code == 200
    student_task = next(r for r in s.get(P+'/learners/me/tasks').json() if r['id'] == task)
    q = student_task['questions'][0]
    assert q['skill']==selected['content']['skill']
    assert not set(q) & {'answer', 'explanation', 'rubric_dimensions'}
    attempt = s.post(f'{P}/tasks/{task}/attempts', json={'answers': {'scope-q': '隔离测试学生作答，给出推导过程与结论。'}, 'minutes': 1})
    assert attempt.status_code == 200, attempt.text
    aid = attempt.json()['id']
    assert t.post(f'{P}/teacher/submissions/{aid}/review', json={'score': 1, 'comment': '尝试旧评分入口'}).status_code == 409
    grade_url = f'{P}/teacher/submissions/{aid}/open-rubric-review'
    result = t.post(grade_url, json={'expected_version': 0, 'marks': {
        name: {'score': max_, 'evidence': '测试维度依据'} for name, max_ in rubric['dimensions'].items()
    }}, headers={'Idempotency-Key': 'snapshot-grade'})
    assert result.status_code == 201, result.text
    feedback = s.get(f'{P}/submissions/{aid}/open-rubric-feedback').json()
    assert feedback['earned'] == '10' and feedback['maximum'] == '10' and feedback['mastery_updated'] is False


def test_imported_fill_tutor_and_planning(clients):
    a,s=clients['admin'],clients['student']
    import_pack()
    cid='project-python-foundations'
    course='/api/v1/learning/courses/'+cid
    a.post(P+'/import',json={'confirm':True}).raise_for_status()
    q=a.get(P,params={'kind':'填空题'}).json()['items'][0]
    sid=q['skill_id']
    def count():
        data=s.get(course+'/planning-readiness').json()
        return next(x['question_counts']['practice'] for x in data['skills'] if x['id']==sid)
    before=count()
    for rev,action in enumerate(['approve','publish'],1):
        res=a.post(P+'/review',json=dict(items=[dict(id=q['id'],revision=rev)],action=action,comment='隔离测试题源核对',confirmed=True))
        assert res.is_success,res.text
    assert count()==before+1
    url='/api/v1/learning/assessments'
    res=s.post(url,json=dict(course_id=cid,skill_ids=[sid],phase='practice',kind='fill',per_skill=1))
    path=url+'/'+res.json()['id']
    item=s.get(path).json()['questions'][0]
    assert item['prompt']==q['prompt']
    def ask(key):
        return s.post(course+'/tutor',json={'skill_id':sid,'question':'给我一个提示','assessment_item_id':item['id']},headers={'Idempotency-Key':key})
    assert ask('pending').status_code==409
    assert s.post(path+'/submit',json={'answers':{item['id']:'错误答案'}}).is_success
    assert s.get(path).json()['evaluation']['score']==0
    response=ask('after')
    assert response.is_success,response.text
    assert response.json()['citations'] and not response.json()['model_called']


def test_cross_page_review(clients):
    a = clients['admin']
    import_pack()
    import_catalog()
    a.post(P+'/import', json={'confirm':True}).raise_for_status()
    def refs(status):
        return a.get(P,params=dict(selection=True,status=status)).json()['refs']
    def approve(items):
        return a.post(P+'/review',json=dict(action='approve',items=items,confirmed=True,comment='隔离库测试'))
    items=refs('draft')
    assert approve(items[:21]).status_code==422
    assert approve([items[0],dict(items[1],revision=999)]).status_code==409
    assert len(refs('draft'))==3000
    for i in range(0,len(items),20):
        assert approve(items[i:i+20]).json()['count']==20
    assert not refs('draft') and not refs('published')
    assert len(refs('approved'))==3000
