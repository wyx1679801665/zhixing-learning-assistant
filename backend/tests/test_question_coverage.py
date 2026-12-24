from app.core.db import transaction,run
from app.api.learning_catalog import available_questions

def test_question_coverage_is_admin_only_and_has_three_phases(clients):
    with transaction() as db:
        run(db,"INSERT INTO curriculum_catalog_courses VALUES ('coverage-course','覆盖课程',1,'test',0,'quiz','published','test')")
        run(db,"INSERT INTO curriculum_catalog_skills VALUES ('coverage-skill','coverage-course','覆盖知识点','approved')")
        for status,phase in [('published','diagnostic'),('draft','practice'),('disabled','retest')]:
            ident='coverage-'+phase
            run(db,"INSERT INTO learning_questions VALUES (:i,'coverage-course','teacher','now')",i=ident)
            run(db,"""INSERT INTO learning_question_versions
                (id,question_id,course_id,skill_id,version,phase,prompt,options,answer,explanation,source,status,created_at)
                VALUES (:i,:i,'coverage-course','coverage-skill',1,:p,'题干','[\"甲\",\"乙\"]',0,'解析','自编',:s,'now')""",i=ident,p=phase,s=status)
        run(db,"""INSERT INTO learning_question_versions
            (id,question_id,course_id,skill_id,version,phase,prompt,options,answer,explanation,source,status,created_at)
            VALUES ('coverage-diagnostic-v2','coverage-diagnostic','coverage-course','coverage-skill',2,
            'diagnostic','新版题干','[\"甲\",\"乙\"]',0,'解析','自编','disabled','now')""")
        assert available_questions(db,{'id':'student'},'coverage-course','coverage-skill','diagnostic')==[]
        run(db,"""INSERT INTO learning_question_versions
            (id,question_id,course_id,skill_id,version,phase,prompt,options,answer,explanation,source,status,created_at)
            VALUES ('coverage-retest-v2','coverage-retest','coverage-course','coverage-skill',2,
            'retest','修订草稿','[\"甲\",\"乙\"]',0,'解析','自编','draft','now')""")
    path='/api/v1/admin/learning/question-coverage'
    assert clients['teacher'].get(path).status_code==403
    response=clients['admin'].get(path)
    assert response.status_code==200,response.text
    items=response.json()['items']
    assert isinstance(items,list)
    selected=next(i for i in items if i['skill_id']=='coverage-skill')
    assert selected['counts']['diagnostic']['published']==0
    assert selected['counts']['diagnostic']['disabled']==1
    assert selected['counts']['practice']['draft']==1
    assert selected['counts']['retest']['disabled']==1
    assert selected['counts']['retest']['draft']==1
    for item in items:
        assert set(item['counts'])=={'diagnostic','practice','retest'}
        for counts in item['counts'].values():
            assert set(counts)=={'published','draft','disabled'}
