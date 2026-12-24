import json
from app.services.option_order import course_snapshot
from app.services.option_order import diagnostic_snapshot


def test_diagnostic_contract_and_unsupported_kinds(monkeypatch):
    monkeypatch.setattr('secrets.SystemRandom.shuffle',lambda self,items:items.reverse())
    original={'id':'same-version','options':['正确','错误','无关'],'answer':'0'}
    shuffled=diagnostic_snapshot(original)
    assert shuffled['answer']=='2' and shuffled['options'][2]=='正确'
    assert shuffled['id']==original['id'] and original['answer']=='0'
    for kind in ('fill','multi','boolean','subjective'):
        item={**original,'kind':kind}
        assert diagnostic_snapshot(item)==item


def test_new_snapshot_reorders_options_and_matching_answer_without_mutating_bank(monkeypatch):
    monkeypatch.setattr('secrets.SystemRandom.shuffle',lambda self,items:items.reverse())
    original={'kind':'choice','options':'["甲","乙","丙"]','answer':0,'id':'version','explanation':'内容依据'}
    result=course_snapshot(original)
    assert json.loads(result['options'])==['丙','乙','甲']
    assert result['answer']==2 and result['id']=='version'
    assert json.loads(original['options'])==['甲','乙','丙'] and original['answer']==0
    assert result['explanation']==original['explanation']


def test_fill_answers_are_not_reordered():
    original={'kind':'fill','options':'["答案一","答案二"]','answer':0}
    assert course_snapshot(original)==original


def test_position_dependent_wording_is_preserved():
    original={'kind':'choice','options':'["甲","以上都对"]','answer':1}
    assert course_snapshot(original)==original


def test_course_http_paper_keeps_shuffled_snapshot_and_scores_it(clients,monkeypatch):
    from test_chapter_structure import seed,A,P
    from app.core.db import transaction,insert,now,one
    seed()
    with transaction() as db:
        insert(db,'learning_questions',id='shuffle-q',course_id=A,owner_id='admin',created_at=now())
        insert(db,'learning_question_versions',id='shuffle-v',question_id='shuffle-q',course_id=A,skill_id='s1',version=1,phase='practice',kind='choice',prompt='测试正确内容是哪项？',options='["正确内容","错误内容","无关内容"]',answer=0,explanation='正确内容符合题意。',source='隔离测试',status='published',created_at=now())
    monkeypatch.setattr('secrets.SystemRandom.shuffle',lambda self,items:items.reverse())
    student=clients['student']
    response=student.post(P+'/learning/assessments',json={'course_id':A,'skill_ids':['s1'],'phase':'practice','per_skill':1})
    assert response.status_code==201,response.text
    url=P+'/learning/assessments/'+response.json()['id']
    first=student.get(url).json();question=first['questions'][0]
    assert question['options']==['无关内容','错误内容','正确内容']
    assert 'answer' not in question
    monkeypatch.setattr('secrets.SystemRandom.shuffle',lambda self,items:None)
    assert student.get(url).json()['questions']==first['questions']
    response=student.post(url+'/submit',json={'answers':{question['id']:2}})
    assert response.status_code==200,response.text
    scored=student.get(url).json()
    assert scored['questions'][0]['answer']==2
    with transaction() as db:
        assert one(db,"SELECT correct FROM learning_responses WHERE item_id=:i",i=question['id'])['correct']==1
        original=one(db,"SELECT answer,options FROM learning_question_versions WHERE id='shuffle-v'")
        assert original['answer']==0 and json.loads(original['options'])[0]=='正确内容'


def test_path_http_scores_saved_order_and_reopen_keeps_it(clients,monkeypatch):
    from test_stage3 import publish,setup,begin,P
    from app.core.db import transaction,one
    fixture_id=publish(clients)
    _,_,_,url=setup(clients)
    # Keep this option-order test independent of newly seeded public course banks.
    with transaction() as db:
        version=one(db,'SELECT * FROM bank_versions WHERE id=:i',i=fixture_id)
        fixture={**json.loads(version['content']),'id':fixture_id,'question_id':version['question_id'],'version':version['version']}
    monkeypatch.setattr('app.services.course_planning.bank',lambda *a,**k:[fixture])
    monkeypatch.setattr('secrets.SystemRandom.shuffle',lambda self,items:items.reverse())
    student=clients['student'];session=begin(student,url)
    question=session['questions'][0]
    assert question['options']==['错误选项','正确选项']
    assert 'answer' not in question
    monkeypatch.setattr('secrets.SystemRandom.shuffle',lambda self,items:None)
    assert begin(student,url)['questions']==session['questions']
    submitted=student.post(P+f'/assessment-sessions/{session["id"]}/submit',json={'answers':{question['id']:'1'},'minutes':1})
    assert submitted.status_code==200,submitted.text
    with transaction() as db:
        saved=one(db,'SELECT questions,attempt_id FROM assessment_sessions WHERE id=:i',i=session['id'])
        snapshot=json.loads(saved['questions'])[0]
        assert snapshot['answer']=='1' and snapshot['options']==question['options']
        assert one(db,'SELECT score FROM attempts WHERE id=:a',a=saved['attempt_id'])['score']==1


def test_initial_diagnosis_shuffle_draft_restore_and_score(clients,monkeypatch):
    from app.core.db import transaction,insert,now,dump,one
    from test_platform import P
    with transaction() as db:
        insert(db,'goals',id='shuffle-initial',student_id='student',title='函数测试',skills=dump(['functions']),weekly_minutes=60,due_date='2027-01-01',created_at=now())
    monkeypatch.setattr('app.api.goals.graph_snapshot',lambda *a:([{'id':'functions','name':'函数','prerequisites':[]}],'fixture'))
    bank=[{'id':'fixture-question','skill':'functions','prompt':'测试函数返回哪项？','options':['正确内容','错误内容','无关内容'],'answer':'0','explanation':'正确内容符合题意。'}]
    monkeypatch.setattr('app.api.goals.question_bank',lambda *a:(bank,'curated-v1'))
    monkeypatch.setattr('secrets.SystemRandom.shuffle',lambda self,items:items.reverse())
    student=clients['student'];response=student.post(P+'/goals/shuffle-initial/diagnoses')
    assert response.status_code==201,response.text
    url=P+'/diagnoses/'+response.json()['id']
    first=student.get(url).json()['questions']
    assert first[0]['options']==['无关内容','错误内容','正确内容']
    assert 'answer' not in first[0]
    answers={first[0]['id']:'2'}
    assert student.put(url+'/draft',json=answers).status_code==200
    monkeypatch.setattr('secrets.SystemRandom.shuffle',lambda self,items:None)
    restored=student.get(url).json()
    assert restored['questions']==first and restored['draft_answers']==answers
    result=student.post(url+'/submit',json={'answers':answers})
    assert result.status_code==200,result.text
    assert result.json()['score']==1
    assert student.post(url+'/submit',json={'answers':answers}).json()['id']==result.json()['id']
    with transaction() as db:
        assert one(db,'SELECT count(*) n FROM observations WHERE attempt_id=:a',a=result.json()['id'])['n']==1
    assert bank[0]['answer']=='0' and bank[0]['options'][0]=='正确内容'
