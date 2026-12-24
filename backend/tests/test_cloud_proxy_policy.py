import pytest
from fastapi import HTTPException
from app.api.models import call_model


@pytest.mark.parametrize('setting,expected',[(None,False),('1',True),('0',False)])
def test_cloud_proxy_requires_explicit_opt_in(monkeypatch,setting,expected):
    if setting is None:monkeypatch.delenv('ZHIXING_CLOUD_TRUST_ENV',raising=False)
    else:monkeypatch.setenv('ZHIXING_CLOUD_TRUST_ENV',setting)
    monkeypatch.setenv('TEST_MODEL_KEY','test-only')
    seen={}
    class Client:
        def __init__(self,**kwargs):seen.update(kwargs)
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def post(self,*args,**kwargs):
            class Response:status_code=401
            return Response()
    monkeypatch.setattr('app.api.models.httpx.Client',Client)
    with pytest.raises(HTTPException):
        call_model({'secret_env':'TEST_MODEL_KEY','endpoint':'https://dashscope.aliyuncs.com/compatible-mode/v1','model':'fixture'},'{}')
    assert seen['trust_env'] is expected
