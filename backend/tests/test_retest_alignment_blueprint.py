import pytest
from app.services.cloud_questions import _review_questions

SKILL={'id':'software-lifecycle','name':'软件生命周期目标与交付物'}

def test_retest_intro_is_rejected_before_model():
    def forbidden(*a,**k):raise AssertionError('Intro should not reach model')
    with pytest.raises(ValueError,match='QUESTION_INTRO_ONLY'):
        _review_questions(forbidden,SKILL,[{'prompt':'根据课程介绍，其目标是什么？'}])

def test_retest_reviewer_receives_same_measurement_blueprint():
    captured={}
    def model(agent,payload):
        captured.update(payload)
        return {'reviews':[{'index':0,'valid':True,'reason':'直接考查设计阶段接口交付物'}]},'fixture'
    _review_questions(model,SKILL,[{'prompt':'设计阶段应明确什么？','options':['接口契约','签到表','宣传册','屏幕尺寸'],'answer':'0','explanation':'接口契约记录模块交换格式。'}])
    assert captured['blueprint']['skill_id']==SKILL['id']
    assert '不认证完整实操能力' in captured['blueprint']['evidence_boundary']

def test_retest_content_rejection_is_not_overridden():
    def model(*a,**k):return {'reviews':[{'index':0,'valid':False,'reason':'题目实际考查硬件而非生命周期'}]},'fixture'
    with pytest.raises(ValueError,match='硬件'):
        _review_questions(model,SKILL,[{'prompt':'处理器作用是什么？','options':['运算','签到','宣传','排版'],'answer':'0','explanation':'硬件职责'}])
