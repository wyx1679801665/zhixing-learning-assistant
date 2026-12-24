import httpx
from app.services import public_diagnostic as service
from app.services.diagnostic_run import track


def test_repeated_search_timeout_has_bounded_attempts_and_records_failures(monkeypatch):
    monkeypatch.setattr(service.web_evidence,'search_status',lambda:{'configured':True})
    calls=[]
    def search(query,timeout):
        calls.append(timeout)
        raise httpx.ReadTimeout('private-network-detail')
    monkeypatch.setattr(service.web_evidence,'search_web',search)
    report={}
    with track() as run:result=service.fill_missing([{'id':'skill','name':'软件生命周期'}],report)
    assert result==[] and len(calls)==3
    assert all(0<t<=20 for t in calls)
    assert '预算已用尽' in report['skill']
    assert sum(e['code']=='SEARCH_TIMEOUT' for e in run['events'])==3
    assert 'private-network-detail' not in str(run)


def test_expired_search_budget_stops_before_another_network_call(monkeypatch):
    monkeypatch.setattr(service.web_evidence,'search_status',lambda:{'configured':True})
    clock=iter([0,91])
    monkeypatch.setattr(service.time,'monotonic',lambda:next(clock))
    def forbidden(*a,**k):raise AssertionError('No network request after budget expiry')
    monkeypatch.setattr(service.web_evidence,'search_web',forbidden)
    report={}
    assert service.fill_missing([{'id':'skill','name':'软件生命周期'}],report)==[]
    assert '预算已用尽' in report['skill']


def test_successful_empty_search_does_not_reuse_previous_timeout_reason(monkeypatch):
    monkeypatch.setattr(service.web_evidence,'search_status',lambda:{'configured':True})
    calls=[]
    def search(*a,**k):
        calls.append(1)
        if len(calls)==1:raise httpx.ReadTimeout('timeout')
        return []
    monkeypatch.setattr(service.web_evidence,'search_web',search)
    report={}
    assert service.fill_missing([{'id':'skill','name':'软件生命周期'}],report)==[]
    assert len(calls)==3
    assert '搜索已完成' in report['skill']
    assert '超时' not in report['skill']
