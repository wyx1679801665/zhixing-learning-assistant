import json,hashlib
import logging
from fastapi import APIRouter,Depends
from app.core.db import *
from app.core.security import *
from app.services.learning import actual_events,mastery
from app.services.learner_portrait import portrait, class_average

router=APIRouter()

def protect_class_goals(db,payload,class_id):
    """Apply current goal-sharing permissions to historical presentation."""
    shared={g['id'] for g in rows(db,'SELECT id FROM goals WHERE class_id=:c',c=class_id)}
    for student in payload.get('students',[]):
        context=student.get('learning_context',{})
        context['goals']=[g for g in context.get('goals',[]) if g['id'] in shared]
    return payload

def calculate(db,student,class_id=None):
    args={'u':student};where=''
    if class_id: where=' AND t.class_id=:c';args['c']=class_id
    assignments=rows(db,"SELECT a.*,t.due_at FROM assignments a JOIN tasks t ON t.id=a.task_id WHERE a.student_id=:u AND t.status IN ('published','closed') AND a.status!='cancelled'"+where,**args)
    done=[a for a in assignments if a['status']=='completed']
    overdue=[a for a in assignments if a['status']!='completed' and a['due_at']<now()]
    ontime=[a for a in done if a['first_completed_at'] and a['first_completed_at']<=a['due_at']]
    events=actual_events(db,student,class_id);m=mastery(db,student,class_id)
    pending=one(db,"SELECT count(*) AS n FROM attempts WHERE student_id=:u AND status='pending_review'"+(' AND class_id=:c' if class_id else ''),**args)['n']
    goals=rows(db,"SELECT id,title,status,skills FROM goals WHERE student_id=:u AND status!='archived'"+(' AND class_id=:c' if class_id else ''),**args)
    risks=[]
    if overdue: risks.append({'reason':'任务逾期未交','count':len(overdue),'evidence_ids':[a['id'] for a in overdue],'observed_at':max(a['due_at'] for a in overdue)})
    weak=[s for s,v in m.items() if v['probability']<.45]
    if weak:
        latest=one(db,"SELECT max(a.created_at) AS time FROM attempts a WHERE a.student_id=:u"+(' AND a.class_id=:c' if class_id else ''),**args)
        risks.append({'reason':'有效测验证据低于0.45','skills':weak,'evidence_ids':[m[s]['last_update']['evidence_id'] for s in weak],'observed_at':latest['time']})
    reading=one(db,"SELECT count(*) AS total,coalesce(sum(completed),0) AS completed FROM study_sessions WHERE student_id=:u"+(' AND class_id=:c' if class_id else ''),**args)
    layers={'reading':{'completed':reading['completed'],'total':reading['total']},
            'submission':{'completed':len(done),'assigned':len(assignments)},
            'mastery':{'mastered':sum(v['probability']>=.75 for v in m.values()),'tested':len(m)}}
    learner_portrait=portrait(db,student,class_id,m,events,assignments,done,ontime,goals)
    goals=[{key:goal[key] for key in ('id','title','status')} for goal in goals]
    # Resolve human-readable skill names for presentation: course catalogue
    # first, then the learner's goal graphs (custom topics), then the legacy
    # curated topics. Unknown ids stay untouched and render as-is upstream.
    names={}
    for r in rows(db,'SELECT id,name FROM curriculum_catalog_skills'): names[r['id']]=r['name']
    for g in rows(db,'SELECT nodes FROM graph_versions WHERE owner_id=:u',u=student):
        for n in json.loads(g['nodes']):
            if n.get('name'): names.setdefault(n['id'],n['name'])
    if not class_id:
        from app.services.planning_rules import SKILLS as CURATED
        for s in CURATED: names.setdefault(s['id'],s.get('name',s['id']))
    for skill,item in m.items():
        item['name']=names.get(skill)
    for risk in risks:
        if risk.get('evidence_ids'): risk['evidence_ids']=list(dict.fromkeys(risk['evidence_ids']))
        if risk.get('skills'): risk['skill_names']=[names.get(s,s) for s in risk['skills']]
    return {'portrait':learner_portrait,'query_window':{'kind':'all_time','from':min((e['created_at'] for e in events),default=None),'through':max((e['created_at'] for e in events),default=None)},'progress_layers':layers,'learning_context':{'goals':goals,'class_id':class_id},'learning_behavior':{'actual_minutes':sum(e['minutes'] for e in events),'completed':len(done),'assigned':len(assignments),'completion_rate':len(done)/len(assignments) if assignments else None,'on_time_rate':len(ontime)/len(done) if done else None,'overdue':len(overdue)},'mastery_state':m,'evidence_quality':{'pending_review':pending,'valid_observations':sum(x['evidence_count'] for x in m.values())},'risk_summary':risks,'data_quality':{'status':'current','rules_version':'profile-v1','unknown_is_weak':False}}

