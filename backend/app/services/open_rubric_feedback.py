import os,json
from app.core.db import one
from app.core.security import fail

def sanitize_attempt(db,attempt):
    """Never expose legacy cached scores/feedback for a rubric-bound attempt."""
    if not attempt or not attempt.get('assignment_id'):return attempt
    feedback=feedback_for_attempt(db,attempt)
    if feedback['status']=='legacy':return attempt
    return {**attempt,'score':None,'feedback':[],'open_rubric_feedback':feedback}

def feedback_for_attempt(db,attempt):
    binding=one(db,'SELECT b.* FROM task_open_rubric_bindings b JOIN assignments a ON a.task_id=b.task_id WHERE a.id=:i',i=attempt['assignment_id'])
    if not binding:return {'status':'legacy'}
    if os.getenv('ZHIXING_OPEN_RUBRIC_BINDINGS')!='1':return {'status':'disabled','mastery_updated':False}
    from app.services.open_rubric_publication import validate_publication
    from fastapi import HTTPException
    task=one(db,'SELECT * FROM tasks WHERE id=:i',i=binding['task_id'])
    try:
        if not task:fail(409,'任务不存在')
        validate_publication(db,task,require_enabled=False)
    except HTTPException:
        return {'status':'review_unavailable','mastery_updated':False}
    review=one(db,'SELECT * FROM open_rubric_reviews WHERE rubric_id=:i ORDER BY created_at DESC,rowid DESC LIMIT 1',i=binding['rubric_id'])
    reviewer=one(db,"SELECT id FROM users WHERE id=:i AND status='active' AND role='admin'",i=review['reviewer_id']) if review else None
    rubric=one(db,'SELECT content_hash FROM open_rubric_versions WHERE id=:i',i=binding['rubric_id'])
    if not rubric or not review or not review['approved'] or not reviewer or review['content_hash']!=rubric['content_hash']:
        return {'status':'review_unavailable','mastery_updated':False}
    grade=one(db,'SELECT version,result,created_at FROM open_rubric_grades WHERE attempt_id=:i ORDER BY version DESC LIMIT 1',i=attempt['id'])
    if not grade:return {'status':'pending_review','mastery_updated':False}
    result=json.loads(grade['result'])
    return {'status':'reviewed','version':grade['version'],'earned':result['earned'],
            'maximum':result['maximum'],'created_at':grade['created_at'],'mastery_updated':False}
