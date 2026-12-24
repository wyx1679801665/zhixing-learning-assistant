"""Opt-in binding only. Rubric approval and grading are not exposed here."""
import os,json,hashlib
from fastapi import APIRouter,Depends,Header
from app.core.db import transaction,one,rows,insert,now,audit,uid,dump,run,touch
from app.core.security import current_user,role,class_access,fail
from app.services.quality_open_response_rubric import fingerprint
from app.services.question_scope import context, matches as scope_matches, validate_scope

router=APIRouter()


@router.get('/admin/open-rubrics')
def queue(user=Depends(current_user)):
    role(user,'admin');enabled()
    with transaction() as db:
        return rows(db,'''SELECT v.id,v.question_id,v.content_hash,v.created_at,t.title AS task_title,u.name AS teacher_name
          FROM open_rubric_versions v
          JOIN audit_logs a ON a.target_id=v.id AND a.action='open_rubric_drafted'
          JOIN tasks t ON t.id=a.detail
          JOIN users u ON u.id=a.actor_id
          WHERE t.status!='deleted'
            AND NOT EXISTS(SELECT 1 FROM open_rubric_reviews r WHERE r.rubric_id=v.id)
            AND v.created_at=(SELECT MAX(v2.created_at) FROM open_rubric_versions v2
                JOIN audit_logs a2 ON a2.target_id=v2.id AND a2.action='open_rubric_drafted'
                WHERE a2.detail=a.detail)
          ORDER BY v.created_at DESC LIMIT 50''')


@router.get('/teacher/tasks/{id}/open-rubric-drafts')
def drafts(id:str,user=Depends(current_user)):
    role(user,'teacher');enabled()
    with transaction() as db:
        task=one(db,'SELECT * FROM tasks WHERE id=:i AND owner_id=:u',i=id,u=user['id'])
        if not task:fail(404,'任务不存在')
        class_access(db,user,task['class_id'],True)
        total=one(db,"SELECT COUNT(*) n FROM audit_logs WHERE action='open_rubric_drafted' AND actor_id=:u AND detail=:t",u=user['id'],t=id)['n']
        versions=rows(db,'''SELECT v.* FROM open_rubric_versions v JOIN audit_logs a ON a.target_id=v.id
          WHERE a.action='open_rubric_drafted' AND a.actor_id=:u AND a.detail=:t ORDER BY v.created_at DESC LIMIT 1''',u=user['id'],t=id)
        questions=json.loads(task['questions'])
        for version in versions:
            version['seq']=total
            version['matches_current']=bool(len(questions)==1 and questions[0].get('kind')=='subjective'
                and questions[0].get('id')==version['question_id'] and questions[0].get('skill')==version['skill_id']
                and hashlib.sha256(questions[0].get('prompt','').encode()).hexdigest()==version['prompt_hash'] and scope_matches(questions[0],json.loads(version['payload'])))
            version['latest_review']=one(db,'SELECT approved,evidence,created_at FROM open_rubric_reviews WHERE rubric_id=:i ORDER BY created_at DESC,rowid DESC LIMIT 1',i=version['id'])
        return versions


def enabled():
    if os.getenv('ZHIXING_OPEN_RUBRIC_BINDINGS')!='1':fail(404,'开放题评分版本绑定尚未启用')


