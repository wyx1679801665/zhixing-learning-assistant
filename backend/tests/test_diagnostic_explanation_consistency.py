from app.services.diagnostic_alignment import review

def test_invented_stem_quote_is_rejected_before_model(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('Fabricated premise must be rejected')
    monkeypatch.setattr('app.services.engineering_goals.model_call',forbidden)
    result=review({'id':'s','name':'训练集与测试集'},{'title':'正文','url':'','excerpt':'训练集用于拟合模型，测试集用于评估泛化。'},
        {'prompt':'为什么划分训练集和测试集？','explanation':"如题干中指出的 'testing data in your training data'，因此需要隔离。"})
    assert result==(False,'QUESTION_EXPLANATION_MISMATCH')
