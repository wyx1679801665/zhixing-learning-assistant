"""Publication gate for opt-in single-question rubric tasks; no mastery policy."""
import os,json,hashlib
from app.core.db import one
from app.core.security import fail
from app.services.quality_open_response_rubric import fingerprint
from app.services.question_scope import matches

def validate_publication(db,task,require_enabled=True):
    binding=one(db,'SELECT * FROM task_open_rubric_bindings WHERE task_id=:i',i=task['id'])
    if not binding:return
    if require_enabled and (os.getenv('ZHIXING_OPEN_RUBRIC_BINDINGS')!='1' or os.getenv('ZHIXING_OPEN_RUBRIC_PUBLICATION')!='1'):
        fail(409,'分维度评分任务发布尚未启用')
    rubric=one(db,'SELECT * FROM open_rubric_versions WHERE id=:i',i=binding['rubric_id'])
    review=one(db,'SELECT * FROM open_rubric_reviews WHERE rubric_id=:i ORDER BY created_at DESC,rowid DESC LIMIT 1',i=binding['rubric_id'])
    reviewer=one(db,"SELECT id FROM users WHERE id=:i AND status='active' AND role='admin'",i=review['reviewer_id']) if review else None
    qs=json.loads(task['questions'])
    if not rubric or not review or not review['approved'] or not reviewer or review['content_hash']!=rubric['content_hash']:
        fail(409,'评分标准审核当前不可用')
    if (task['mode']!='quiz' or len(qs)!=1 or qs[0].get('kind')!='subjective' or qs[0]['id']!=binding['question_id']
        or qs[0]['id']!=rubric['question_id'] or qs[0]['skill']!=rubric['skill_id']
        or hashlib.sha256(qs[0]['prompt'].encode()).hexdigest()!=binding['prompt_hash']
        or binding['prompt_hash']!=rubric['prompt_hash'] or fingerprint(json.loads(rubric['payload']))!=rubric['content_hash']
        or not matches(qs[0],json.loads(rubric['payload']))):
        fail(409,'任务题目与评分标准绑定不一致')