@router.get('/teacher/tasks/{id}/open-rubric-status')
def binding_status(id:str,user=Depends(current_user)):
    role(user,'teacher')
    with transaction() as db:
        task=one(db,'SELECT * FROM tasks WHERE id=:i AND owner_id=:u',i=id,u=user['id'])
        if not task:fail(404,'任务不存在')
        class_access(db,user,task['class_id'],True)
        if os.getenv('ZHIXING_OPEN_RUBRIC_BINDINGS')!='1':return {'status':'disabled','publication_allowed':False}
        binding=one(db,'SELECT * FROM task_open_rubric_bindings WHERE task_id=:i',i=id)
        if not binding:return {'status':'unbound','publication_allowed':False}
        review=one(db,'SELECT approved FROM open_rubric_reviews WHERE rubric_id=:i ORDER BY created_at DESC,rowid DESC LIMIT 1',i=binding['rubric_id'])
        from app.services.open_rubric_publication import validate_publication
        from fastapi import HTTPException
        allowed=False;reason=''
        try:
            validate_publication(db,task)
            if task['status']!='draft':fail(409,'仅草稿任务可以发布')
            allowed=True
        except HTTPException as exc:reason=exc.detail.get('message','发布条件未通过') if isinstance(exc.detail,dict) else str(exc.detail)
        return {'status':'bound_pending_flow_acceptance','rubric_id':binding['rubric_id'],
                'latest_review_passed':bool(review and review['approved']),
                'publication_allowed':allowed,'publication_reason':reason,'mastery_update_allowed':False}


@router.post('/teacher/tasks/{id}/open-rubric-drafts',status_code=201)
def draft(id:str,body:dict,user=Depends(current_user)):
    role(user,'teacher');enabled()
    from app.services.quality_open_response_rubric import evaluate
    with transaction() as db:
        task=one(db,'SELECT * FROM tasks WHERE id=:i AND owner_id=:u',i=id,u=user['id'])
        if not task:fail(404,'任务不存在')
        class_access(db,user,task['class_id'],True)
        questions=json.loads(task['questions'])
        if task['status']!='draft' or task['mode']!='quiz' or len(questions)!=1 or questions[0].get('kind')!='subjective':fail(409,'仅支持草稿单题开放测验')
        q=questions[0];ident=uid();digest=hashlib.sha256(q['prompt'].encode()).hexdigest()
        payload={'version':ident,'question_id':q['id'],'prompt_sha256':digest,'dimensions':body.get('dimensions'),'total':body.get('total')}
        validate_scope(db,q)
        if body.get('from_question') is True:
            source=q.get('rubric_dimensions',[])
            if not source:fail(422,'题目快照尚未填写评分维度，请先编辑任务题目')
            payload['dimensions']={d['name'].strip():d['maximum'] for d in source}
            payload['total']=sum(payload['dimensions'].values())
        payload['question_context_sha256']=fingerprint(context(q))
        scope=[q['skill'],*q.get('additional_skills',[])]
        source_mappings={d['name'].strip():d['skills'] for d in q.get('rubric_dimensions',[])}
        mappings=body.get('dimension_skills')
        if mappings is None:
            mappings={name:source_mappings.get(name,[] if len(scope)>1 else scope) for name in (payload['dimensions'] or {})} if isinstance(payload['dimensions'],dict) else {}
        if not isinstance(mappings,dict) or not isinstance(payload['dimensions'],dict) or set(mappings)!=set(payload['dimensions']):fail(422,'请为全部评分维度确认知识点映射')
        covered=set()
        for skills in mappings.values():
            if not isinstance(skills,list) or any(not isinstance(s,str) for s in skills) or len(set(skills))!=len(skills) or set(skills)-set(scope):fail(422,'评分维度只能映射本题考查知识点')
            covered.update(skills)
        if covered!=set(scope):fail(422,'评分维度未覆盖全部考查知识点，请补充映射')
        payload['dimension_skills']=mappings
        payload['skill_scope']=scope
        if not isinstance(payload['dimensions'],dict) or not 1<=len(payload['dimensions'])<=12 or any(not isinstance(k,str) or not 1<=len(k)<=80 for k in payload['dimensions']):fail(422,'评分维度格式无效')
        try:
            evaluate(question=q,prompt_sha256=digest,rubric=payload,rubric_sha256=fingerprint(payload),
                     marks={k:{'score':0,'evidence':'结构验证，不构成教学审核'} for k in payload['dimensions']},
                     reviewer_id=user['id'],reviewer_role='teacher')
        except (ValueError,TypeError,KeyError):fail(422,'评分维度或总分无效')
        insert(db,'open_rubric_versions',id=ident,question_id=q['id'],prompt_hash=digest,skill_id=q['skill'],
               payload=dump(payload),content_hash=fingerprint(payload),status='draft',created_at=now())
        audit(db,user['id'],'open_rubric_drafted',ident,detail=id)
        return {'id':ident,'status':'draft','content_hash':fingerprint(payload)}


