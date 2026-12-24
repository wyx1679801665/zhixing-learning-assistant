"""Durable local staging for web evidence used to fill curriculum gaps."""
import hashlib
import json

from app.core.db import audit, dump, insert, now, one, run, uid


def _digest(value):
    return hashlib.sha256((value or '').encode('utf-8')).hexdigest()


def _resource(db, actor_id, source):
    body=(source.get('excerpt') or '').strip()
    url=source['url']
    digest=_digest(body)
    existing=one(db,'''SELECT r.id AS resource_id,v.id AS resource_version_id
        FROM resources r JOIN resource_versions v ON v.resource_id=r.id
        WHERE v.storage_key=:u AND v.hash=:h AND r.owner_id=:actor AND r.scope='private'
        ORDER BY v.created_at DESC LIMIT 1''',u=url,h=digest,actor=actor_id)
    if existing:
        return existing['resource_id'],existing['resource_version_id'],digest
    rid=uid();vid=uid()
    insert(db,'resources',id=rid,owner_id=actor_id,class_id=None,scope='private',
           title=(source.get('title') or '联网补充资料')[:300],
           description='联网检索得到的正文摘录；发布前需核对来源、许可和教学内容。',
           tags=dump(['联网补充','待审核']),source_license='外部公开网页（许可待核实）',
           cloud_allowed=1,kind='text',status='draft',current_version=vid,version=1,created_at=now())
    insert(db,'resource_versions',id=vid,resource_id=rid,filename='web-excerpt.txt',storage_key=url,
           mime='text/plain',bytes=len(body.encode('utf-8')),hash=digest,body=body,
           parse_status='ready',index_status='indexed',error=None,created_at=now(),
           extraction_json=dump({'source_url':url,'provider':source.get('provider','web_search')}),
           review_status='pending')
    if body:
        run(db,'INSERT INTO chunks(resource_id,version_id,body) VALUES (:r,:v,:b)',r=rid,v=vid,b=body)
    return rid,vid,digest


def persist_generated(db, actor_id, goal_id, generated, gap_kind='diagnostic_question', course_id=None):
    """Persist evidence and questions without publishing unreviewed content."""
    stored=[]
    for question in generated:
        evidence=question.pop('_evidence',None)
        skill_id=question.get('skill') or question.get('skill_id')
        skill=one(db,'SELECT id,course_id FROM curriculum_catalog_skills WHERE id=:s',s=skill_id)
        target_course=course_id or (skill['course_id'] if skill else None)
        if course_id and not one(db,'SELECT 1 FROM curriculum_course_skills WHERE course_id=:c AND skill_id=:s',c=course_id,s=skill_id):
            skill=None
        job_id=uid()
        insert(db,'content_gap_jobs',id=job_id,actor_id=actor_id,goal_id=goal_id,
               course_id=target_course,skill_id=skill_id,
               gap_kind=gap_kind,status='drafted' if evidence else 'blocked',
               detail=dump({'source':question.get('source'),'persisted_to_question_bank':bool(skill and evidence)}),created_at=now())
        if not evidence:
            continue
        rid,vid,content_hash=_resource(db,actor_id,evidence)
        candidate=one(db,'SELECT id FROM external_content_candidates WHERE job_id=:j AND canonical_url=:u AND content_hash=:h',j=job_id,u=evidence['url'],h=content_hash)
        if not candidate:
            insert(db,'external_content_candidates',id=uid(),job_id=job_id,canonical_url=evidence['url'],
                   title=evidence.get('title','')[:300],provider=evidence.get('provider','web_search'),
                   content_hash=content_hash,excerpt=evidence.get('excerpt',''),resource_id=rid,
                   resource_version_id=vid,status='local_draft',created_at=now())
        if not skill:
            stored.append({'skill_id':skill_id,'resource_id':rid,'question_version_id':None})
            continue
        if not one(db,'''SELECT id FROM learning_material_links
            WHERE course_id=:c AND skill_id=:s AND resource_version_id=:v''',c=target_course,s=skill_id,v=vid):
            insert(db,'learning_material_links',id=uid(),course_id=target_course,skill_id=skill_id,
                   resource_id=rid,resource_version_id=vid,locator='联网补充正文摘录；待审核发布')
        prompt=question['prompt'].strip()
        duplicate=one(db,'''SELECT v.id FROM learning_question_versions v
            JOIN learning_questions q ON q.id=v.question_id
            WHERE v.course_id=:c AND v.skill_id=:s AND v.phase=:p AND v.prompt=:prompt
              AND q.owner_id=:actor''',
            c=target_course,s=skill_id,p=gap_kind.replace('_question',''),prompt=prompt,actor=actor_id)
        if duplicate:
            stored.append({'skill_id':skill_id,'resource_id':rid,'question_version_id':duplicate['id']})
            continue
        qid=uid();qvid=uid();phase=gap_kind.replace('_question','')
        insert(db,'learning_questions',id=qid,course_id=target_course,owner_id=actor_id,created_at=now())
        source=dump({'kind':'public_reference','title':evidence.get('title'),
                     'url':evidence['url'],'review':'pending'})
        insert(db,'learning_question_versions',id=qvid,question_id=qid,course_id=target_course,
               skill_id=skill_id,version=1,phase=phase,kind='choice',prompt=prompt,
               options=dump(question['options']),answer=int(question['answer']),
               explanation=question['explanation'].strip(),source=source,status='draft',
               reviewer_id=None,created_at=now())
        insert(db,'question_source_citations',question_version_id=qvid,resource_version_id=vid,
               source_url=evidence['url'],locator='联网读取正文摘录',excerpt_hash=content_hash,created_at=now())
        from app.services.curriculum_governance import check_question
        check_question(db,qvid)
        stored.append({'skill_id':skill_id,'resource_id':rid,'question_version_id':qvid})
    if stored:
        audit(db,actor_id,'content_gap_drafts_persisted',goal_id or 'course-bank',detail=dump(stored))
    return stored
