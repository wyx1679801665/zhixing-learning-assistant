from app.core.db import dump,insert,one,transaction

P='/api/v1'


def test_reviewed_engineering_unit_publishes_complete_course_atomically(clients,monkeypatch):
    questions=[{'phase':phase,'prompt':f'{phase} 光照问题？',
                'options':['计算表面明暗','修改账号'], 'answer':0,
                'explanation':'光照用于计算物体表面的明暗关系。'}
               for phase in ('diagnostic','practice','retest')]
    payload={'addressed_capability':'光照','course':'计算机图形学扩展','chapter':'光照','knowledge':'光照模型',
             'prerequisites':[],'body':'光照模型说明材料、光源与观察方向的关系。'*20,
             'questions':questions}
    with transaction() as db:
        insert(db,'project_goal_proposals',id='publish-proposal',student_id='student',
               description='完成图形渲染工程',mode='cloud',model_config_id=None,
               analysis='{"skills":[],"uncovered_capabilities":["光照"]}',created_at='2026-11-28')
    monkeypatch.setattr('app.services.goal_supplement.model_call',lambda *args:({'units':[payload]},'test-model'))
    assert clients['student'].post(P+'/goals/interpretations/publish-proposal/supplement',
                                   json={'cloud_consent':True}).status_code==201
    unit=clients['admin'].get(P+'/admin/goal-supplement-units').json()[0]
    assert clients['admin'].post(P+'/admin/goal-supplement-units/'+unit['id']+'/publish',
                                 json={'confirmed':True}).status_code==409
    approved=clients['admin'].post(P+'/admin/goal-supplement-units/'+unit['id']+'/review',
                                    json={'approved':True,'comment':'已逐项核对正文、三套题及许可'})
    assert approved.status_code==200,approved.text
    published=clients['admin'].post(P+'/admin/goal-supplement-units/'+unit['id']+'/publish',
                                     json={'confirmed':True,'prerequisite_skill_ids':[]})
    assert published.status_code==200,published.text
    result=published.json()
    assert result['status']=='published' and len(result['question_version_ids'])==3
    course_view=clients['student'].get(P+'/learning/courses/'+result['course_id'])
    assert course_view.status_code==200,course_view.text
    assert course_view.json()['skills'][0]['question_counts']=={'diagnostic':1,'practice':1,'retest':1}
    assert clients['student'].get(P+'/resources/'+result['resource_id']+'/download').status_code==200
    assert clients['admin'].post(P+'/admin/goal-supplement-units/'+unit['id']+'/publish',
                                 json={'confirmed':True}).status_code==409
    with transaction() as db:
        assert one(db,'SELECT COUNT(*) AS n FROM learning_question_versions WHERE course_id=:c AND status=\'published\'',c=result['course_id'])['n']==3
        assert one(db,'SELECT COUNT(*) AS n FROM learning_material_links WHERE course_id=:c AND skill_id=:s',c=result['course_id'],s=result['skill_id'])['n']==1
        assert one(db,'SELECT unit_id FROM goal_supplement_publications WHERE unit_id=:i',i=unit['id'])
    status=clients['student'].get(P+'/goals/interpretations/publish-proposal/supplement').json()['items'][0]
    assert status['published_at'] and status['skill_id']==result['skill_id']
    next_payload={**payload,'knowledge':'材质反射','prerequisites':['光照模型'],
                  'questions':[{**q,'prompt':q['phase']+' 材质反射问题？'} for q in questions]}
    with transaction() as db:
        insert(db,'goal_supplement_units',id='second-unit',proposal_id='publish-proposal',
               student_id='student',ordinal=1,payload=dump(next_payload),status='approved',
               reviewer_id='admin',review_comment='内容已核对',created_at='2026-11-28')
    invalid=clients['admin'].post(P+'/admin/goal-supplement-units/second-unit/publish',
        json={'confirmed':True,'course_id':result['course_id'],'prerequisite_skill_ids':['unknown-skill']})
    assert invalid.status_code==422
    with transaction() as db:
        assert not one(db,"SELECT id FROM curriculum_catalog_skills WHERE name='材质反射'")
    linked=clients['admin'].post(P+'/admin/goal-supplement-units/second-unit/publish',
        json={'confirmed':True,'course_id':result['course_id'],
              'prerequisite_skill_ids':[result['skill_id']]})
    assert linked.status_code==200,linked.text
    with transaction() as db:
        relation=one(db,"SELECT id FROM curriculum_relation_versions WHERE active=1")
        assert one(db,'''SELECT before_id FROM curriculum_skill_prerequisites
            WHERE version_id=:v AND after_id=:s''',v=relation['id'],s=linked.json()['skill_id'])['before_id']==result['skill_id']
