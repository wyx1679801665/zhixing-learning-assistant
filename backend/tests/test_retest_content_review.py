from app.services.cloud_questions import generate_for_skills
from app.services.cloud_questions import _validate
import pytest


def test_numeric_answer_key_must_match_explicit_calculation():
    question={'prompt':'计算更新值','options':['2.28','2.46','2.62','2.84'],'answer':2,
              'explanation':'更新为1.5 + 0.4×3.35 = 1.5 + 1.34 = 2.84。'}
    with pytest.raises(ValueError,match='不一致'):_validate([question],'skill',1)
    assert _validate([{**question,'answer':3}],'skill',1)[0]['answer']=='3'


def test_numeric_prose_without_final_equation_is_not_misclassified():
    question={'prompt':'任务总数100，成功87，成功率百分数为多少？','options':['87','90','95','100'],'answer':0,
              'explanation':'100次中87次成功，因此成功率为87%。'}
    assert len(_validate([question],'skill',1))==1


def test_rejected_content_is_regenerated_and_not_returned(clients,monkeypatch):
    calls=[]
    def model(agent,body):
        calls.append(agent)
        if agent=='DiagnosticQuestionReviewAgent':
            return {'reviews':[{'index':0,'valid':len(calls)>2,'reason':'首次缺少奖励值，第二次条件齐全'}]},'test'
        return {'questions':[{'prompt':'数值题'+str(len(calls)),'options':['1','2','3','4'],'answer':0,'explanation':'计算结果为1'}]},'test'
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    result=generate_for_skills([{'id':'q','name':'Q-learning'}],search_grounding=False,review_content=True)
    assert len(result)==1 and result[0]['prompt']=='数值题3'
    assert calls==['DiagnosticQuestionAgent','DiagnosticQuestionReviewAgent']*2


def test_all_failed_reviews_leave_skill_uncovered(clients,monkeypatch):
    def model(agent,body):
        if agent=='DiagnosticQuestionReviewAgent':return {'reviews':[{'index':0,'valid':False,'reason':'多个选项合理'}]},'test'
        return {'questions':[{'prompt':'设计题','options':['甲','乙','丙','丁'],'answer':0,'explanation':'解释'}]},'test'
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    assert generate_for_skills([{'id':'q','name':'接口'}],search_grounding=False,review_content=True)==[]


def test_exposed_prompt_triggers_generation_retry(clients,monkeypatch):
    calls=[]
    def model(agent,body):
        if agent=='DiagnosticQuestionReviewAgent':return {'reviews':[{'index':0,'valid':True,'reason':'核对通过'}]},'test'
        calls.append(body)
        return {'questions':[{'prompt':'旧题？' if len(calls)==1 else '新场景题','options':['甲','乙','丙','丁'],'answer':0,'explanation':'解释'}]},'test'
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    result=generate_for_skills([{'id':'q','name':'接口'}],search_grounding=False,review_content=True,excluded_prompts=['旧题'])
    assert result[0]['prompt']=='新场景题'
    assert '重复' in calls[1]['instruction']
