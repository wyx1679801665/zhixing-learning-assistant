import pytest
from app.services.quality_activity_pilot_cases_v2 import domain_case_v2
from app.services.quality_activity_pilot_cases_v3 import domain_case_v3,VERSION
from app.services.quality_activity_contract import request,server_activity_plan


@pytest.mark.parametrize('name',['network','graphics','data','database','testing'])
@pytest.mark.parametrize('state',['unknown','weak','mastered'])
def test_role_guides_and_quotes_stay_bound_to_sources(name,state):
    old=domain_case_v2(name)
    case=domain_case_v3(name)
    case['prerequisite']['state']=state
    assert domain_case_v2(name)==old
    assert all(s['version']==VERSION for s in case['sources'])
    assert case['sources'][0]['text']!=case['sources'][1]['text']
    tasks=request(case)['model_request']['tasks']
    payload=request(case)['model_request']
    assert payload['prompt_version']=='teaching-v5-activities-v4'
    assert payload['expected_activity_count']==len(tasks)
    assert [slot['index'] for slot in payload['activity_slots']]==list(range(len(tasks)))
    for task in tasks:
        assert task['quote_candidates']
        assert all(q in task['source_text'] for q in task['quote_candidates'])
    assert [p['required_response'] for p in server_activity_plan(case)]==[t['asset_prompt'] for t in tasks]
    assert all('quote_candidates' not in t for t in request(old)['model_request']['tasks'])


def test_missing_value_work_is_not_shared_into_target_regression():
    case=domain_case_v3('data')
    prior=next(s for s in case['sources'] if s['role']=='prerequisite')
    target=next(s for s in case['sources'] if s['role']=='target')
    assert '删除、插值' in prior['text']
    assert '删除、插值' not in target['text']
    assert '预测值' in target['text'] and '绝对误差' in target['text']


def test_slot_count_and_quote_candidate_enforcement():
    from app.services.quality_activity_contract import validate,ActivityContractError
    from copy import deepcopy
    case=domain_case_v3('network')
    tasks=request(case)['model_request']['tasks']
    response={'activities':[{'index':t['index'],'activity':'逐项核对完整题干并独立完成任务。',
        'deliverable':'提交完整作答、推导依据和检查证据。',
        'quote':t['quote_candidates'][0],'minutes':t['min_minutes']} for t in tasks]}
    validate(case,response)
    extra=deepcopy(response);extra['activities'].append(extra['activities'][0])
    with pytest.raises(ActivityContractError):validate(case,extra)
    partial=deepcopy(response);partial['activities'][0]['quote']=tasks[0]['quote_candidates'][0][:10]
    with pytest.raises(ActivityContractError):validate(case,partial)
