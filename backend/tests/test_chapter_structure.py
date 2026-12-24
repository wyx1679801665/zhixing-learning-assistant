import json
from copy import deepcopy
import pytest
from app.core.db import transaction,insert,run,rows,one,now,dump
from app.services.curriculum_structure import validate,import_structure

P='/api/v1'
A='chapter-a';B='chapter-b'

def seed():
    with transaction() as db:
        for cid in (A,B):insert(db,'curriculum_catalog_courses',id=cid,name=cid,category='test',elective=0,assessment_mode='single_choice',source_basis='合成测试')
        for sid,cid in [('s1',A),('s2',A),('s3',A),('s4',B)]:insert(db,'curriculum_catalog_skills',id=sid,course_id=cid,name='知识点'+sid)
        run(db,'INSERT INTO curriculum_course_skills(course_id,skill_id) VALUES(:c,:s)',c=B,s='s1')

def state(client,cid=A):
    r=client.get(f'{P}/learning/courses/{cid}/chapter-structure');assert r.status_code==200,r.text
    return r.json()

def create(client,title,cid=A):
    r=client.post(f'{P}/admin/learning/courses/{cid}/chapters',json={'title':title,'expected_revision':state(client,cid)['revision']})
    assert r.status_code==201,r.text
    return r.json()['created_chapter_id']

def links(client,chapter,skills,operation='add',cid=A):
    return client.post(f'{P}/admin/learning/courses/{cid}/chapter-links',json={'chapter_id':chapter,'skill_ids':skills,'operation':operation,'expected_revision':state(client,cid)['revision']})

def test_chapter_roundtrip_shared_skills_move_and_unassigned(clients):
    seed();admin=clients['admin'];ch1=create(admin,'函数基础');ch2=create(admin,'递归');other=create(admin,'共享基础',B)
    assert state(admin)['unassigned_skill_ids']==['s1','s2','s3']
    assert links(admin,ch1,['s1','s2']).status_code==200
    assert links(admin,ch2,['s1']).status_code==200
    assert links(admin,other,['s1'],cid=B).status_code==200
    assert links(admin,ch2,['s1']).status_code==200
    assert state(admin)['assigned_skill_count']==2
    for role in ('student','teacher','admin'):
        course=clients[role].get(f'{P}/learning/courses/{A}').json()
        s1=next(s for s in course['skills'] if s['id']=='s1')
        assert s1['chapter_ids']==[ch1,ch2] and s1['chapter_names']==['函数基础','递归']
        assert len(course['skills'])==3
    assert links(admin,ch2,['s1'],operation='move').status_code==200
    assert next(ch for ch in state(admin)['chapters'] if ch['id']==ch1)['skill_ids']==['s2']
    assert state(admin,B)['chapters'][0]['skill_ids']==['s1']
    assert links(admin,ch2,['s1'],operation='remove').status_code==200
    assert state(admin)['unassigned_skill_ids']==['s1','s3']

def test_chapter_order_concurrency_scope_and_permissions(clients):
    seed();admin=clients['admin'];ch1=create(admin,'第一章');before=state(admin);ch2=create(admin,'第二章')
    stale=admin.patch(f'{P}/admin/learning/courses/{A}/chapters/{ch1}',json={'title':'旧页面改名','expected_revision':before['revision']})
    assert stale.status_code==409
    current=state(admin)
    reordered=admin.post(f'{P}/admin/learning/courses/{A}/chapters/reorder',json={'chapter_ids':[ch2,ch1],'expected_revision':current['revision']})
    assert reordered.status_code==200,reordered.text
    assert [ch['position'] for ch in reordered.json()['chapters']]==[0,1]
    assert [ch['id'] for ch in reordered.json()['chapters']]==[ch2,ch1]
    renamed=admin.patch(f'{P}/admin/learning/courses/{A}/chapters/{ch1}',json={'title':'函数与参数','expected_revision':state(admin)['revision']})
    assert renamed.status_code==200
    for role in ('teacher','student'):
        assert clients[role].post(f'{P}/admin/learning/courses/{A}/chapters',json={'title':'越权','expected_revision':state(admin)['revision']}).status_code==403
        assert links(clients[role],ch1,['s1']).status_code==403
    assert links(admin,ch1,['s1','s4']).status_code==422
    assert state(admin)['assigned_skill_count']==0
    other=create(admin,'别课章节',B)
    assert links(admin,other,['s1']).status_code==404
    assert admin.post(f'{P}/admin/learning/courses/{A}/chapters/reorder',json={'chapter_ids':[ch1,ch1],'expected_revision':state(admin)['revision']}).status_code==422
    assert admin.post(f'{P}/admin/learning/courses/{A}/chapters',json={'title':'   ','expected_revision':state(admin)['revision']}).status_code==422
    assert admin.post(f'{P}/admin/learning/courses/{A}/chapters',json={'title':'函数与参数','expected_revision':state(admin)['revision']}).status_code==409

