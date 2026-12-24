import json
from pathlib import Path
import pytest
from fastapi import HTTPException

from app.core.db import DATA,insert,one,transaction,now
from app.services.quality_activity_pilot import run_pilot
from app.services.quality_activity_pilot_cases import DOMAINS,domain_case
from app.services.quality_activity_contract import request

P='/api/v1'


@pytest.mark.parametrize('code',['MODEL_TIMEOUT','MODEL_OUTPUT_TRUNCATED','MODEL_RATE_LIMIT'])
def test_provider_failure_is_saved_without_raw_error_or_student_writes(clients,monkeypatch,code):
    with transaction() as db:
        insert(db,'model_configs',id='pilot-model',model='test-model',
               endpoint='https://dashscope.aliyuncs.com/compatible-mode/v1',
               secret_env='PILOT_TEST_KEY',status='active',created_at=now())
    monkeypatch.setenv('PILOT_TEST_KEY','test-only')
    def model(config,prompt):
        raise HTTPException(503,{'code':code,'message':'secret-provider-payload'})
    monkeypatch.setattr('app.api.models.call_model',model)
    response=clients['admin'].post(P+'/admin/model-configs/pilot-model/quality-v5-pilot',json={'topic':'testing'})
    assert response.status_code==200
    data=response.json();report=data['report'];outcome=report['outcome']
    assert outcome['valid'] is False
    assert outcome['error_code']==code
    assert outcome['release_status']=='blocked_model_error'
    assert outcome['accepted'] is None and outcome['student_preview']==[]
    assert report['response'] is None and report['human_review']=='pending'
    saved=(DATA/'quality-runs'/('v5-pilot-'+data['id']+'.json')).read_text('utf-8')
    assert 'secret-provider-payload' not in saved
    assert json.loads(saved)==report
    review_url=P+'/admin/model-configs/pilot-model/quality-v5-pilots/'+data['id']+'/review'
    assert clients['admin'].post(review_url,json={}).status_code==409
    with transaction() as db:
        assert one(db,'SELECT COUNT(*) AS n FROM model_quality_reports')['n']==0
        assert one(db,'SELECT COUNT(*) AS n FROM paths')['n']==0


def test_admin_pilot_records_one_model_call_without_formal_report(clients,monkeypatch):
    with transaction() as db:
        insert(db,'model_configs',id='pilot-model',model='test-model',
               endpoint='https://dashscope.aliyuncs.com/compatible-mode/v1',
               secret_env='PILOT_TEST_KEY',status='active',created_at=now())
    monkeypatch.setenv('PILOT_TEST_KEY','test-only')
    calls=[]
    def model(config,prompt):
        calls.append(json.loads(prompt))
        return {'activities':[],'_provider_meta':{'usage':{'total_tokens':5}}}
    monkeypatch.setattr('app.api.models.call_model',model)
    assert clients['student'].post(P+'/admin/model-configs/pilot-model/quality-v5-pilot',json={'topic':'functions'}).status_code==403
    assert clients['admin'].post(P+'/admin/model-configs/pilot-model/quality-v5-pilot',json={'topic':'VPN'}).status_code==422
    response=clients['admin'].post(P+'/admin/model-configs/pilot-model/quality-v5-pilot',json={'topic':'functions'})
    assert response.status_code==200,response.text
    data=response.json()
    assert len(calls)==1 and calls[0]['contract']=='teaching-v5-activities'
    assert data['report']['outcome']['valid'] is False
    assert data['report']['outcome']['student_preview']==[]
    assert data['report']['outcome']['release_status']=='blocked_invalid'
    assert data['report']['human_review']=='pending'
    assert '_provider_meta' not in data['report']['response']
    assert (DATA/'quality-runs'/('v5-pilot-'+data['id']+'.json')).exists()
    with transaction() as db:
        assert one(db,'SELECT COUNT(*) AS n FROM model_quality_reports')['n']==0
        assert one(db,'SELECT COUNT(*) AS n FROM paths')['n']==0


def test_cross_domain_pilot_cases_have_independent_evidence_and_tasks():
    concrete_inputs={'network':('方案A','方案B'),'graphics':('L1=','L2='),'data':('(1,2)','(4,8)')}
    for name in DOMAINS:
        case=domain_case(name)
        spec=request(case)
        assert spec['status']=='candidate'
        assert all('events' not in task and 'snapshot_count' not in task
                   for task in spec['model_request']['tasks'])
        assert [task['role'] for task in spec['frame']['tasks']]==['prerequisite','target','target']
        assert len({task['source_id'] for task in spec['frame']['tasks']})==2
        assert all(task['skill_id'] in {case['skill_id'],case['prerequisite']['skill_id']}
                   for task in spec['frame']['tasks'])
        target_prompts=[asset['prompt'] for asset in case['assets'] if asset['role']=='target']
        if name in concrete_inputs:
            assert all(token in target_prompts[0] for token in concrete_inputs[name])
        assert len(set(target_prompts))==2


