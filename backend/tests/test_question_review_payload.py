import json
import pytest
from app.services.curriculum_governance import review_question_content


def test_review_model_receives_array_and_explicit_contract(monkeypatch):
    captured={}
    def model(agent,payload,**kwargs):
        captured.update(payload)
        return {'passed':True,'issues':[]},'test-config'
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    question={'kind':'choice','prompt':'测试问题','options':json.dumps(['甲','乙']),'answer':0,'explanation':'测试解析','phase':'practice'}
    assert review_question_content(question,'测试知识点')['status']=='passed'
    assert captured['question']['options']==['甲','乙']
    assert captured['question']['answer_reference']=={'index_base':0,'option_index':0,'option_text':'甲'}
    assert isinstance(question['options'],str)
    assert 'practice（练习）' in captured['instruction']
    assert '不能仅因干扰项错误而拒绝' in captured['instruction']
    assert '每条1至500字符' in captured['instruction']


def test_invalid_internal_options_do_not_call_model(monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('Model must not be called')
    monkeypatch.setattr('app.services.engineering_goals.model_call',forbidden)
    question={'kind':'choice','prompt':'测试','options':'bad json','answer':0,'explanation':'测试','phase':'practice'}
    assert review_question_content(question,'测试')['error_code']=='QUESTION_OPTIONS_INVALID'


@pytest.mark.parametrize('result,reason',[
    ({'passed':'true','issues':[]},'PASSED_NOT_BOOLEAN'),
    ({'passed':False,'issues':'问题'},'ISSUES_NOT_ARRAY'),
    ({'passed':False,'issues':['问题']*13},'TOO_MANY_ISSUES'),
    ({'passed':False,'issues':['长'*501]},'ISSUE_TEXT_INVALID'),
    ({'passed':True,'issues':['实际有问题']},'VERDICT_ISSUES_CONFLICT'),
    ({'passed':False,'issues':[]},'VERDICT_ISSUES_CONFLICT'),
])
def test_invalid_review_stays_unavailable_with_safe_reason(monkeypatch,result,reason):
    monkeypatch.setattr('app.services.engineering_goals.model_call',lambda *a,**k:(result,'test-config'))
    question={'kind':'choice','prompt':'测试','options':['甲','乙'],'answer':0,'explanation':'测试','phase':'practice'}
    review=review_question_content(question,'测试')
    assert review['status']=='unavailable' and review['error_code']=='MODEL_SCHEMA_INVALID'
    assert reason in review['schema_errors']
    assert 'issues' not in review


def test_maximum_valid_issue_remains_rejection(monkeypatch):
    monkeypatch.setattr('app.services.engineering_goals.model_call',lambda *a,**k:({'passed':False,'issues':['错'*500]},'test-config'))
    question={'kind':'choice','prompt':'测试','options':['甲','乙'],'answer':0,'explanation':'测试','phase':'practice'}
    assert review_question_content(question,'测试')['status']=='failed'


def test_numeric_option_text_is_not_confused_with_its_index(monkeypatch):
    captured={}
    def model(agent,payload,**kwargs):
        captured.update(payload)
        return {'passed':True,'issues':[]},'test-config'
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    question={'kind':'choice','prompt':'连续子串首次起点？','options':['2','3','0','1'],'answer':0,'explanation':'起点为2','phase':'practice'}
    assert review_question_content(question,'字符串')['status']=='passed'
    assert captured['question']['answer_reference']['option_index']==0
    assert captured['question']['answer_reference']['option_text']=='2'
