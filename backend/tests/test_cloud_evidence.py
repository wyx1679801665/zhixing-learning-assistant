import json
import pytest
from fastapi import HTTPException
from app.core.db import transaction,one,run
from test_platform import classroom,resource,goal,P


def activate_cloud(clients,monkeypatch):
    from app.api import models
    def reply(config,prompt):
        if prompt.startswith('{') and 'case' in json.loads(prompt):
            case=json.loads(prompt)['case']
            assert "expected_status" not in case
            decision={'unknown':'diagnose','weak':'remediate','mastered':'proceed'}[case['prerequisite']['state']]
            kinds=([decision] if decision!='proceed' else [])+['practice','assessment']
            tasks=[{'skill_id':case['prerequisite']['skill_id'] if kind in ('diagnose','remediate') else case['skill_id'],'minutes':5,'kind':kind,'activity':'逐步分析示例并记录每次调用变化','deliverable':'提交完整的调用变化记录及解释','source_id':case['sources'][-1 if kind in ('diagnose','remediate') else 0]['id'],'quote':case['sources'][-1 if kind in ('diagnose','remediate') else 0]['text']} for kind in kinds] if case['sources'] else []
            return {'status':'candidate' if case['sources'] else 'draft','tasks':tasks,'reason':'依据资料与先修证据安排学习','prerequisite_decision':decision,'prerequisite_evidence_id':case['prerequisite']['evidence_id']}
        if 'agent' not in prompt:return {'ok':True}
        request=json.loads(prompt);task=request['task'];agent=request['agent']
        if agent=='GoalDiagnosisAgent':return {'summary':'根据诊断安排先修知识','risks':[]}
        if agent=='PathBuildingAgent':
            return {'tasks':[{'skill_id':item['skill_id'],'minutes':item['minutes']+1,'instructions':'阅读例题并解释运行步骤','citation_version_ids':[source['version_id'] for source in task['sources'] if item['skill_id'] in source['supported_skills']]} for item in task['tasks']],'reason':'按诊断补强'}
        if agent=='PlanReviewAgent':return {'approved':True,'issues':[]}
        return {'reason':'按证据和预算安排学习','recommendations':['完成后重测']}
    monkeypatch.setattr(models,'call_model',reply)
    admin=clients['admin'];created=admin.post(P+'/admin/model-configs',json={'model':'qwen-plus'}).json()['id']
    assert admin.post(P+f'/admin/model-configs/{created}/evaluate').status_code==200
    assert admin.post(P+f'/admin/model-configs/{created}/activate').status_code==409
    monkeypatch.setenv('DASHSCOPE_API_KEY','test-only')
    # This test covers path behavior, not the separate 60-case quality gate.
    assert admin.post(P+f'/admin/model-configs/{created}/activate',json={
        'allow_unqualified':True,'reason':'隔离测试：仅验证云端路径接口'}).status_code==200
    return created,reply


def test_current_cloud_entry_uses_authorized_source_and_model_weights(clients,monkeypatch):
    from app.api import models
    activate_cloud(clients,monkeypatch)
    cid,_=classroom(clients)
    rid=resource(clients,cid)
    gid=goal(clients,cid)
    calls=[]
    def weights(config,prompt):
        request=json.loads(prompt)
        calls.append(request)
        return {'weights':{topic['id']:100 for topic in request['topics']}}
    monkeypatch.setattr(models,'call_model',weights)
    student=clients['student']
    started=student.post(P+f'/goals/{gid}/planning-runs?engine=cloud',headers={
        'Idempotency-Key':'current-cloud-entry'})
    assert started.status_code==202,started.text
    run_record=student.get(P+'/runs/'+started.json()['run_id']).json()
    assert run_record['status']=='succeeded',run_record
    path=student.get(P+'/paths/'+run_record['result_id']).json()
    assert calls and path['validation']['cloud_called'] is True
    assert calls[0]['budget']['days']==list(range(7))
    assert '逐字复制每个topics条目的id' in calls[0]['instruction']
    assert run_record['model_applied']==1 and path['model_applied'] is True
    assert any(source['resource_id']==rid for source in path['sources'])
    assert any(task['citations'] for task in path['tasks'])


