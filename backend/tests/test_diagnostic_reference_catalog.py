from app.services import public_diagnostic as service
from app.services.diagnostic_reference_catalog import hint,excerpt


def test_hint_uses_explicit_skill_identity_not_user_or_similar_name():
    assert hint({'id':'public-C02-K007'})
    assert hint({'id':'private','native_skill_id':'public-C02-K007'})
    assert hint({'id':'private','name':'训练集与测试集'}) is None
    assert hint({'id':'public-C02-K010'})


def test_reference_hint_is_reviewed_before_any_search(monkeypatch):
    monkeypatch.setattr(service.web_evidence,'search_status',lambda:{'configured':True})
    monkeypatch.setattr(service.web_evidence,'fetch_page',lambda url:{'title':'Official teaching','url':url,'body':'Training data fits the model. Test sets evaluate predictions on unseen examples.'})
    calls=[]
    def review(topic,source,question=None):
        calls.append(question is not None)
        return True,'passed'
    monkeypatch.setattr('app.services.diagnostic_alignment.review',review)
    def forbidden(*a,**k):raise AssertionError('Known source should bypass search')
    monkeypatch.setattr(service.web_evidence,'search_web',forbidden)
    monkeypatch.setattr('app.services.engineering_goals.model_call',lambda *a,**k:({'questions':[{'skill_id':'public-C02-K007','source_index':0,
        'prompt':'测试集的主要用途是什么？','options':['估计泛化表现','拟合所有参数','替代训练数据','保证百分百正确'],'answer':0,'explanation':'用未参与训练的数据估计泛化表现。'}]},'fixture'))
    result=service.fill_missing([{'id':'public-C02-K007','name':'训练集与测试集'}])
    assert len(result)==1 and calls==[False,True]
    assert result[0]['_evidence']['provider']=='public_reference_catalog'


def test_reference_excerpt_prioritizes_teaching_evidence():
    body='Navigation and page menu text.\nModel evaluation uses cross-validation on unseen examples.'
    assert excerpt(body,('evaluation',)).startswith('Model evaluation')


def test_expanded_domain_hints_are_explicit_and_do_not_guess_by_title():
    for sid in ('public-C06-K001','public-C06-K003','public-C15-K001','public-C15-K002','public-C24-K001','public-C24-K002'):
        url,terms=hint({'id':sid})
        assert url.startswith('https://') and terms
    assert hint({'id':'unmapped-project-node','name':'身份认证'}) is None
