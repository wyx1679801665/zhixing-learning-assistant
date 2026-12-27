from fastapi import APIRouter,Depends
from sqlalchemy import inspect
from app.core.db import engine,transaction,rows
from app.core.security import current_user,fail
from app.core.security import role
import json
router=APIRouter()

@router.get('/admin/question-candidates')
def question_candidates(user=Depends(current_user)):
    role(user,'admin')
    if not inspect(engine).has_table('question_review_candidates'):fail(503,'待审核题库尚未部署')
    with transaction() as db:
        packs=rows(db,'SELECT id,payload FROM question_source_packs WHERE id!=:pack ORDER BY id',pack="zx-practice-3000")
        items=rows(db,'SELECT id,payload,status FROM question_review_candidates WHERE pack_id!=:pack ORDER BY id',pack="zx-practice-3000")
    return {'packs':[json.loads(p['payload']) for p in packs],
            'items':[{**json.loads(q['payload']),'status':q['status']} for q in items],
            'published_questions':0}

@router.get('/curriculum/catalog')
def catalog(user=Depends(current_user)):
    if not inspect(engine).has_table('curriculum_catalog_courses'):
        fail(503,'课程资料目录尚未部署，请先完成数据库迁移','CATALOG_NOT_DEPLOYED')
    with transaction() as db:
        courses=rows(db,'SELECT * FROM curriculum_catalog_courses ORDER BY elective,year,id')
        for c in courses:
            from app.core.db import one
            c['chapter_count']=one(db,'SELECT count(*) n FROM learning_chapters WHERE course_id=:c',c=c['id'])['n']
            c['assigned_skill_count']=one(db,'SELECT count(DISTINCT m.skill_id) n FROM learning_skill_chapters m JOIN curriculum_course_skills cs ON cs.course_id=m.course_id AND cs.skill_id=m.skill_id WHERE m.course_id=:c',c=c['id'])['n']
            from app.services.course_material_access import visible_materials,imported_course_materials
            visible=visible_materials(db,user,c['id'])+imported_course_materials(db,user,c['id'])
            c['readable_material_count']=len({m['resource_id'] for m in visible if m['kind']!='link'})
            c['parsed_material_count']=len({m['resource_id'] for m in visible if m['kind']!='link' and m['parse_status']=='ready'})
            c['external_material_count']=len({m['resource_id'] for m in visible if m['kind']=='link'})
            c['external_courses']=rows(db,'SELECT * FROM curriculum_course_links WHERE course_id=:c ORDER BY title,id',c=c['id'])
            c['skills']=rows(db,'SELECT s.id,s.name,s.status FROM curriculum_course_skills cs JOIN curriculum_catalog_skills s ON s.id=cs.skill_id WHERE cs.course_id=:c ORDER BY id',c=c['id'])
            c['sources']=rows(db,"SELECT s.id,s.resource_id,s.url,r.title,r.description,s.original_language FROM curriculum_catalog_sources m JOIN public_source_catalog s ON s.id=m.source_id JOIN resources r ON r.id=s.resource_id WHERE m.course_id=:c AND r.status='published' AND r.scope='school' ORDER BY s.id",c=c['id'])
    return {'courses':courses,'scope':'用户指定课程范围，候选知识点待审核','questions_ready':False}