def snapshot(db,scope,scope_id,payload,watermark):
    old=one(db,'SELECT * FROM profile_snapshots WHERE scope=:s AND scope_id=:id AND watermark=:w',s=scope,id=scope_id,w=watermark)
    if old: return {**json.loads(old['payload']),'snapshot_id':old['id'],'version':old['version'],'generated_at':old['created_at']}
    v=one(db,'SELECT count(*) AS n FROM profile_snapshots WHERE scope=:s AND scope_id=:id',s=scope,id=scope_id)['n']+1
    id=uid();time=now();insert(db,'profile_snapshots',id=id,scope=scope,scope_id=scope_id,watermark=watermark,payload=dump(payload),version=v,created_at=time)
    return {**payload,'snapshot_id':id,'version':v,'generated_at':time}

@router.get('/learners/me/profile')
@router.get('/learners/me/progress')
def mine(user=Depends(current_user)):
    role(user,'student')
    try:
        with transaction() as db:
            w=one(db,'SELECT watermark FROM users WHERE id=:id',id=user['id'])['watermark']
            payload=calculate(db,user['id'])
            watermark=hashlib.sha256(dump({'source':w,'payload':payload}).encode()).hexdigest()
            result=snapshot(db,'student',user['id'],payload,watermark)
            run(db,"UPDATE profile_refresh_events SET status='processed',snapshot_id=:s,error=NULL,processed_at=:t WHERE student_id=:u AND source_watermark<=:w AND status!='processed'",s=result['snapshot_id'],t=now(),u=user['id'],w=w)
            return result
    except Exception:
        logging.getLogger(__name__).exception('Profile refresh failed for user %s',user['id'])
        with transaction() as db:
            run(db,"UPDATE profile_refresh_events SET status='failed',error='画像刷新失败，可重试',processed_at=:t WHERE student_id=:u AND status='pending'",u=user['id'],t=now())
            old=one(db,"SELECT * FROM profile_snapshots WHERE scope='student' AND scope_id=:u ORDER BY version DESC LIMIT 1",u=user['id'])
        if not old: fail(503,'画像刷新失败，暂无有效历史快照，请稍后重试','PROFILE_UNAVAILABLE')
        payload=json.loads(old['payload'])
        payload['data_quality']={**payload.get('data_quality',{}),'status':'stale','refresh_error':'刷新失败，当前显示上一有效版本'}
        return {**payload,'snapshot_id':old['id'],'version':old['version'],'generated_at':old['created_at']}

@router.put('/learners/me/profile/details')
def update_profile_details(body:dict,user=Depends(current_user)):
    role(user,'student')
    grade=body.get('grade')
    if grade is not None and (type(grade) is not int or grade not in range(1,5)):
        fail(422,'年级须为大一至大四')
    with transaction() as db:
        run(db,"""INSERT INTO learner_profile_details(student_id,grade,updated_at)
            VALUES(:u,:g,:t) ON CONFLICT(student_id) DO UPDATE SET grade=:g,updated_at=:t""",
            u=user['id'],g=grade,t=now())
        touch(db,user['id'])
    return {'grade':grade}


