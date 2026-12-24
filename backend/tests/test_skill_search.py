from test_chapter_structure import seed,create,links,state,A,B,P
from app.core.db import transaction,insert


def test_search_shared_skill_keeps_all_ordered_placements(clients):
    seed();admin=clients['admin']
    first=create(admin,'函数基础');second=create(admin,'递归进阶');other=create(admin,'共享基础',B)
    assert links(admin,first,['s1']).status_code==200
    assert links(admin,second,['s1']).status_code==200
    assert links(admin,other,['s1'],cid=B).status_code==200
    for role in ('teacher','student','admin'):
        response=clients[role].get(P+'/curriculum/skills/search',params={'q':'s1'})
        assert response.status_code==200
        found=response.json()['skills'];assert len(found)==1
        assert found[0]['id']=='s1' and found[0]['course']==A
        courses={c['id']:c for c in found[0]['courses']}
        assert [ch['name'] for ch in courses[A]['chapters']]==['函数基础','递归进阶']
        assert [ch['name'] for ch in courses[B]['chapters']]==['共享基础']
    assert [s['id'] for s in admin.get(P+'/curriculum/skills/search',params={'q':'递归进阶'}).json()['skills']]==['s1']
    assert links(admin,second,['s1'],'remove').status_code==200
    assert admin.get(P+'/curriculum/skills/search',params={'q':'递归进阶'}).json()['skills']==[]


def test_search_course_unassigned_and_rename_are_current(clients):
    seed();admin=clients['admin'];chapter=create(admin,'旧标题')
    assert links(admin,chapter,['s2']).status_code==200
    result=admin.get(P+'/curriculum/skills/search',params={'q':A}).json()['skills']
    assert {s['id'] for s in result}=={'s1','s2','s3'}
    assert next(s for s in result if s['id']=='s3')['courses'][0]['chapters']==[]
    renamed=admin.patch(f'{P}/admin/learning/courses/{A}/chapters/{chapter}',json={'title':'新标题','expected_revision':state(admin)['revision']})
    assert renamed.status_code==200
    assert admin.get(P+'/curriculum/skills/search',params={'q':'旧标题'}).json()['skills']==[]
    assert [s['id'] for s in admin.get(P+'/curriculum/skills/search',params={'q':'新标题'}).json()['skills']]==['s2']
    assert admin.get(P+'/curriculum/skills/search',params={'q':"' OR 1=1 --"}).json()['skills']==[]


def test_exact_id_lookup_is_not_lost_in_fifty_result_limit(clients):
    seed()
    with transaction() as db:
        for number in range(55):
            insert(db,'curriculum_catalog_skills',id=f'prefix-s1-{number:02}',course_id=A,name='重复候选')
    found=clients['teacher'].get(P+'/curriculum/skills/search',params={'q':'s1'}).json()['skills']
    assert len(found)==50 and found[0]['id']=='s1'
    assert len({s['id'] for s in found})==50