def test_cloud_fallback_is_visible_when_model_weights_are_invalid(clients,monkeypatch):
    from app.api import models
    activate_cloud(clients,monkeypatch)
    cid,_=classroom(clients);resource(clients,cid);gid=goal(clients,cid)
    monkeypatch.setattr(models,'call_model',lambda config,prompt:{'weights':{}})
    student=clients['student']
    started=student.post(P+f'/goals/{gid}/planning-runs?engine=cloud',headers={'Idempotency-Key':'invalid-weights'})
    assert started.status_code==202,started.text
    run_record=student.get(P+'/runs/'+started.json()['run_id']).json()
    assert run_record['status']=='succeeded' and run_record['model_applied']==0
    path=student.get(P+'/paths/'+run_record['result_id']).json()
    assert path['validation']['cloud_called'] is False and path['model_applied'] is False
    assert path['validation']['model_fallback_code']=='MODEL_WEIGHTS_INVALID'
    assert '格式无效' in path['model_fallback_reason']
    summary=student.get(P+f'/goals/{gid}/learning-plans').json()
    assert summary['runs'][0]['model_applied']==0
    assert summary['runs'][0]['model_fallback_reason']==path['model_fallback_reason']
    assert summary['paths'][0]['model_applied'] is False


def test_cloud_timeout_fallback_records_safe_reason(clients,monkeypatch):
    from app.api import models
    activate_cloud(clients,monkeypatch)
    cid,_=classroom(clients);resource(clients,cid);gid=goal(clients,cid)
    def timeout(config,prompt):
        raise HTTPException(503,{'code':'MODEL_TIMEOUT','message':'模型请求超时'})
    monkeypatch.setattr(models,'call_model',timeout)
    student=clients['student']
    started=student.post(P+f'/goals/{gid}/planning-runs?engine=cloud',headers={'Idempotency-Key':'timeout-fallback'})
    assert started.status_code==202,started.text
    record=student.get(P+'/runs/'+started.json()['run_id']).json()
    assert record['status']=='succeeded' and record['model_applied']==0
    assert record['model_fallback_reason']=='模型请求超时，已按默认规则排期'
    path=student.get(P+'/paths/'+record['result_id']).json()
    assert path['validation']['model_fallback_code']=='MODEL_TIMEOUT'
    assert path['model_fallback_reason']==record['model_fallback_reason']


def test_function_activity_requires_cited_example():
    from app.services.planning import grounded_activity
    assert grounded_activity('functions','函数：def double(n): return n * 2。调用 double(3) 得到 6。')
    assert '片段中已有' not in grounded_activity('functions','def double(n): return n * 2')
    assert grounded_activity('functions','仅有函数标题') is None


def test_recursion_and_stack_activities_require_cited_code():
    from app.services.planning import grounded_activity
    recursion='递归示例：def total(n):\n if n == 0: return 0\n return n + total(n-1)'
    stack='调用栈示例：def b(): return 2\ndef a(): return b()+1'
    assert '基本情况' in grounded_activity('recursion',recursion)
    assert '空栈' in grounded_activity('stack',stack)
    assert grounded_activity('recursion','递归须有基本情况') is None
    assert grounded_activity('recursion','递归示例：def total(n):\n if n == 0: return 0\n return n') is None
    assert grounded_activity('stack','调用栈后进先出') is None
    assert grounded_activity('stack','调用栈示例：def b(): return 2') is None


def test_current_cloud_entry_keeps_unapproved_body_out_of_model_prompt(clients,monkeypatch):
    from app.api import models
    activate_cloud(clients,monkeypatch)
    cid,_=classroom(clients);rid=resource(clients,cid);gid=goal(clients,cid)
    teacher=clients['teacher'];student=clients['student']
    current=teacher.get(P+'/resources/'+rid).json()
    assert teacher.patch(P+'/resources/'+rid,json={
        'version':current['version'],'cloud_allowed':False}).status_code==200
    prompts=[]
    def weights(config,prompt):
        prompts.append(prompt)
        request=json.loads(prompt)
        return {'weights':{topic['id']:100 for topic in request['topics']}}
    monkeypatch.setattr(models,'call_model',weights)
    started=student.post(P+f'/goals/{gid}/planning-runs?engine=cloud',headers={
        'Idempotency-Key':'privacy-current'})
    assert started.status_code==202,started.text
    record=student.get(P+'/runs/'+started.json()['run_id']).json()
    assert record['status']=='succeeded',record
    path=student.get(P+'/paths/'+record['result_id']).json()
    assert any(source['resource_id']==rid for source in path['sources'])
    assert path['validation']['cloud_called'] is True
    assert prompts and current['body'] not in '\n'.join(prompts)