@router.post('/teacher/tasks/{id}/open-rubric-suggest')
def suggest(id:str,user=Depends(current_user)):
    """AI-suggested rubric dimensions for a draft single-subjective task.

    Suggestions are drafts only: the teacher must review, edit and submit them
    through the normal draft endpoint; admin review and binding gates stay
    unchanged. The model call runs outside any write transaction.
    """
    role(user,'teacher');enabled()
    with transaction() as db:
        task=one(db,'SELECT * FROM tasks WHERE id=:i AND owner_id=:u',i=id,u=user['id'])
        if not task:fail(404,'任务不存在')
        class_access(db,user,task['class_id'],True)
        questions=json.loads(task['questions'])
        if task['status']!='draft' or task['mode']!='quiz' or len(questions)!=1 or questions[0].get('kind')!='subjective':fail(409,'仅支持草稿单题开放测验')
        prompt=questions[0]['prompt']
    from app.services.engineering_goals import model_call
    instruction=('为这道开放题设计评分维度，采用双层结构：'
                 '第一层固定包含「内容正确性」和「表达规范性」两个通用维度；'
                 '第二层再按题目实际考查点定制2至4个维度，名称必须贴合题目内容——'
                 '概念题可从概念准确性、覆盖完整性、举例恰当性展开；设计题可从方案合理性、关键技术选型、权衡分析展开；'
                 '分析题可从对比准确性、论据充分性、逻辑严密性展开。'
                 '通用维度满分合计约占总分四成。每个维度名称不超过20字，满分为1至100的整数。'
                 '只给评分维度建议，不提供参考答案，不评价学生能力。')
    dimensions=None
    for attempt in range(2):
        response,_=model_call('OpenRubricDraftAgent',{
            'operation':'open-rubric-dimension-suggest-v1','question_prompt':prompt,
            'instruction':instruction,
            'output':{'dimensions':[{'name':'维度名称','max':10}]}})
        raw=response.get('dimensions') if isinstance(response,dict) else None
        parsed={}
        valid=isinstance(raw,list) and 3<=len(raw)<=7
        if valid:
            for item in raw:
                value=item.get('max') if isinstance(item,dict) else None
                name=item.get('name') if isinstance(item,dict) else None
                if not isinstance(name,str) or isinstance(value,bool) or type(value) not in (int,float):valid=False;break
                name=name.strip()
                if not 1<=len(name)<=80 or name in parsed or not float(value).is_integer() or not 1<=value<=100:valid=False;break
                parsed[name]=int(value)
        if valid and '内容正确性' in parsed and '表达规范性' in parsed:
            dimensions=parsed;break
        instruction=('上次返回未满足要求：必须包含「内容正确性」和「表达规范性」两个通用维度，'
                     '并附2至4个贴合题目的定制维度，总数3至7个，名称不重复，满分为1至100整数。请重新生成。')
    if dimensions is None:fail(502,'模型返回的维度格式无效，请重试或手工填写')
    with transaction() as db:
        audit(db,user['id'],'open_rubric_suggested',id)
    return {'dimensions':dimensions,'total':sum(dimensions.values()),'source':'ai_draft'}


