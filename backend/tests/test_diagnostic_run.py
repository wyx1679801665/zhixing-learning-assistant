import json
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
import pytest
from fastapi import HTTPException
from app.services.diagnostic_run import track,event,MODEL_ERRORS
from app.services.diagnostic_alignment import review
from app.services.public_diagnostic import alignment_message


@pytest.mark.parametrize('code',list(MODEL_ERRORS))
def test_review_keeps_classified_errors_without_exposing_provider_details(monkeypatch,code):
    def fail(*a,**k):
        raise HTTPException(503,{'code':code,'message':'private-provider-detail','api_key':'private-key'})
    monkeypatch.setattr('app.services.engineering_goals.model_call',fail)
    with track() as run:
        accepted,result=review({'id':'skill','name':'接口设计'},{'title':'正文','url':'https://example.org/lesson','excerpt':'接口契约明确模块之间的数据交换格式。'})
    assert accepted is False and result==code
    assert run['events'][0]['code']==code
    assert alignment_message(code)==MODEL_ERRORS[code]
    assert 'private-' not in json.dumps(run)


def test_parallel_events_share_run_and_next_request_is_isolated():
    with track() as first:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures=[executor.submit(copy_context().run,event,'source_search','completed',str(i)) for i in range(2)]
            for future in futures:future.result()
    with track() as second:event('coverage_check','completed')
    assert len(first['events'])==2 and len(second['events'])==1
    assert first['run_id']!=second['run_id']
    assert first['elapsed_seconds']>=0
    json.dumps(first)


def test_unrecognized_exception_code_does_not_leak(monkeypatch):
    def fail(*a,**k):raise HTTPException(503,{'code':'private-key','message':'private-detail'})
    monkeypatch.setattr('app.services.engineering_goals.model_call',fail)
    assert review({'id':'skill','name':'接口设计'},{'title':'正文','url':'','excerpt':'接口契约明确模块之间的数据交换格式。'})==(False,'ALIGNMENT_REVIEW_UNAVAILABLE')