def test_current_cloud_budget_conflict_is_structured(clients,monkeypatch):
    from app.api import models
    activate_cloud(clients,monkeypatch)
    cid,_=classroom(clients);resource(clients,cid);gid=goal(clients,cid)
    def weights(config,prompt):
        request=json.loads(prompt)
        return {'weights':{topic['id']:100 for topic in request['topics']}}
    monkeypatch.setattr(models,'call_model',weights)
    with transaction() as db:
        run(db,"UPDATE budgets SET daily_minutes=10,weekly_minutes=10,days='[0,1,2,3,4,5,6]' WHERE user_id='student'")
    student=clients['student']
    started=student.post(P+f'/goals/{gid}/planning-runs?engine=cloud',headers={
        'Idempotency-Key':'budget-current'})
    assert started.status_code==202,started.text
    record=student.get(P+'/runs/'+started.json()['run_id']).json()
    assert record['status']=='failed' and record['result_id'] is None
    with transaction() as db:
        step=one(db,"SELECT output_summary FROM agent_steps WHERE run_id=:r AND status='failed' ORDER BY rowid DESC LIMIT 1",r=started.json()['run_id'])
    detail=json.loads(step['output_summary'])
    conflict=detail['budget_conflict']
    assert detail['code']=='BUDGET_CONFLICT'
    assert conflict['shortfall_minutes']==conflict['required_minutes']-conflict['available_minutes']>0
    assert conflict['earliest_finish_date']>conflict['due_date']


def test_upload_only_and_bounded_search(clients,monkeypatch):
    from app.api import evidence
    calls=[]
    monkeypatch.setattr(evidence,'search_web',lambda query:calls.append(query) or [])
    student=clients['student']
    assert student.post(P+'/retrieval/supplement',json={'query':'递归','mode':'upload_only'}).json()['rounds']==0
    assert not calls
    result=student.post(P+'/retrieval/supplement',json={'query':'递归','mode':'web_allowed'}).json()
    assert result['rounds']==2 and len(calls)==2 and result['status']=='draft'
    result=student.post(P+'/retrieval/supplement',json={'query':'递归','mode':'web_allowed','nodes':[{'id':'recursion','title':'递归','minutes':0,'question_count':0}]}).json()
    assert result['web_search_executed'] is False and len(calls)==2


def test_authorized_link_import_and_audit_result(clients,monkeypatch):
    from app.api import evidence
    cid,_=classroom(clients);teacher=clients['teacher']
    rid=teacher.post(P+'/resources/links',json={'class_id':cid,'url':'https://example.edu/lesson','title':'递归','description':'课程来源'}).json()['id']
    monkeypatch.setattr(evidence,'fetch_page',lambda url:{'url':url,'title':'递归','body':'递归函数需要终止条件，这是教师授权导入的课程正文。','domain':'example.edu','published_at':None})
    current=teacher.get(P+'/resources/'+rid).json()
    url=P+'/resources/'+rid+'/import-link'
    assert clients['student'].post(url,json={'authorized':True,'version':current['version']}).status_code==403
    assert teacher.post(url,json={'authorized':False,'version':current['version']}).status_code==422
    assert teacher.post(url,json={'authorized':True,'version':current['version']}).status_code==201
    imported=teacher.get(P+'/resources/'+rid).json()
    assert imported['review_status']=='pending'
    assert teacher.post(P+'/resources/'+rid+'/publish').status_code==409
    assert teacher.post(P+'/resources/'+rid+'/review-extraction',json={'version':imported['version'],'body':'递归函数需要终止条件，这是教师授权导入的课程正文。'}).status_code==422
    assert teacher.post(P+'/resources/'+rid+'/review-extraction',json={'version':imported['version'],'body':'递归函数需要终止条件，这是教师授权导入的课程正文。','source_license':'example.edu 授权用于本班教学'}).status_code==200
    assert not clients['student'].post(P+'/retrieval/search',json={'query':'递归'}).json()['results']
    assert teacher.post(P+'/resources/'+rid+'/publish').status_code==200
    assert clients['student'].post(P+'/retrieval/search',json={'query':'递归'}).json()['results']
    assert not clients['student2'].post(P+'/retrieval/search',json={'query':'递归'}).json()['results']
    clients['student'].post(P+'/auth/login',json={'username':'student','password':'bad'})
    logs=clients['admin'].get(P+'/admin/audit?result=failed').json()
    assert logs and all(log['result']=='failed' for log in logs)


