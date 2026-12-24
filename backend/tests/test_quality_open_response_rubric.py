from copy import deepcopy
import hashlib
import pytest
from app.services.quality_open_response_rubric import evaluate,fingerprint


def sample():
    q={'id':'synthetic','prompt':'Synthetic open question'}
    digest=hashlib.sha256(q['prompt'].encode()).hexdigest()
    rubric={'question_id':q['id'],'prompt_sha256':digest,'version':'test-v1','total':10,
            'dimensions':{'facts':2,'coverage':3,'evidence':3,'clarification':2}}
    return dict(question=q,prompt_sha256=digest,rubric=rubric,rubric_sha256=fingerprint(rubric),
                marks={k:{'score':str(v/2),'evidence':'Synthetic teacher evidence'} for k,v in rubric['dimensions'].items()},
                reviewer_id='teacher',reviewer_role='teacher')


def test_server_total_and_correction_do_not_mutate_previous_result():
    data=sample();before=deepcopy(data);first=evaluate(**data)
    assert first['earned']=='5.0' and first['ratio']=='0.5'
    data['marks']['facts']['score']='2'
    second=evaluate(**data)
    assert first['earned']=='5.0' and second['earned']=='6.0'
    assert not second['mastery_updated'] and not second['formal_grade_eligible']
    assert before['marks']['facts']['score']=='1.0'


@pytest.mark.parametrize('failure',['question','rubric','missing','negative','excess','nan','bool','evidence','student'])
def test_invalid_grading_is_rejected(failure):
    data=sample()
    if failure=='question':data['question']['prompt']+='changed'
    elif failure=='rubric':data['rubric']['dimensions']['facts']=3
    elif failure=='missing':data['marks'].pop('facts')
    elif failure in ('negative','excess','nan','bool'):
        data['marks']['facts']['score']={'negative':-1,'excess':3,'nan':'NaN','bool':True}[failure]
    elif failure=='evidence':data['marks']['facts']['evidence']=' '
    else:data['reviewer_role']='student'
    with pytest.raises(ValueError):evaluate(**data)