@router.get('/admin/open-rubrics/{id}')
def detail(id:str,user=Depends(current_user)):
    role(user,'admin');enabled()
    with transaction() as db:
        rubric=one(db,'SELECT * FROM open_rubric_versions WHERE id=:i',i=id)
        if not rubric:fail(404,'评分版本不存在')
        task=one(db,'''SELECT t.id,t.title,t.questions FROM tasks t JOIN audit_logs a ON a.detail=t.id
          WHERE a.action='open_rubric_drafted' AND a.target_id=:i ORDER BY a.created_at DESC LIMIT 1''',i=id)
        questions=json.loads(task['questions']) if task else []
        matches=len(questions)==1 and questions[0].get('kind')=='subjective' and questions[0].get('id')==rubric['question_id'] and questions[0].get('skill')==rubric['skill_id'] and hashlib.sha256(questions[0].get('prompt','').encode()).hexdigest()==rubric['prompt_hash'] and scope_matches(questions[0],json.loads(rubric['payload']))
        return {'version':rubric,'task':task,'current_prompt_matches':matches,'latest_review':one(db,'SELECT * FROM open_rubric_reviews WHERE rubric_id=:i ORDER BY created_at DESC,rowid DESC LIMIT 1',i=id)}


@router.post('/admin/open-rubrics/{id}/reviews',status_code=201)
def review(id:str,body:dict,user=Depends(current_user)):
    role(user,'admin');enabled()
    checks=body.get('checks');evidence=body.get('evidence')
    required={'correctness','coverage','no_answer_leak','alignment','teaching_support'}
    if not isinstance(checks,dict) or set(checks)!=required or any(type(v) is not bool for v in checks.values()):fail(422,'请填写全部五项审核结论')
    if not isinstance(evidence,str) or not 10<=len(evidence.strip())<=4000:fail(422,'请填写审核依据')
    with transaction() as db:
        rubric=one(db,'SELECT * FROM open_rubric_versions WHERE id=:i',i=id)
        if not rubric:fail(404,'评分版本不存在')
        if body.get('content_hash')!=rubric['content_hash']:fail(409,'评分版本哈希不匹配')
        task=one(db,'''SELECT t.questions FROM tasks t JOIN audit_logs a ON a.detail=t.id
          WHERE a.action='open_rubric_drafted' AND a.target_id=:i ORDER BY a.created_at DESC LIMIT 1''',i=id)
        questions=json.loads(task['questions']) if task else []
        if all(checks.values()) and (len(questions)!=1 or questions[0].get('kind')!='subjective' or questions[0].get('id')!=rubric['question_id'] or questions[0].get('skill')!=rubric['skill_id'] or hashlib.sha256(questions[0].get('prompt','').encode()).hexdigest()!=rubric['prompt_hash'] or not scope_matches(questions[0],json.loads(rubric['payload']))):fail(409,'当前题目与评分版本不匹配，不能通过')
        ident=uid();approved=all(checks.values())
        insert(db,'open_rubric_reviews',id=ident,rubric_id=id,content_hash=rubric['content_hash'],reviewer_id=user['id'],
               approved=int(approved),checks=dump(checks),evidence=evidence.strip(),created_at=now())
        audit(db,user['id'],'open_rubric_reviewed',id,detail=ident)
        return {'id':ident,'approved':approved,'task_publication_allowed':False}