@router.put('/learners/me/profile/shares/{class_id}')
def update_portrait_share(class_id:str,body:dict,user=Depends(current_user)):
    role(user,'student')
    enabled=body.get('enabled')
    if type(enabled) is not bool:
        fail(422,'请选择是否共享')
    with transaction() as db:
        if not one(db,"SELECT 1 FROM memberships WHERE class_id=:c AND user_id=:u AND status='active'",c=class_id,u=user['id']):
            fail(404,'当前账号不属于该班级')
        if enabled:
            run(db,"INSERT OR IGNORE INTO class_portrait_shares VALUES(:c,:u,:t)",c=class_id,u=user['id'],t=now())
        else:
            run(db,"DELETE FROM class_portrait_shares WHERE class_id=:c AND student_id=:u",c=class_id,u=user['id'])
        audit(db,user['id'],'learner_portrait_share_changed',class_id,dump({'enabled':enabled}))
    return {'enabled':enabled}


@router.get('/learners/me/profile/refresh-events')
def refresh_events(user=Depends(current_user)):
    role(user,'student')
    with transaction() as db:
        return rows(db,'SELECT id,source_watermark,status,snapshot_id,error,created_at,processed_at FROM profile_refresh_events WHERE student_id=:u ORDER BY source_watermark DESC LIMIT 50',u=user['id'])

@router.post('/learners/me/profile/refresh')
def retry_refresh(user=Depends(current_user)):
    return mine(user)

@router.get('/learners/me/profile/history')
def history(user=Depends(current_user)):
    role(user,'student')
    with transaction() as db:
        return rows(db,"SELECT id,version,created_at,payload FROM profile_snapshots WHERE scope='student' AND scope_id=:u ORDER BY version DESC LIMIT 50",u=user['id'])

def today_study_time(db, student_id):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    budget = one(db, 'SELECT timezone FROM budgets WHERE user_id=:u', u=student_id)
    timezone = budget['timezone'] if budget else 'Asia/Shanghai'
    day = datetime.now(ZoneInfo(timezone)).date().isoformat()
    entry = one(db, """SELECT minutes,version FROM personal_study_time
        WHERE student_id=:u AND local_date=:d""", u=student_id, d=day)
    return {'date': day, 'timezone': timezone, **(entry or {'minutes': 0, 'version': 0})}


@router.get('/learning-records/time-summary')
def study_time_summary(user=Depends(current_user)):
    from datetime import date, datetime, timedelta
    from zoneinfo import ZoneInfo

    role(user, 'student')
    with transaction() as db:
        today = today_study_time(db, user['id'])
        timezone = ZoneInfo(today['timezone'])
        day = date.fromisoformat(today['date'])
        first = day.replace(day=1)
        previous = (first - timedelta(days=1)).replace(day=1)
        monday = day - timedelta(days=day.weekday())
        totals = {}
        for event in actual_events(db, user['id']):
            local_date = event.get('local_date') or datetime.fromisoformat(event['created_at']).astimezone(timezone).date().isoformat()
            if previous.isoformat() <= local_date <= today['date']:
                totals[local_date] = totals.get(local_date, 0) + event['minutes']
    records = [{'date': key, 'minutes': totals[key]} for key in sorted(totals, reverse=True)]
    return {
        'today': totals.get(today['date'], 0),
        'week': sum(value for key, value in totals.items() if key >= monday.isoformat()),
        'month': sum(value for key, value in totals.items() if key >= first.isoformat()),
        'months': [
            {'month': start.strftime('%Y-%m'), 'days': [row for row in records if row['date'].startswith(start.strftime('%Y-%m'))]}
            for start in (first, previous)
        ],
    }


@router.get('/learning-records/today-time')
def get_today_study_time(user=Depends(current_user)):
    role(user, 'student')
    with transaction() as db:
        return today_study_time(db, user['id'])


