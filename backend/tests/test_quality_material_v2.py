import pytest
from app.services.quality_activity_pilot_cases import domain_case
from app.services.quality_activity_pilot_cases_v2 import domain_case_v2,VERSION
from app.services.quality_activity_contract import request,server_activity_plan


@pytest.mark.parametrize('name',['network','graphics','data','database','testing'])
@pytest.mark.parametrize('state',['unknown','weak','mastered'])
def test_candidate_versions_preserve_gates_and_full_requirements(name,state):
    original=domain_case(name)
    candidate=domain_case_v2(name)
    assert original==domain_case(name)
    assert candidate['id']!=original['id']
    assert all(s['version']==VERSION and '学习说明' in s['text'] for s in candidate['sources'])
    assert {s['id'] for s in original['sources']}.isdisjoint(s['id'] for s in candidate['sources'])
    candidate['prerequisite']['state']=state
    spec=request(candidate)
    assert spec['status']=='candidate'
    plan=server_activity_plan(candidate)
    assert [p['required_response'] for p in plan]==[t['asset_prompt'] for t in spec['model_request']['tasks']]
    assert all(p['model_prose_included'] is False for p in plan)


def test_new_definitions_are_explicit_without_changing_v1():
    graphics=domain_case_v2('graphics')
    assert all('max(0,N点乘L)' in a['prompt'] for a in graphics['assets'] if a['role']=='target')
    testing=domain_case_v2('testing')
    assert '相邻的整数' in next(a['prompt'] for a in testing['assets'] if a['role']=='target' and a['kind']=='assessment')
    assert '相邻的整数' not in next(a['prompt'] for a in domain_case('testing')['assets'] if a['role']=='target' and a['kind']=='assessment')