def test_successful_pilot_keeps_model_answer_out_of_student_preview(clients,monkeypatch):
    with transaction() as db:
        insert(db,'model_configs',id='pilot-model',model='test-model',
               endpoint='https://dashscope.aliyuncs.com/compatible-mode/v1',
               secret_env='PILOT_TEST_KEY',status='active',created_at=now())
    monkeypatch.setenv('PILOT_TEST_KEY','test-only')
    def model(config,prompt):
        task=json.loads(prompt)['tasks']
        return {'activities':[{'index':item['index'],'activity':'核对输入条件并说明验证步骤。',
                               'deliverable':'方案 B 更符合最小权限，应选 B。',
                               'quote':item['source_text'][:12],
                               'minutes':item['min_minutes']} for item in task]}
    monkeypatch.setattr('app.api.models.call_model',model)
    response=clients['admin'].post(P+'/admin/model-configs/pilot-model/quality-v5-pilot',json={'topic':'network'})
    assert response.status_code==200,response.text
    outcome=response.json()['report']['outcome']
    assert outcome['valid'] is True
    assert outcome['release_status']=='blocked_pending_human_review'
    assert len(outcome['student_preview'])==3
    assert '应选 B' not in str(outcome['student_preview'])
    assert '应选 B' in str(outcome['accepted'])
    with transaction() as db:
        assert one(db,'SELECT COUNT(*) AS n FROM model_quality_reports')['n']==0
        assert one(db,'SELECT COUNT(*) AS n FROM paths')['n']==0


def test_content_reviews_are_admin_only_append_only_and_never_publish(clients,monkeypatch):
    with transaction() as db:
        insert(db,'model_configs',id='pilot-model',model='test-model',
               endpoint='https://dashscope.aliyuncs.com/compatible-mode/v1',
               secret_env='PILOT_TEST_KEY',status='active',created_at=now())
    monkeypatch.setenv('PILOT_TEST_KEY','test-only')
    def model(config,prompt):
        return {'activities':[{'index':task['index'],'activity':'依据题干逐项检查输入条件与结果。',
                              'deliverable':'提交完整的推导过程与验证依据。',
                              'quote':task['source_text'][:12],'minutes':task['min_minutes']}
                             for task in json.loads(prompt)['tasks']]}
    monkeypatch.setattr('app.api.models.call_model',model)
    start=P+'/admin/model-configs/pilot-model/quality-v5-pilot'
    data=clients['admin'].post(start,json={'topic':'testing'}).json()
    base=P+'/admin/model-configs/pilot-model/quality-v5-pilots'
    detail=base+'/'+data['id'];path=DATA/'quality-runs'/('v5-pilot-'+data['id']+'.json')
    original=path.read_bytes()
    from app.services.quality_activity_pilot import REVIEW_CRITERIA
    body={'checks':{key:True for key in REVIEW_CRITERIA},'comment':'逐项检查输入、边界及模型原文，本记录仅用于隔离试评。'}
    for actor in ('student','teacher'):
        assert clients[actor].get(base).status_code==403
        assert clients[actor].get(detail).status_code==403
        assert clients[actor].post(detail+'/review',json=body).status_code==403
    assert clients['admin'].get(base).json()[0]['id']==data['id']
    assert clients['admin'].get(detail.replace('pilot-model','other-model')).status_code==404
    assert clients['admin'].get(base+'/invalid').status_code==404
    assert clients['admin'].post(detail+'/review',json={**body,'checks':{'coverage':True}}).status_code==422
    assert clients['admin'].post(detail+'/review',json={**body,'checks':{**body['checks'],'coverage':1}}).status_code==422
    assert clients['admin'].post(detail+'/review',json={**body,'comment':'短'}).status_code==422
    result=clients['admin'].post(detail+'/review',json=body).json()
    assert result['reviews'][0]['verdict']=='content_pass'
    assert result['reviews'][0]['release_status']=='blocked_pilot_only'
    body['checks']['coverage']=False
    result=clients['admin'].post(detail+'/review',json=body).json()
    assert len(result['reviews'])==2
    assert result['reviews'][-1]['verdict']=='content_rejected'
    assert path.read_bytes()==original
    assert result['report']['human_review']=='pending'
    assert result['report']['outcome']['release_status']=='blocked_pending_human_review'
    with transaction() as db:
        assert one(db,'SELECT COUNT(*) AS n FROM model_quality_reports')['n']==0
        assert one(db,'SELECT COUNT(*) AS n FROM paths')['n']==0
        assert one(db,'SELECT COUNT(*) AS n FROM goal_supplement_publications')['n']==0
    # A review must never carry over if the report bytes change.
    changed=json.loads(original);changed['note']='changed report'
    path.write_text(json.dumps(changed),encoding='utf-8')
    assert clients['admin'].get(detail).json()['reviews']==[]


