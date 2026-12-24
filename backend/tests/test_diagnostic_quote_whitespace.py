import pytest
from app.services.diagnostic_alignment import review

@pytest.mark.parametrize('quote,accepted',[
    ('Test data evaluates predictions on unseen examples.',True),
    ('Test data\nevaluates predictions on unseen examples.',True),
    ('Testdata evaluates predictions on unseen examples.',False),
    ('Training data evaluates predictions on unseen examples.',False),
])
def test_layout_whitespace_is_not_confused_with_fabricated_evidence(monkeypatch,quote,accepted):
    monkeypatch.setattr('app.services.engineering_goals.model_call',lambda *a,**k:({'relevant':True,'substantive':True,'question_valid':True,'supporting_quote':quote,'reason':'正文直接支持测试集评价用途'},'fixture'))
    result=review({'id':'test','name':'测试集'}, {'title':'正文','url':'','excerpt':'Test data\n evaluates predictions on unseen examples.'})
    assert result[0] is accepted

def test_quote_repair_is_bounded_and_still_requires_verbatim_support(monkeypatch):
    calls=[]
    def model(agent,payload,**kwargs):
        calls.append(kwargs['timeout_budget'])
        return {'relevant':True,'substantive':True,'question_valid':True,'supporting_quote':'编造的引用不在原文里','reason':'测试'},'fixture'
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    assert review({'id':'s','name':'测试集'},{'title':'正文','url':'','excerpt':'Test data evaluates predictions on unseen examples.'})==(False,'SOURCE_SUPPORT_NOT_VERIFIED')
    assert calls==[30,15]