@router.put('/learning-records/today-time')
def save_today_study_time(body: dict, user=Depends(current_user)):
    role(user, 'student')
    minutes, version = body.get('minutes'), body.get('version')
    if type(minutes) is not int or not 0 <= minutes <= 1440 or type(version) is not int:
        fail(422, '学习时长必须是0至1440的整数分钟')
    with transaction() as db:
        state = today_study_time(db, user['id'])
        if state['date'] != body.get('date'):
            fail(409, '学习日期已切换，请重新读取今天的记录')
        if state['minutes'] == minutes:
            return state
        if state['version'] != version:
            fail(409, '今天的记录已修改，请重新读取后再保存')
        if version:
            run(db, """UPDATE personal_study_time SET minutes=:m,version=version+1
                WHERE student_id=:u AND local_date=:d""", m=minutes, u=user['id'], d=state['date'])
        else:
            insert(db, 'personal_study_time', student_id=user['id'], local_date=state['date'],
                   minutes=minutes, created_at=now())
        touch(db, user['id'])
        return {**state, 'minutes': minutes, 'version': version+1}


@router.get('/learning-records')
def records(start:str='',end:str='',class_id:str='',goal_id:str='',resource_id:str='',task_id:str='',source:str='',page:int=1,user=Depends(current_user)):
    from datetime import date,timedelta
    role(user,'student')
    if page<1: fail(422,'页码必须为正数')
    if source not in ('','reading','assessment','checkin'): fail(422,'记录类型无效')
    try:
        lo=date.fromisoformat(start).isoformat() if start else ''
        hi=(date.fromisoformat(end)+timedelta(days=1)).isoformat() if end else ''
    except ValueError: fail(422,'日期格式无效')
    if lo and hi and lo>=hi: fail(422,'开始日期不能晚于结束日期')
    params={'u':user['id'],'offset':max(page-1,0)*50}
    conditions=[]
    if lo: conditions.append('x.created_at>=:lo');params['lo']=lo
    if hi: conditions.append('x.created_at<:hi');params['hi']=hi
    if class_id: conditions.append('x.class_id=:class_id');params['class_id']=class_id
    if goal_id: conditions.append('x.goal_id=:goal_id');params['goal_id']=goal_id
    if resource_id: conditions.append('x.resource_id=:resource_id');params['resource_id']=resource_id
    if task_id: conditions.append('x.task_id=:task_id');params['task_id']=task_id
    suffix=''.join(' AND '+c for c in conditions)
    queries={
      'study_sessions':("SELECT s.*,r.title,NULL AS goal_id,NULL AS task_id FROM study_sessions s JOIN resources r ON r.id=s.resource_id",'reading'),
      'attempts':('SELECT at.*,a.task_id,NULL AS resource_id FROM attempts at LEFT JOIN assignments a ON a.id=at.assignment_id','assessment'),
      'checkins':('SELECT c.*,p.goal_id,g.class_id,NULL AS resource_id,NULL AS task_id FROM checkins c JOIN paths p ON p.id=c.path_id JOIN goals g ON g.id=p.goal_id','checkin')}
    result={}
    with transaction() as db:
        for key,(query,kind) in queries.items():
            result[key]=rows(db,'SELECT * FROM ('+query+') x WHERE x.student_id=:u'+suffix+' ORDER BY x.created_at DESC LIMIT 50 OFFSET :offset',**params) if not source or source==kind else []
        from app.services.open_rubric_feedback import sanitize_attempt
        result['attempts']=[sanitize_attempt(db,attempt) for attempt in result['attempts']]
    return {**result,'page':max(page,1),'page_size':50,'timezone':'UTC','message':'日期范围按记录UTC日期筛选，每类独立分页'}

