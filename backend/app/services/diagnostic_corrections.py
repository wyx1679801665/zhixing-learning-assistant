"""Explicit question-level evidence exclusion without rewriting submitted papers."""
import json
from app.core.db import transaction,one,rows,run,insert,uid,now,dump,audit
from app.core.security import fail
from app.services.learning import mastery,save_mastery


def exclude(diagnosis_id,question_reasons,reviewer):
    with transaction() as db:
        d=one(db,'SELECT * FROM diagnoses WHERE id=:i',i=diagnosis_id)
        if not d or not d['attempt_id']:fail(409,'需要已提交试卷')
        questions=json.loads(d['questions']);identities={q['id'] for q in questions}
        if not question_reasons or set(question_reasons)-identities:fail(422,'题目不属于试卷')
        for index,q in enumerate(questions):
            if q['id'] not in question_reasons:continue
            reason=question_reasons[q['id']]
            if not isinstance(reason,str) or not reason.strip():fail(422,'请说明排除原因')
            observations=rows(db,'SELECT id FROM observations WHERE attempt_id=:a AND sequence=:s',a=d['attempt_id'],s=index)
            if len(observations)!=1:fail(409,'历史证据映射不唯一，需人工核对')
            run(db,'INSERT OR IGNORE INTO observation_exclusions(observation_id,reason,reviewer_id,created_at) VALUES(:o,:r,:u,:t)',o=observations[0]['id'],r=reason,u=reviewer['id'],t=now())
        save_mastery(db,d['student_id'])
        audit(db,reviewer['id'],'diagnostic_question_evidence_excluded',diagnosis_id,dump(question_reasons))
        return mastery(db,d['student_id'])
