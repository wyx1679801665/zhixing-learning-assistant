from app.core.db import transaction,rows,insert,run,now
from test_chapter_structure import seed,A

P='/api/v1/admin/curriculum/prerequisites'

def change(**patch):
    return {**dict(level='skill',operation='add',before_id='s1',after_id='s2',kind='required',reason='合成测试教学依据'),**patch}

def save(admin,body):
    preview=admin.post(P+'/preview',json=body)
    assert preview.status_code==200,preview.text
    p=preview.json()
    result=admin.post(P+'/commit',json={**body,'expected_version':p['base_version'],'preview_token':p['preview_token']})
    assert result.status_code==201,result.text
    return result.json()

def test_preview_versions_update_disable_and_stale_guard(clients):
    seed();admin=clients['admin'];body=change()
    with transaction() as db:before=rows(db,'SELECT * FROM curriculum_relation_versions')
    p=admin.post(P+'/preview',json=body).json()
    with transaction() as db:assert rows(db,'SELECT * FROM curriculum_relation_versions')==before
    first=save(admin,body)
    assert admin.post(P+'/commit',json={**body,'expected_version':p['base_version'],'preview_token':p['preview_token']}).status_code==409
    second=save(admin,change(operation='update',kind='recommended',reason='调整为建议基础'))
    save(admin,change(operation='disable',reason='停用合成测试关系'))
    with transaction() as db:
        versions=rows(db,'SELECT * FROM curriculum_relation_versions')
        assert len(versions)==3 and sum(v['active'] for v in versions)==1
        assert rows(db,'SELECT * FROM curriculum_skill_prerequisites WHERE version_id=:v',v=first['id'])[0]['kind']=='required'
        assert rows(db,'SELECT * FROM curriculum_skill_prerequisites WHERE version_id=:v',v=second['id'])[0]['kind']=='recommended'
    listing=admin.get('/api/v1/admin/curriculum/prerequisite-maintenance',params={'level':'skill','course_id':A}).json()
    assert listing['edges']==[] and listing['history'][0]['change']['operation']=='disable'

def test_hard_cycles_soft_warnings_permissions_and_combined_cycle(clients):
    seed();admin=clients['admin']
    save(admin,change())
    reverse=change(before_id='s2',after_id='s1')
    assert admin.post(P+'/preview',json=reverse).status_code==409
    soft={**reverse,'kind':'recommended'}
    p=admin.post(P+'/preview',json=soft)
    assert p.status_code==200 and p.json()['warnings']
    for who in ('teacher','student'):
        assert clients[who].post(P+'/preview',json=soft).status_code==403
    assert admin.post(P+'/preview',json=change(before_id='s4')).status_code==422
    assert admin.post(P+'/preview',json=change(before_id='s1',after_id='s1')).status_code==422

def test_impact_preserves_goal_and_directory_changes_expire_preview(clients):
    seed();admin=clients['admin'];body=change()
    with transaction() as db:
        insert(db,'goals',id='affected',student_id='student',title='隔离学习目标',skills='["catalog:s2"]',weekly_minutes=300,due_date='2027-01-01',created_at=now())
        before=rows(db,'SELECT * FROM goals')
    p=admin.post(P+'/preview',json=body).json()
    assert p['impact']['possible_goal_count']==1
    assert '隔离学习目标' not in str(p)
    with transaction() as db:run(db,"UPDATE curriculum_catalog_skills SET name='改名后知识点' WHERE id='s1'")
    assert admin.post(P+'/commit',json={**body,'expected_version':p['base_version'],'preview_token':p['preview_token']}).status_code==409
    save(admin,body)
    with transaction() as db:assert rows(db,'SELECT * FROM goals')==before