@router.post('/teacher/tasks/{id}/open-rubric-binding')
def bind(id:str,body:dict,user=Depends(current_user)):
    role(user,'teacher')
    if os.getenv('ZHIXING_OPEN_RUBRIC_BINDINGS')!='1':fail(404,'开放题评分版本绑定尚未启用')
    rubric_id=body.get('rubric_id')
    if not isinstance(rubric_id,str) or not rubric_id:fail(422,'请选择评分版本')
    with transaction() as db:
        task=one(db,'SELECT * FROM tasks WHERE id=:i AND owner_id=:u',i=id,u=user['id'])
        if not task:fail(404,'任务不存在')
        class_access(db,user,task['class_id'],True)
        if task['status']!='draft' or task['mode']!='quiz':fail(409,'仅支持草稿测验任务')
        questions=json.loads(task['questions'])
        if len(questions)!=1 or questions[0].get('kind')!='subjective':fail(409,'首版仅支持一道开放题')
        q=questions[0];rubric=one(db,'SELECT * FROM open_rubric_versions WHERE id=:i',i=rubric_id)
        review=one(db,'SELECT * FROM open_rubric_reviews WHERE rubric_id=:i ORDER BY created_at DESC,rowid DESC LIMIT 1',i=rubric_id)
        if not rubric or not review or not review['approved'] or review['content_hash']!=rubric['content_hash']:fail(409,'评分版本尚未审核')
        reviewer=one(db,"SELECT id FROM users WHERE id=:i AND role='admin' AND status='active'",i=review['reviewer_id'])
        digest=hashlib.sha256(q['prompt'].encode()).hexdigest()
        payload=json.loads(rubric['payload'])
        if (not reviewer or rubric['question_id']!=q['id'] or rubric['prompt_hash']!=digest
                or rubric['skill_id']!=q['skill'] or fingerprint(payload)!=rubric['content_hash'] or not scope_matches(q,payload)):
            fail(409,'题干、知识点或评分版本不匹配')
        old=one(db,'SELECT * FROM task_open_rubric_bindings WHERE task_id=:i',i=id)
        if old:
            if old['rubric_id']!=rubric_id:fail(409,'已有绑定，请创建新任务以更换评分版本')
            return {'status':'bound','rubric_id':rubric_id}
        insert(db,'task_open_rubric_bindings',task_id=id,question_id=q['id'],rubric_id=rubric_id,prompt_hash=digest,actor_id=user['id'],created_at=now())
        audit(db,user['id'],'open_rubric_bound',id,detail=rubric_id)
    return {'status':'bound','rubric_id':rubric_id}


@router.get('/teacher/submissions/{id}/open-rubric-review')
def grade_detail(id:str,user=Depends(current_user)):
    role(user,'teacher')
    with transaction() as db:
        attempt=one(db,'''SELECT a.*,t.id AS task_id,t.owner_id FROM attempts a JOIN assignments s ON s.id=a.assignment_id
            JOIN tasks t ON t.id=s.task_id WHERE a.id=:i''',i=id)
        if not attempt or attempt['owner_id']!=user['id']:fail(404,'提交不存在')
        class_access(db,user,attempt['class_id'],True)
        binding=one(db,'SELECT * FROM task_open_rubric_bindings WHERE task_id=:i',i=attempt['task_id'])
        if not binding:return {'mode':'legacy'}
        if os.getenv('ZHIXING_OPEN_RUBRIC_BINDINGS')!='1':return {'mode':'disabled'}
        rubric=one(db,'SELECT payload FROM open_rubric_versions WHERE id=:i',i=binding['rubric_id'])
        if not rubric:fail(409,'评分版本缺失')
        latest=one(db,'SELECT version,result,created_at FROM open_rubric_grades WHERE attempt_id=:i ORDER BY version DESC LIMIT 1',i=id)
        return {'mode':'dimensions','rubric':json.loads(rubric['payload']),'latest':latest,'mastery_update_allowed':False}


@router.get('/submissions/{id}/open-rubric-feedback')
def student_feedback(id:str,user=Depends(current_user)):
    role(user,'student')
    with transaction() as db:
        attempt=one(db,'SELECT * FROM attempts WHERE id=:i AND student_id=:u',i=id,u=user['id'])
        if not attempt:fail(404,'提交不存在')
        from app.services.open_rubric_feedback import feedback_for_attempt
        return feedback_for_attempt(db,attempt)


