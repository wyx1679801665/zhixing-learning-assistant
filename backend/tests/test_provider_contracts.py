import json
import pytest
from fastapi import HTTPException
from app.api import models


def test_json_repairs_are_bounded(monkeypatch):
    calls=[]
    class Response:
        status_code=200
        def json(self):return {'choices':[{'message':{'content':'not JSON'}}]}
    class Client:
        def __init__(self,**kwargs):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def post(self,*args,**kwargs):calls.append(kwargs);return Response()
    monkeypatch.setenv('PROVIDER_TEST_KEY','test-only')
    monkeypatch.setattr(models.httpx,'Client',Client)
    with pytest.raises(HTTPException) as error:
        models.call_model({'secret_env':'PROVIDER_TEST_KEY','endpoint':'https://dashscope.aliyuncs.com/compatible-mode/v1','model':'qwen-plus'},'Return JSON')
    assert error.value.detail['code']=='MODEL_JSON_INVALID' and len(calls)==3


def test_native_search_requires_real_source_metadata(monkeypatch):
    from app.services import web_evidence
    calls=[]
    monkeypatch.setenv('ZHIXING_SEARCH_PROVIDER','dashscope')
    monkeypatch.setenv('DASHSCOPE_API_KEY','test-only')
    class Response:
        status_code=200
        def json(self):return {'output':{'choices':[{'message':{'content':'I searched the web'}}]}}
    class Client:
        def __init__(self,**kwargs):
            assert kwargs['timeout'].read==90
            assert kwargs['timeout'].connect==10
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def post(self,*args,**kwargs):calls.append(kwargs);return Response()
    monkeypatch.setattr(web_evidence.httpx,'Client',Client)
    with pytest.raises(ValueError):
        web_evidence.search_web('Python')
    assert calls[0]['json']['parameters']['search_options']['forced_search'] is True


def test_html_publication_date_is_declared_not_invented():
    from app.services.web_evidence import PageText
    page=PageText();page.feed('<title>Guide</title><meta property="article:published_time" content="2026-11-01T09:00:00+08:00"><script>private script</script><p>Teaching content</p>')
    assert page.published_at=='2026-11-01T09:00:00+08:00'
    assert 'private script' not in page.parts
    unknown=PageText();unknown.feed('<p>No publication date</p>')
    assert unknown.published_at is None


def test_quality_evaluation_records_all_cases_without_overwrite(monkeypatch,tmp_path):
    from app.core.db import transaction,insert,now
    from app.services.quality_evaluation import evaluate
    monkeypatch.setenv('QUALITY_TEST_KEY','test-only')
    with transaction() as db:
        insert(db,'model_configs',id='quality-test',model='test-model',endpoint='https://dashscope.aliyuncs.com/compatible-mode/v1',secret_env='QUALITY_TEST_KEY',created_at=now())
    def reply(config,prompt):
        from app.services.quality_decision_frame import decision_frame
        case=json.loads(prompt)['case']
        assert 'expected_status' not in case
        frame=decision_frame(case)
        assets={asset['id']:asset for asset in case['assets']}
        sources={source['id']:source for source in case['sources']}
        tasks=[]
        for item in frame['tasks']:
            asset=assets[item['asset_id']]
            task={key:value for key,value in item.items() if key not in ('min_minutes','max_minutes')}
            task.update(minutes=item['min_minutes'],activity='逐步分析示例并记录具体变化过程',
                        deliverable='提交完整的操作步骤和结果解释',
                        quote=sources[item['source_id']]['text'])
            if 'events' in asset:task.update(trace_events=asset['events'],snapshot_count=len(asset['states']))
            tasks.append(task)
        return {'status':frame['status'],'tasks':tasks,'reason':'依据资料与先修证据安排学习',
                'target_action':frame['target_action'],'prerequisite_decision':frame['prerequisite_decision'],
                'prerequisite_evidence_id':frame['prerequisite_evidence_id'],
                'media_fallback':'只有文本资料，未提供视频素材'}
    monkeypatch.setattr(models,'call_model',reply)
    output=tmp_path/'new-folder'/'quality.json'
    report=evaluate('quality-test',output,'contract-test')
    assert report['total']==60 and report['automated_passed']==60
    assert json.loads(output.read_text(encoding='utf-8'))['human_review']=='pending'
    with pytest.raises(ValueError,match='已存在'):evaluate('quality-test',output,'contract-test')

