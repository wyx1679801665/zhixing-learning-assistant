from app.core.db import transaction,insert,one,dump
import pytest


@pytest.mark.parametrize('reason',['联网搜索未配置','未找到公开资料','出题模型超时','已读到资料，但模型未返回符合要求的题目'])
def test_empty_diagnostic_provides_recovery_without_creating_paper(clients,monkeypatch,reason):
    with transaction() as db:
        insert(db,'goals',id='gap-guidance',student_id='student',title='基础应用',skills=dump(['missing']),weekly_minutes=60,due_date='2027-01-01',created_at='2026-12-07')
    monkeypatch.setattr('app.api.goals.graph_snapshot',lambda *a:([{'id':'missing','name':'测试基础','prerequisites':[]}],'fixture'))
    monkeypatch.setattr('app.api.goals.question_bank',lambda *a:([],'fixture'))
    def missing(nodes,report):
        report['missing']=reason
        return []
    monkeypatch.setattr('app.services.public_diagnostic.fill_missing',missing)
    response=clients['student'].post('/api/v1/goals/gap-guidance/diagnoses')
    assert response.status_code==409,response.text
    assert response.json()['code']=='DIAGNOSTIC_COVERAGE_GAP'
    message=response.json()['message']
    for text in ['测试基础',reason,'联系教师','联系管理员','首次学习路径须先提交诊断']:
        assert text in message
    assert '仍可排期' not in message
    repeated=clients['student'].post('/api/v1/goals/gap-guidance/diagnoses')
    assert repeated.status_code==409 and repeated.json()['message']==message
    with transaction() as db:
        assert one(db,"SELECT count(*) n FROM diagnoses WHERE goal_id='gap-guidance'")['n']==0
        assert one(db,"SELECT count(*) n FROM paths WHERE goal_id='gap-guidance'")['n']==0


def test_partial_initial_paper_cannot_skip_uncovered_prerequisite(clients,monkeypatch):
    with transaction() as db:
        insert(db,'goals',id='partial-guidance',student_id='student',title='模块设计',skills=dump(['design']),weekly_minutes=60,due_date='2027-01-01',created_at='2026-12-07')
    monkeypatch.setattr('app.api.goals.graph_snapshot',lambda *a:([
        {'id':'design','name':'模块设计','prerequisites':['requirements']},
        {'id':'requirements','name':'需求分析','prerequisites':[]}],'fixture'))
    monkeypatch.setattr('app.api.goals.question_bank',lambda *a:([],'fixture'))
    def partial(nodes,report):
        report['requirements']='资料缺失'
        return [{'id':'design-only','skill':'design','prompt':'模块接口用于什么？','options':['约定交互','签到','报名','采购'],'answer':'0','explanation':'约定模块交互。'}]
    monkeypatch.setattr('app.services.public_diagnostic.fill_missing',partial)
    response=clients['student'].post('/api/v1/goals/partial-guidance/diagnoses')
    assert response.status_code==409,response.text
    assert response.json()['code']=='DIAGNOSTIC_COVERAGE_GAP'
    assert '需求分析' in response.json()['message']
    with transaction() as db:
        assert one(db,"SELECT count(*) n FROM diagnoses WHERE goal_id='partial-guidance'")['n']==0
        assert one(db,"SELECT count(*) n FROM attempts")['n']==0