@router.post('/teacher/submissions/{id}/open-rubric-review',status_code=201)
def grade(id:str,body:dict,idempotency_key:str=Header(default=''),user=Depends(current_user)):
    role(user,'teacher');enabled()
    if not 1<=len(idempotency_key)<=120:fail(422,'请提供Idempotency-Key')
    from app.services.quality_open_response_rubric import evaluate
    with transaction() as db:
        attempt=one(db,'''SELECT a.*,t.id AS task_id,t.owner_id,t.questions,t.status AS task_status
          FROM attempts a JOIN assignments s ON s.id=a.assignment_id JOIN tasks t ON t.id=s.task_id
          WHERE a.id=:i''',i=id)
        if not attempt or attempt['owner_id']!=user['id']:fail(404,'提交不存在')
        classroom=class_access(db,user,attempt['class_id'],True)
        if classroom['status']!='active' or attempt['task_status']!='published':fail(409,'任务或班级不接受评分')
        binding=one(db,'SELECT * FROM task_open_rubric_bindings WHERE task_id=:i',i=attempt['task_id'])
        if not binding:fail(409,'任务没有绑定分维度评分版本')
        request_hash=fingerprint({'attempt_id':id,'body':body})
        previous=one(db,'SELECT * FROM open_rubric_grades WHERE actor_id=:u AND request_key=:k',u=user['id'],k=idempotency_key)
        if previous:
            if previous['attempt_id']!=id or previous['payload_hash']!=request_hash:fail(409,'请求键冲突')
            return {'id':previous['id'],'version':previous['version'],'status':'saved_pending_evidence_policy'}
        rubric=one(db,'SELECT * FROM open_rubric_versions WHERE id=:i',i=binding['rubric_id'])
        review=one(db,'SELECT * FROM open_rubric_reviews WHERE rubric_id=:i ORDER BY created_at DESC,rowid DESC LIMIT 1',i=binding['rubric_id'])
        reviewer=one(db,"SELECT id FROM users WHERE id=:i AND status='active' AND role='admin'",i=review['reviewer_id']) if review else None
        if not rubric or not review or not review['approved'] or not reviewer or review['content_hash']!=rubric['content_hash']:fail(409,'评分版本审核失效')
        questions=json.loads(attempt['questions'])
        if (len(questions)!=1 or questions[0]['id']!=binding['question_id'] or questions[0].get('kind')!='subjective'
                or questions[0].get('skill')!=rubric['skill_id'] or binding['question_id']!=rubric['question_id']
                or binding['prompt_hash']!=rubric['prompt_hash'] or not scope_matches(questions[0],json.loads(rubric['payload']))):fail(409,'任务题目绑定变化')
        latest=one(db,'SELECT COALESCE(MAX(version),0) n FROM open_rubric_grades WHERE attempt_id=:i',i=id)['n']
        if type(body.get('expected_version')) is not int or body['expected_version']!=latest:fail(409,'评分版本已变化')
        try:
            result=evaluate(question=questions[0],prompt_sha256=binding['prompt_hash'],rubric=json.loads(rubric['payload']),
                rubric_sha256=rubric['content_hash'],marks=body.get('marks'),reviewer_id=user['id'],reviewer_role='teacher')
        except (ValueError,KeyError,TypeError):fail(422,'评分维度、依据或版本绑定无效')
        ident=uid();timestamp=now()
        insert(db,'open_rubric_grades',id=ident,attempt_id=id,version=latest+1,actor_id=user['id'],request_key=idempotency_key,
               payload_hash=request_hash,result=dump(result),created_at=timestamp)
        if os.getenv('ZHIXING_OPEN_RUBRIC_PUBLICATION')=='1':
            # Do not cache a public score outside the eligibility-checked read endpoint.
            run(db,"UPDATE attempts SET status='scored',score=NULL WHERE id=:i",i=id)
            touch(db,attempt['student_id'])
        audit(db,user['id'],'open_rubric_grade_recorded',id,detail=ident)
        return {'id':ident,'version':latest+1,'status':'saved_pending_evidence_policy'}
