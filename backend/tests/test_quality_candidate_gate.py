from copy import deepcopy
from hashlib import sha256
import pytest
from app.services.quality_candidate_gate import candidate_check


def sample():
    common={'course_id':'course','skill_id':'skill','status':'published'}
    materials=[{**common,'version_id':'lesson-v1','content':'Approved lesson'}]
    questions=[{**common,'version_id':p+'-v1','identity':p,'phase':p,'content':p+' question'}
               for p in ('diagnostic','practice','retest')]
    reviews={i['version_id']:{'content_sha256':sha256(i['content'].encode()).hexdigest(),
                             'reviewer_id':'teacher','approved':True} for i in materials+questions}
    return dict(actor_id='student',owner_id='student',mapping={'course_id':'course','skill_id':'skill'},
                budget_minutes=30,required_minutes=20,diagnosis_complete=True,materials=materials,
                questions=questions,exposed_identities=[],trusted_reviews=reviews,
                prerequisites=[{'skill_id':'prior','state':'mastered','evidence_id':'attempt-v1',
                                'student_id':'student','current':True}])


def test_candidate_is_reference_only_and_contains_no_answers():
    data=sample();before=deepcopy(data);result=candidate_check(**data)
    assert result['status']=='offline_candidate'
    assert result['candidate']['formal_path_eligible'] is False
    assert 'content' not in str(result)
    assert data==before


def test_relabelled_duplicate_question_cannot_fill_retest_slot():
    data=sample()
    data['questions'][2]['content']=data['questions'][1]['content']
    data['trusted_reviews']['retest-v1']['content_sha256']=sha256(data['questions'][2]['content'].encode()).hexdigest()
    assert candidate_check(**data)['status']=='blocked'


@pytest.mark.parametrize('change',[None,'weak','unknown','other_student','stale','no_evidence'])
def test_prior_evidence_cannot_be_missing_or_from_another_student(change):
    data=sample()
    if change is None:data['prerequisites']=None
    elif change in ('weak','unknown'):data['prerequisites'][0]['state']=change
    elif change=='other_student':data['prerequisites'][0]['student_id']='other'
    elif change=='stale':data['prerequisites'][0]['current']=False
    else:data['prerequisites'][0]['evidence_id']=None
    assert candidate_check(**data)['status']=='blocked'


@pytest.mark.parametrize('failure',['owner','mapping','budget','diagnosis','material','review','hash','exposure','phase','identity','scope'])
def test_fail_closed(failure):
    data=sample()
    if failure=='owner':data['actor_id']='another'
    elif failure=='mapping':data['mapping']=None
    elif failure=='budget':data['budget_minutes']=1
    elif failure=='diagnosis':data['diagnosis_complete']=False
    elif failure=='material':data['materials']=[]
    elif failure=='review':data['trusted_reviews']={}
    elif failure=='hash':data['materials'][0]['content']+='changed'
    elif failure=='exposure':data['exposed_identities']=['retest']
    elif failure=='phase':data['questions']=data['questions'][:-1]
    elif failure=='identity':data['questions'][2]['identity']='practice'
    elif failure=='scope':data['questions'][2]['skill_id']='other'
    result=candidate_check(**data)
    assert result['status']=='blocked' and result['candidate'] is None and result['reasons']