def test_legacy_pilot_history_is_readable_without_changing_original(clients):
    report_id='a'*32
    folder=DATA/'quality-runs';folder.mkdir(exist_ok=True)
    path=folder/('v5-pilot-'+report_id+'.json')
    path.write_text(json.dumps({'model_config_id':'legacy-config','topic':'functions',
        'finished_at':'2026-12-01T00:00:00Z','outcome':{'valid':True},'human_review':'pending'}),encoding='utf-8')
    original=path.read_bytes()
    base=P+'/admin/model-configs/legacy-config/quality-v5-pilots'
    items=clients['admin'].get(base)
    assert items.status_code==200
    assert items.json()[0]['release_status']=='blocked_legacy_review_required'
    detail=clients['admin'].get(base+'/'+report_id).json()
    assert detail['report']['outcome']['release_status']=='blocked_legacy_review_required'
    assert detail['report']['outcome']['student_preview']==[]
    assert path.read_bytes()==original


@pytest.mark.parametrize('scenario',['weak','mastered','low_budget','missing_source'])
@pytest.mark.parametrize('material_version',['v1','v2','v3'])
def test_pilot_state_variants_enforce_server_gate_before_model(clients,monkeypatch,scenario,material_version):
    with transaction() as db:
        insert(db,'model_configs',id='variant-model',model='test-model',
               endpoint='https://dashscope.aliyuncs.com/compatible-mode/v1',
               secret_env='VARIANT_TEST_KEY',status='active',created_at=now())
    blocked=scenario in ('low_budget','missing_source')
    if blocked:monkeypatch.delenv('VARIANT_TEST_KEY',raising=False)
    else:monkeypatch.setenv('VARIANT_TEST_KEY','test-only')
    calls=[]
    def model(config,prompt):
        payload=json.loads(prompt);calls.append(payload)
        return {'activities':[{'index':t['index'],'activity':'核对任务条件并写出完整推导过程。',
                               'deliverable':'提交逐步验证过程及所需证据。','quote':t.get('quote_candidates',[t['source_text'][:12]])[0],
                               'minutes':t['min_minutes']} for t in payload['tasks']]}
    monkeypatch.setattr('app.api.models.call_model',model)
    url=P+'/admin/model-configs/variant-model/quality-v5-pilot'
    response=clients['admin'].post(url,json={'topic':'network','scenario':scenario,'material_version':material_version})
    assert response.status_code==200,response.text
    data=response.json();report=data['report']
    assert report['scenario']==scenario
    assert report['usage_policy']['model_response_may_be_student_activity'] is False
    assert report['usage_policy']['formal_path_eligible'] is False
    assert report['usage_policy']['human_review_does_not_authorize_publication'] is True
    assert report['material_version']==material_version
    if material_version!='v1':assert '-'+material_version in report['case_id']
    assert clients['admin'].post(url,json={'topic':'network','material_version':'forged'}).status_code==422
    assert clients['admin'].post(url,json={'topic':'functions','material_version':'v2'}).status_code==422
    assert report['model_called'] is (not blocked)
    assert len(calls)==(0 if blocked else 1)
    if blocked:
        assert report['request'] is None and report['response'] is None
        assert report['outcome']['release_status']=='blocked_precondition'
        assert report['outcome']['student_preview']==[]
        review=P+'/admin/model-configs/variant-model/quality-v5-pilots/'+data['id']+'/review'
        assert clients['admin'].post(review,json={}).status_code==409
    else:
        assert report['outcome']['valid'] is True
        tasks=report['server_decision']['tasks']
        assert [t['kind'] for t in tasks]==(['remediate','assessment','practice','assessment'] if scenario=='weak' else ['practice','assessment'])
        assert all(bool(t['gate'])==(scenario=='weak' and t['role']=='target') for t in tasks)
    assert clients['admin'].post(url,json={'topic':'network','scenario':'forged'}).status_code==422
    with transaction() as db:
        assert one(db,'SELECT COUNT(*) AS n FROM paths')['n']==0
        assert one(db,'SELECT COUNT(*) AS n FROM model_quality_reports')['n']==0
