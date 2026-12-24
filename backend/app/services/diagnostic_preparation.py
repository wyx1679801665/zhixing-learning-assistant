"""Durable owner-scoped preparation jobs. Never submits student answers."""
from fastapi import HTTPException
from app.core.db import transaction,one,run,insert,uid,now
from app.core.security import goal_access,fail

def start(goal_id,user):
    with transaction() as db:
        goal=goal_access(db,user,goal_id)
        if goal['status']=='archived':fail(409,'目标已归档')
        existing=one(db,"SELECT * FROM diagnostic_preparations WHERE goal_id=:g AND goal_version=:v AND status IN ('queued','running')",g=goal_id,v=goal['version'])
        if existing:return existing
        ident=uid()
        insert(db,'diagnostic_preparations',id=ident,goal_id=goal_id,student_id=user['id'],goal_version=goal['version'],status='queued',created_at=now(),updated_at=now())
        return one(db,'SELECT * FROM diagnostic_preparations WHERE id=:i',i=ident)

def read(ident,user):
    with transaction() as db:
        job=one(db,'SELECT * FROM diagnostic_preparations WHERE id=:i AND student_id=:u',i=ident,u=user['id'])
        if not job:fail(404,'诊断准备任务不存在')
        goal=goal_access(db,user,job['goal_id'])
        if goal['version']!=job['goal_version'] or goal['status']=='archived':
            job={**job,'status':'invalidated','diagnosis_id':None,'message':'目标已变化，请重新准备'}
        return job

def drain_once():
    with transaction() as db:
        job=one(db,"SELECT * FROM diagnostic_preparations WHERE status='queued' ORDER BY created_at LIMIT 1")
        if not job:return
        user=one(db,"SELECT * FROM users WHERE id=:i AND status='active'",i=job['student_id'])
        goal=one(db,'SELECT * FROM goals WHERE id=:i',i=job['goal_id'])
        if not user or not goal or goal['version']!=job['goal_version'] or goal['status']=='archived':
            run(db,"UPDATE diagnostic_preparations SET status='invalidated',message='目标或账号已变化，请重新准备',updated_at=:t WHERE id=:i",t=now(),i=job['id']);return
        run(db,"UPDATE diagnostic_preparations SET status='running',updated_at=:t WHERE id=:i",t=now(),i=job['id'])
    try:
        from app.api.goals import diagnose
        from app.services.planning_rules import graph_snapshot
        from app.services.diagnostic_candidate_cache import scope
        with transaction() as db:
            _,graph_version=graph_snapshot(db,job['goal_id'])
        with scope(goal,user,graph_version):
            result=diagnose(job['goal_id'],user)
        status='ready';diagnosis=result['id'];code=None;message='诊断已准备好'
    except HTTPException as exc:
        detail=exc.detail if isinstance(exc.detail,dict) else {}
        status='blocked';diagnosis=None;code=detail.get('code','DIAGNOSTIC_PREPARATION_FAILED')
        message=detail.get('message',str(exc.detail))
    except Exception:
        import logging
        logging.getLogger(__name__).exception('Diagnostic preparation failed: %s',job['id'])
        status='failed';diagnosis=None;code='DIAGNOSTIC_INTERNAL_ERROR';message='准备过程发生异常，请联系管理员并提供任务编号'
    with transaction() as db:
        run(db,'UPDATE diagnostic_preparations SET status=:s,diagnosis_id=:d,error_code=:c,message=:m,updated_at=:t WHERE id=:i',s=status,d=diagnosis,c=code,m=message,t=now(),i=job['id'])
