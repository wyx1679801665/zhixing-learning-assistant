from copy import deepcopy
import pytest

from app.services.quality_activity_contract import ActivityContractError,request,validate,student_preview
from app.services.quality_evaluation import cases
from app.services.quality_activity_pilot_cases import domain_case


@pytest.mark.parametrize('topic',['network','data','testing','graphics','database'])
def test_server_activity_plan_preserves_verbatim_requirements_without_model_prose(topic):
    from app.services.quality_activity_contract import server_activity_plan
    case=domain_case(topic)
    plan=server_activity_plan(case)
    assert plan
    for item,preview in zip(plan,student_preview(case)):
        assert item['required_response']==preview['prompt']==item['prompt']
        assert item['model_prose_included'] is False
        assert item['requirements_origin']=='server_asset_prompt'
    response=filled(case)
    response['activities'][0]['deliverable']='泄露答案：选方案C，推导结果为0、1、20、21。'
    validate(case,response)
    assert server_activity_plan(case)==plan


@pytest.mark.parametrize('topic',['network','data','testing','graphics','database'])
def test_v3_preserves_full_prompt_and_requires_unfilled_evidence(topic):
    case=domain_case(topic)
    payload=request(case)['model_request']
    assets={a['id']:a for a in case['assets']}
    for task in payload['tasks']:
        assert task['asset_prompt']==assets[task['asset_id']].get('prompt')
        assert task['coverage_policy']['no_prefilled_response'] is True
        assert task['coverage_policy']['authoritative_prompt']=='asset_prompt'


def filled(case):
    spec=request(case)
    sources={source['id']:source for source in case['sources']}
    assets={asset['id']:asset for asset in case['assets']}
    activities=[]
    for index,task in enumerate(spec['frame']['tasks']):
        asset=assets[task['asset_id']]
        item={'index':index,'activity':'根据绑定资料完成该知识点的具体练习并解释步骤。',
              'deliverable':'提交可核对的步骤、结果和仍需复习的问题。',
              'quote':sources[task['source_id']]['text'][:12],
              'minutes':task['min_minutes']}
        if 'events' in asset:
            item.update(trace_events=asset['events'],snapshot_count=len(asset['states']))
        activities.append(item)
    return {'activities':activities}


def test_v5_request_and_validation_cover_all_sixty_scenarios():
    samples=cases()
    assert len(samples)==60
    for case in samples:
        spec=request(case)
        assert spec['status']==case['expected_status'],case['id']
        if spec['status']!='candidate':
            assert spec['model_request'] is None
            with pytest.raises(ActivityContractError):validate(case,{'activities':[]})
            continue
        result=validate(case,filled(case))
        assert result['status']=='candidate'
        assert len(result['tasks'])==len(spec['frame']['tasks'])
        for task,frame in zip(result['tasks'],spec['frame']['tasks']):
            assert task['asset_id']==frame['asset_id']
            assert task['source_id']==frame['source_id']
            assert task['gate']==frame['gate']


def test_v5_rejects_cross_topic_source_and_server_boundary_overrides():
    candidate=[case for case in cases() if request(case)['status']=='candidate']
    case=next(item for item in candidate if item['id']=='functions-02')
    other=next(item for item in candidate if item['id']=='stack-02')
    valid=filled(case)
    for change in (
        lambda value:value['activities'][0].update(quote=other['sources'][0]['text'][:12]),
        lambda value:value['activities'][0].update(asset_id='forged'),
        lambda value:value['activities'][0].update(index=1),
        lambda value:value['activities'][0].update(minutes=999),
        lambda value:value['activities'].pop(),
    ):
        bad=deepcopy(valid);change(bad)
        with pytest.raises(ActivityContractError):validate(case,bad)


def test_v5_blocks_insufficient_budget_before_model_request():
    case=next(item for item in cases() if item['id']=='functions-02')
    case={**case,'budget_minutes':1}
    assert request(case)['status']=='draft'
    assert request(case)['model_request'] is None


@pytest.mark.parametrize('topic,target,prerequisite',[
    ('企业远程接入','VPN 协议适配','网络基础'),
    ('实时三维场景','光照计算','向量运算'),
    ('传感器数据分析','线性回归建模','统计基础'),
])
def test_v5_contract_is_independent_of_course_domain(topic,target,prerequisite):
    case=deepcopy(next(item for item in cases() if item['id']=='functions-02'))
    original_target=case['skill_id'];original_prior=case['prerequisite']['skill_id']
    case['topic']=topic;case['skill_id']=target;case['prerequisite']['skill_id']=prerequisite
    for collection in (case['sources'],case['assets']):
        for item in collection:
            item['skill_id']=target if item['skill_id']==original_target else prerequisite
    for source in case['sources']:
        source['text']=f'{topic}需要先核对输入条件，再按步骤验证结果与适用范围。'
    assert request(case)['status']=='candidate'
    result=validate(case,filled(case))
    assert [task['skill_id'] for task in result['tasks']]==[prerequisite,target,target]