@pytest.mark.parametrize('url',['http://127.0.0.1/','http://[::1]/','http://169.254.169.254/','https://user:pass@example.com/','file:///etc/passwd'])
def test_fetch_rejects_private_and_credential_urls(url):
    from app.services.web_evidence import public_target
    with pytest.raises(ValueError):public_target(url)



def test_search_evaluation_is_admin_only(clients,monkeypatch):
    from app.api import evidence
    calls=[]
    monkeypatch.setattr(evidence,'search_web',lambda query: calls.append(query) or [])
    for role in ('student','teacher'):
        assert clients[role].post(P+'/admin/search/evaluate').status_code==403
    assert calls==[]
    assert clients['admin'].post(P+'/admin/search/evaluate').status_code==200
    assert len(calls)==1
def test_web_text_keeps_inline_formula_alt_in_reading_order():
    from app.services.web_evidence import PageText
    page=PageText()
    page.feed('<p>旋转公式<img alt="q p q*">再提取虚部</p>'
              '<template><img alt="隐藏公式"></template><img src="missing.png">')
    assert page.parts==['旋转公式','q p q*','再提取虚部']

def test_web_text_keeps_mathml_radical_and_exponents():
    from app.services.web_evidence import PageText
    page=PageText()
    page.feed('<p>Vector magnitude: <math><msqrt><msup><mi>x</mi><mn>2</mn></msup>'
              '<mo>+</mo><msup><mi>y</mi><mn>2</mn></msup><mo>+</mo>'
              '<msup><mi>z</mi><mn>2</mn></msup></msqrt></math></p>')
    assert page.parts==['Vector magnitude:', '√(x^2+y^2+z^2)']


@pytest.mark.parametrize('change',['withdrawn','new_version'])
def test_cloud_candidate_rejects_changed_source_before_accept(clients,monkeypatch,change):
    from app.api import models
    activate_cloud(clients,monkeypatch)
    cid,_=classroom(clients);rid=resource(clients,cid);gid=goal(clients,cid)
    monkeypatch.setattr(models,'call_model',lambda config,prompt:{'weights':{topic['id']:100 for topic in json.loads(prompt)['topics']}})
    student=clients['student']
    started=student.post(P+f'/goals/{gid}/planning-runs?engine=cloud',headers={'Idempotency-Key':'changed-source'})
    assert started.status_code==202,started.text
    record=student.get(P+'/runs/'+started.json()['run_id']).json()
    assert record['status']=='succeeded',record
    path=student.get(P+'/paths/'+record['result_id']).json()
    assert any(src['resource_id']==rid for src in path['sources'])
    with transaction() as db:
        if change=='withdrawn':run(db,"UPDATE resources SET status='withdrawn',version=version+1 WHERE id=:i",i=rid)
        else:
            from app.core.db import insert,uid,now
            old=one(db,'SELECT v.* FROM resource_versions v JOIN resources r ON r.current_version=v.id WHERE r.id=:i',i=rid)
            new={**old,'id':uid(),'created_at':now()}
            insert(db,'resource_versions',**new)
            run(db,'UPDATE resources SET current_version=:v,version=version+1 WHERE id=:i',v=new['id'],i=rid)
    rejected=student.post(P+'/paths/'+path['id']+'/accept')
    # A withdrawn class resource is hidden by access control; a replaced version conflicts.
    assert rejected.status_code==(404 if change=='withdrawn' else 409),rejected.text
    with transaction() as db:
        assert one(db,"SELECT count(*) n FROM paths WHERE goal_id=:g AND status='active'",g=gid)['n']==0


def test_daily_quiz_guards_recent_low_scores_only():
    from app.services.planning import guarded_weights
    weights={'functions':95,'stack':95,'recursion':95,'more':105}
    feedback={'functions':{'recent_quizzes':[{'score':1/3},{'score':1}]},
              'stack':{'recent_quizzes':[{'score':2/3},{'score':0}]},
              'more':{'recent_quizzes':[{'score':0}]}}
    assert guarded_weights(weights,feedback)=={'functions':100,'stack':95,'recursion':95,'more':105}
    assert weights['functions']==95