def test_chapter_maintenance_preserves_content_evidence_and_prerequisites(clients):
    seed();admin=clients['admin'];ch1=create(admin,'旧章');ch2=create(admin,'新章')
    with transaction() as db:
        insert(db,'resources',id='res',owner_id='admin',scope='school',title='正文',description='测试',tags='test',source_license='原创',kind='text',status='published',created_at=now())
        insert(db,'resource_versions',id='ver',resource_id='res',filename='test.txt',bytes=6,hash='abc',body='测试正文',parse_status='ready',index_status='indexed',created_at=now())
        run(db,"UPDATE resources SET current_version='ver' WHERE id='res'")
        insert(db,'learning_material_links',id='link',course_id=A,skill_id='s1',resource_id='res',resource_version_id='ver')
        insert(db,'learning_questions',id='q',course_id=A,owner_id='admin',created_at=now())
        insert(db,'learning_question_versions',id='qv',question_id='q',course_id=A,skill_id='s1',version=1,phase='practice',prompt='测试题目？',options='["对","错"]',answer=0,explanation='依据',source='自编',status='published',created_at=now())
        insert(db,'attempts',id='attempt',student_id='student',answers='{}',feedback='[]',status='scored',created_at=now())
        insert(db,'observations',id='obs',attempt_id='attempt',student_id='student',skill='s1',correct=1,sequence=0)
        insert(db,'curriculum_relation_versions',id='rel',payload_hash='test',basis='测试依据',active=1,created_at=now())
        insert(db,'curriculum_skill_prerequisites',version_id='rel',before_id='s1',after_id='s2',kind='required',reason='测试明确依据')
        insert(db,'curriculum_chapter_prerequisites',version_id='rel',before_id=ch1,after_id=ch2,kind='recommended',reason='仅测试删除保护')
        tables=['curriculum_catalog_skills','learning_question_versions','learning_material_links','resources','resource_versions','observations','curriculum_relation_versions','curriculum_skill_prerequisites','curriculum_chapter_prerequisites','curriculum_course_links']
        original={t:rows(db,'SELECT * FROM '+t+' ORDER BY 1') for t in tables}
    assert links(admin,ch1,['s1']).status_code==200
    assert admin.request('DELETE',f'{P}/admin/learning/courses/{A}/chapters/{ch1}',json={'expected_revision':state(admin)['revision']}).status_code==409
    assert links(admin,ch2,['s1'],'move').status_code==200
    assert admin.request('DELETE',f'{P}/admin/learning/courses/{A}/chapters/{ch1}',json={'expected_revision':state(admin)['revision']}).status_code==409
    with transaction() as db:
        assert {t:rows(db,'SELECT * FROM '+t+' ORDER BY 1') for t in tables}==original
        event=one(db,"SELECT detail FROM audit_logs WHERE action='chapter_skills_move'")
        changes=json.loads(event['detail']);assert changes['before']['revision']!=changes['after']['revision']
    empty=create(admin,'可删除空章')
    deleted=admin.request('DELETE',f'{P}/admin/learning/courses/{A}/chapters/{empty}',json={'expected_revision':state(admin)['revision']})
    assert deleted.status_code==200,deleted.text
    assert empty not in [ch['id'] for ch in state(admin)['chapters']]

def test_structure_import_supports_multiple_chapters_and_explicit_course_sharing(tmp_path):
    seed()
    payload={'version':'multi-chapter-test','basis':'合成结构测试','courses':[
        {'id':A,'chapters':[{'id':'a1','title':'函数','position':0,'skill_ids':['s1','s2']},{'id':'a2','title':'递归','position':1,'skill_ids':['s1','s3']}]},
        {'id':B,'chapters':[{'id':'b1','title':'共享基础','position':0,'skill_ids':['s1','s4']}]}],
        'course_edges':[],'chapter_edges':[],'skill_edges':[{'before_id':'s2','after_id':'s3','kind':'required','reason':'测试依据'}],'external_requirements':[]}
    assert len(validate(payload)[1])==4
    path=tmp_path/'structure.json';path.write_text(json.dumps(payload),encoding='utf-8')
    result=import_structure(path);assert result['chapters']==3 and result['skills']==4
    assert import_structure(path)['already_imported']
    bad=deepcopy(payload);bad['courses'][0]['chapters'][0]['skill_ids'].append('s1')
    with pytest.raises(ValueError):validate(bad)
    bad=deepcopy(payload);bad['skill_edges']=[{'before_id':'s3','after_id':'s4','kind':'required','reason':'跨课程未授权'}]
    with pytest.raises(ValueError):validate(bad)