def test_student_preview_never_includes_model_answer_or_private_asset_fields():
    case=domain_case('network')
    response=filled(case)
    response['activities'][2]['deliverable']='方案 B 更符合最小权限，应选 B 并列出理由。'
    accepted=validate(case,response)
    assert '方案 B 更符合' in accepted['tasks'][2]['deliverable']
    preview=student_preview(case)
    assert len(preview)==3
    assert all(set(item)=={'role','kind','skill_id','prompt','source_id','gate'} for item in preview)
    assert '方案 B 更符合' not in str(preview)
    assert '应选 B' not in str(preview)
    assert 'deliverable' not in str(preview)


def test_v2_learning_modes_follow_task_kind_without_leaking_reference_answers():
    for case in cases()+[domain_case(name) for name in ('testing','graphics','data','database','network')]:
        spec=request(case)
        if spec['status']!='candidate':continue
        payload=spec['model_request']
        assert payload['prompt_version']=='teaching-v5-activities-v3'
        for task in payload['tasks']:
            assert task['answer_policy']=='describe_requirements_only'
            assert task['learning_mode']==('guided_study' if task['kind']=='remediate' else 'learner_response')
            assert not {'worked','rubric','answer','reference_for_reviewers_only'} & set(task)
        # A practice task may bind an example asset but is still learner work.
        assert all(task['learning_mode']=='learner_response' for task in payload['tasks'] if task['kind']=='practice')


@pytest.mark.parametrize('domain',['network','graphics','data','database','testing'])
@pytest.mark.parametrize('state',['unknown','weak','mastered'])
@pytest.mark.parametrize('action',['learn','review','skip'])
def test_cross_domain_prerequisite_and_target_matrix(domain,state,action):
    case=domain_case(domain)
    case['prerequisite']['state']=state;case['target_action']=action
    spec=request(case)
    prior={'unknown':['diagnose'],'weak':['remediate','assessment'],'mastered':[]}[state]
    target={'learn':['practice','assessment'],'review':['review','assessment'],'skip':[]}[action]
    assert spec['status']==('candidate' if prior+target else 'complete')
    assert [t['kind'] for t in spec['frame']['tasks']]==prior+target
    for task in spec['frame']['tasks']:
        assert bool(task['gate'])==(task['role']=='target' and state!='mastered')
    if spec['status']=='candidate':validate(case,filled(case))


@pytest.mark.parametrize('domain',['network','graphics','data','database','testing'])
@pytest.mark.parametrize('failure',['budget','source','assessment'])
def test_cross_domain_incomplete_inputs_never_request_model(domain,failure):
    case=domain_case(domain)
    if failure=='budget':case['budget_minutes']=1
    elif failure=='source':case['sources']=[s for s in case['sources'] if s['role']!='target']
    else:case['assets']=[a for a in case['assets'] if not (a['role']=='target' and a['kind']=='assessment')]
    spec=request(case)
    assert spec['status']=='draft' and spec['model_request'] is None
    assert student_preview(case)==[]
    with pytest.raises(ActivityContractError):validate(case,{'activities':[]})


@pytest.mark.parametrize('domain',['network','graphics','data','database','testing'])
@pytest.mark.parametrize('state',['unknown','weak','mastered'])
def test_server_plan_keeps_gates_order_and_private_answer_isolation(domain,state):
    from app.services.quality_activity_contract import server_activity_plan
    case=domain_case(domain)
    case['prerequisite']['state']=state
    baseline=server_activity_plan(case)
    for asset in case['assets']:
        asset['answer']='PRIVATE_REFERENCE_ANSWER_DO_NOT_SHOW'
        asset['explanation']='PRIVATE_REFERENCE_EXPLANATION_DO_NOT_SHOW'
    plan=server_activity_plan(case)
    assert plan==baseline
    assert 'PRIVATE_REFERENCE' not in str(plan)
    frame=request(case)['frame']['tasks']
    assert len(plan)==len(frame)
    for item,task in zip(plan,frame):
        assert (item['kind'],item['role'],item['skill_id'],item['gate'])==(
            task['kind'],task['role'],task['skill_id'],task['gate'])


@pytest.mark.parametrize('failure',['budget','source','assessment'])
@pytest.mark.parametrize('domain',['network','graphics','data','database','testing'])
def test_server_plan_absent_when_requirements_are_insufficient(domain,failure):
    from app.services.quality_activity_contract import server_activity_plan
    case=domain_case(domain)
    if failure=='budget':case['budget_minutes']=1
    elif failure=='source':case['sources']=[s for s in case['sources'] if s['role']!='target']
    else:case['assets']=[a for a in case['assets'] if not (a['role']=='target' and a['kind']=='assessment')]
    assert server_activity_plan(case)==[]