def current_classroom(id:str,user):
    role(user,'teacher')
    with transaction() as db:
        c=class_access(db,user,id)
        students=rows(db,"SELECT u.id,u.name,u.watermark FROM users u JOIN memberships m ON m.user_id=u.id WHERE m.class_id=:c AND m.status='active' AND u.role='student' AND u.status='active' ORDER BY u.name,u.id",c=id)
        projections=[{'student_id':s['id'],'name':s['name'],**calculate(db,s['id'],id)} for s in students]
        assigned=sum(p['learning_behavior']['assigned'] for p in projections);done=sum(p['learning_behavior']['completed'] for p in projections)
        payload={'class_scope':c,'students':projections,'portrait_average':class_average(projections),'task_metrics':{'assigned':assigned,'completed':done,'completion_rate':done/assigned if assigned else None},'learning_time':sum(p['learning_behavior']['actual_minutes'] for p in projections),'risk_students':sum(bool(p['risk_summary']) for p in projections),'data_quality':{'status':'current','evidence_students':sum(bool(p['mastery_state']) for p in projections)}}
        # Include time buckets because overdue status changes even without a write event.
        distribution={}
        for student in projections:
            for skill,value in student['mastery_state'].items():
                item=distribution.setdefault(skill,{'tested':0,'mastered':0,'weak':0})
                item['tested']+=1
                item['mastered']+=int(value['probability']>=.75)
                item['weak']+=int(value['probability']<.45)
        payload['mastery_distribution']=distribution
        payload['query_window']='all_time'
        w=hashlib.sha256(dump({'students':students,'class_version':c['version'],'hour':now()[:13],'payload':payload}).encode()).hexdigest()
        result=snapshot(db,'class',id,payload,w)
        shared={r['student_id'] for r in rows(db,'SELECT student_id FROM class_portrait_shares WHERE class_id=:c',c=id)}
        for member in result['students']:
            if member['student_id'] in shared:
                personal=calculate(db,member['student_id'])['portrait']
                member['shared_portrait']={key:personal[key] for key in ('scores','evidence')}
        result['portrait_average']=class_average([
            {'portrait': member.get('shared_portrait', member['portrait'])}
            for member in result['students']
        ])
        return result

@router.get('/teacher/classes/{id}/profile')
def classroom(id:str,user=Depends(current_user)):
    role(user,'teacher')
    with transaction() as db: class_access(db,user,id)
    try:
        return current_classroom(id,user)
    except Exception:
        logging.getLogger(__name__).exception('Class profile refresh failed')
        with transaction() as db:
            old=one(db,"SELECT * FROM profile_snapshots WHERE scope='class' AND scope_id=:id ORDER BY version DESC LIMIT 1",id=id)
        if not old: fail(503,'班级画像暂无有效快照，请稍后重试','CLASS_PROFILE_UNAVAILABLE')
        with transaction() as db:
            payload=protect_class_goals(db,json.loads(old['payload']),id)
        payload['data_quality']={**payload.get('data_quality',{}),'status':'stale','refresh_error':'刷新失败，显示上一有效版本'}
        return {**payload,'snapshot_id':old['id'],'version':old['version'],'generated_at':old['created_at']}

@router.get('/teacher/classes/{id}/profile/history')
def class_history(id:str,user=Depends(current_user)):
    role(user,'teacher')
    with transaction() as db:
        class_access(db,user,id)
        history=rows(db,"SELECT id,version,payload,created_at FROM profile_snapshots WHERE scope='class' AND scope_id=:id ORDER BY version DESC LIMIT 50",id=id)
        for item in history:
            item['payload']=dump(protect_class_goals(db,json.loads(item['payload']),id))
        return history

@router.get('/teacher/classes/{id}/students/{student}/profile')
def projection(id:str,student:str,user=Depends(current_user)):
    role(user,'teacher')
    with transaction() as db:
        class_access(db,user,id)
        if not one(db,"SELECT 1 FROM memberships WHERE class_id=:c AND user_id=:u AND status='active'",c=id,u=student): fail(404,'该学生不属于本班')
        return calculate(db,student,id)
