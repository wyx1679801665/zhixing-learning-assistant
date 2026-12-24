import json
from datetime import datetime,timedelta,timezone
from app.core.db import transaction,one,audit,insert,now,uid,run

URL='/api/v1/admin/audit/readable'

def fixture(clients):
    teacher=clients['teacher']
    cid=teacher.post('/api/v1/classes',json={'name':'审计名称测试班'}).json()['id']
    response=teacher.post('/api/v1/teacher/tasks',json={'class_id':cid,'title':'递归学习总结','description':'合成测试',
        'mode':'text','minutes':5,'due_at':(datetime.now(timezone.utc)+timedelta(days=5)).isoformat()})
    assert response.status_code==201,response.text
    tid=response.json()['id']
    with transaction() as db:
        run(db,"UPDATE users SET name='张老师' WHERE id='teacher'")
        audit(db,'teacher','task_draft_updated',tid,'api_key=DO_NOT_EXPOSE_PRIVATE_TOKEN')
    return cid,tid

def test_readable_audit_names_filters_details_and_read_only(clients):
    cid,tid=fixture(clients)
    with transaction() as db:
        before=one(db,'SELECT COUNT(*) n FROM audit_logs')['n']
    result=clients['admin'].get(URL,params={'actor':'张老师','target':'递归学习','category':'task','action':'修改任务'} )
    assert result.status_code==200,result.text
    data=result.json()
    assert data['total']==1 and len(data['items'])==1
    item=data['items'][0]
    assert item['actor_label']=='张老师' and item['actor_role_label']=='教师' and item['actor_username']=='teacher'
    assert item['action_label']=='修改任务草稿' and item['target_label']=='递归学习总结'
    assert item['target_id']==tid and item['class_name']=='审计名称测试班'
    assert item['target_name_basis']=='current' and item['display_result']=='success'
    assert 'DO_NOT_EXPOSE' not in result.text and 'api_key' not in result.text and 'detail' not in item
    with transaction() as db:
        assert one(db,'SELECT COUNT(*) n FROM audit_logs')['n']==before
        assert one(db,"SELECT detail FROM audit_logs WHERE action='task_draft_updated' AND target_id=:i",i=tid)['detail']=='api_key=DO_NOT_EXPOSE_PRIVATE_TOKEN'
    assert clients['admin'].get(URL,params={'actor':"' OR 1=1 --"}).json()['total']==0
    invite=clients['teacher'].post(f'/api/v1/classes/{cid}/invites',json={'max_uses':2}).json()
    inv=clients['admin'].get(URL,params={'action':'invite_created','target':'审计名称测试班'}).json()['items'][0]
    assert inv['target_label']=='审计名称测试班' and inv['target_type_label']=='班级邀请码'
    assert invite['code'] not in json.dumps(inv,ensure_ascii=False)
    legacy=clients['admin'].get('/api/v1/admin/audit',params={'actor_id':'teacher','target_id':tid,'action':'task_draft_updated'}).json()
    assert isinstance(legacy,list) and legacy[0]['target_id']==tid
    assert clients['admin'].get(URL,params={'actor':'student','target':tid}).json()['items']==[]

def test_queued_system_missing_actor_and_unknown_actions(clients):
    cid,tid=fixture(clients)
    goal=uid()
    with transaction() as db:
        insert(db,'goals',id=goal,student_id='student',title='Python 学习目标',skills='[]',weekly_minutes=300,due_date='2027-01-01',class_id=cid,created_at=now())
        audit(db,'student','system_replan_preview_queued',goal,'private_model_response')
        audit(db,'missing-account','future_custom_action','deleted-object',json.dumps({'password':'DO_NOT_LEAK'}))
        audit(db,None,'request_failed','/api/v1/example','403',result='failed')
    admin=clients['admin']
    queued=admin.get(URL,params={'result':'queued','target':'Python'}).json()['items'][0]
    assert queued['actor_label']=='系统自动执行' and queued['actor_username']=='student'
    assert queued['result_label']=='已加入队列' and queued['display_result']=='queued'
    assert not admin.get(URL,params={'result':'success','target':goal}).json()['items']
    unknown_response=admin.get(URL,params={'action':'future_custom_action'})
    unknown=unknown_response.json()['items'][0]
    assert unknown['actor_label']=='历史账号' and unknown['action_label']=='未识别操作'
    assert unknown['target_name_basis']=='unavailable' and 'deleted-object' not in unknown['target_label']
    assert 'DO_NOT_LEAK' not in unknown_response.text
    failed=admin.get(URL,params={'action':'request_failed','result':'failed'}).json()['items'][0]
    assert failed['actor_label']=='未登录访问者' and failed['detail_summary']=='HTTP 403'

def test_readable_audit_paging_dates_and_permissions(clients):
    _,tid=fixture(clients)
    with transaction() as db:
        for _ in range(6):audit(db,'teacher','task_draft_updated',tid)
    admin=clients['admin']
    params={'action':'task_draft_updated','page_size':3}
    first=admin.get(URL,params=params).json()
    second=admin.get(URL,params={**params,'page':2}).json()
    assert first['total']==7 and len(first['items'])==3 and first['has_next']
    assert not {r['id'] for r in first['items']}&{r['id'] for r in second['items']}
    assert admin.get(URL,params={**params,'page':3}).json()['has_next'] is False
    assert admin.get(URL,params={'start_at':'2999-01-01T00:00:00+00:00'}).json()['items']==[]
    for bad in [{'page':0},{'page_size':101},{'category':'invalid'},{'result':'invalid'},{'start_at':'2026-01-01'},{'start_at':'bad'}, {'start_at':'2027-01-01T00:00:00+00:00','end_at':'2026-01-01T00:00:00+00:00'}]:
        assert admin.get(URL,params=bad).status_code==422,bad
    assert clients['student'].get(URL).status_code==403
    assert clients['teacher'].get(URL).status_code==403
