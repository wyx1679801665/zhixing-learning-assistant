import json,re
from datetime import date,datetime,timedelta
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
from fastapi import APIRouter,Depends,BackgroundTasks,Header,Body,Query
from fastapi import HTTPException
from pydantic import BaseModel,ValidationError
from app.core.db import *
from app.core.security import *
from app.schemas import GoalInput,BudgetInput,Checkin,Submission
from app.services.learning import *
from app.services.diagnostic_bank import RETEST,validate_answers
from app.services.topic_bank import question_bank,keywords,PRACTICE
from app.services.planning_rules import graph_snapshot

router=APIRouter()
from app.services import path_daily_study

def question_snapshot(bank,version):
    return [q if q.get('course_question_version_id') else {**q,'version':version,'rule_version':'assessment-v1','source':{'kind':'curated' if version in ('curated-v1','diagnostic-v1','equivalent-v1') else 'reviewed_graph','id':'zhixing-'+q['id'],'license':'项目自编题' if version in ('curated-v1','diagnostic-v1','equivalent-v1') else '经管理员审核的图谱题库，来源见图谱版本'}} for q in bank]

@router.get('/curriculum/skills')
def curriculum(user=Depends(current_user)):
    with transaction() as db:
        graph,version=graph_snapshot(db)
        bank,_=question_bank(db,'diagnostic')
        covered={q['skill'] for q in bank}
        return {'version':version,'skills':[{'id':node['id'],'name':node['name'],'minutes':node['minutes'],'prerequisites':node['prerequisites'],'diagnostic_available':node['id'] in covered} for node in graph]}

@router.get('/curriculum/skills/search')
def search_catalog_skills(q:str='',user=Depends(current_user)):
    from app.services.skill_search import search
    with transaction() as db:
        return {'skills':search(db,q)}

def local_interpret(body:dict,user=Depends(current_user)):
    role(user,'student')
    text=str(body.get('text','')).strip()
    if not text or len(text)>1000: fail(422,'请输入1至1000字目标描述')
    from app.services.course_planning import closure
    with transaction() as db:
        graph,_=graph_snapshot(db)
    terms=keywords(graph)
    if 'functions' in terms:terms['functions']+=['返回值','return']
    matches={node['id']:next((w for w in terms[node['id']] if w.strip() and w.lower() in text.lower()),None) for node in graph}
    skills=[k for k,v in matches.items() if v]
    required=closure(graph,skills)
    scope=[{'id':n['id'],'name':n['name'],'role':'target' if n['id'] in skills else 'prerequisite','matched':matches[n['id']]} for n in graph if n['id'] in required]
    date_match=re.search(r'\d{4}-\d{2}-\d{2}',text)
    time_match=re.search(r'每周\s*(\d+)\s*(小时|分钟)',text)
    weekly=int(time_match[1])*(60 if time_match[2]=='小时' else 1) if time_match else None
    return {'title':text,'target_skill_ids':skills,'due_date':date_match[0] if date_match else None,'weekly_minutes':weekly,
            'preference':'video' if '视频' in text else 'text' if '文本' in text or '阅读' in text else 'unspecified',
            'scope':scope,'needs_clarification':[] if skills else ['请具体说明希望完成的任务或选择知识点；仅凭语言或专业名称不能确定诊断范围。'],
            'confirmed':False,'method':'local-rule-v1'}

@router.post('/goals/interpret')
def interpret(body:dict,user=Depends(current_user)):
    role(user,'student')
    if 'cloud_consent' not in body and 'draft_id' not in body:
        return local_interpret(body,user)
    from app.services.goal_interpretation import interpret as analyze
    return analyze(body.get('text'),user,body.get('cloud_consent'),body.get('draft_id'))


@router.post('/goals/from-interpretation',status_code=201)
def create_interpreted(body:dict,user=Depends(current_user)):
    role(user,'student')
    if not isinstance(body.get('proposal_id'),str):fail(422,'请先用大模型解析目标')
    from app.services.goal_interpretation import confirm
    return confirm(body['proposal_id'],user,body)


@router.delete('/goals/{id}')
def delete_archived(id:str,user=Depends(current_user)):
    from app.services.goal_deletion import delete_archived
    return delete_archived(id,user,allow_project=True)


@router.get('/goals/{id}/diagnoses')
def diagnosis_history(id:str,user=Depends(current_user)):
    with transaction() as db:
        goal_access(db,user,id)
        return rows(db,'SELECT id,attempt_id,created_at FROM diagnoses WHERE goal_id=:g ORDER BY created_at DESC',g=id)

@router.post('/goals/{id}/diagnoses/retest',status_code=201)
def retest(id:str,body:dict=Body(default={}),user=Depends(current_user)):
    from app.services.goal_retest import create
    return create(id,user,body.get('cloud_consent') is True)

@router.get('/learners/me/budget')
def budget(user=Depends(current_user)):
    role(user,'student')
    with transaction() as db:
        b=one(db,'SELECT * FROM budgets WHERE user_id=:u',u=user['id']);b['days']=json.loads(b['days']);return b

@router.patch('/learners/me/budget')
def budget_edit(body:BudgetInput,user=Depends(current_user)):
    role(user,'student')
    try: ZoneInfo(body.timezone)
    except ZoneInfoNotFoundError: fail(422,'时区无效')
    if not body.days or not set(body.days)<=set(range(7)): fail(422,'请选择有效学习日')
    with transaction() as db:
        b=one(db,'SELECT * FROM budgets WHERE user_id=:u',u=user['id'])
        if b['version']!=body.version: fail(409,'预算已变化')
        run(db,'UPDATE budgets SET daily_minutes=:d,weekly_minutes=:w,timezone=:t,days=:days,version=version+1 WHERE user_id=:u',d=body.daily_minutes,w=body.weekly_minutes,t=body.timezone,days=dump(sorted(set(body.days))),u=user['id'])
        touch(db,user['id'])
    return {'ok':True,'message':'预算变化，请重新检查活动路径并生成重规划预览'}

@router.get('/goals')
def listing(user=Depends(current_user)):
    role(user,'student')
    with transaction() as db:
        goals=rows(db,'SELECT * FROM goals WHERE student_id=:u ORDER BY created_at DESC',u=user['id'])
        for g in goals:
            from app.services.engineering_goals import context as project_context,planning_scope_warning
            catalog_context=project_context(db,g['id'])
            g['is_engineering']=bool(catalog_context and json.loads(catalog_context['analysis']).get('goal_type','project')=='project')
            parsed=one(db,"SELECT analysis FROM project_goal_proposals WHERE confirmed_goal_id=:g AND mode='unified'",g=g['id'])
            g['goal_type']=json.loads(parsed['analysis']).get('goal_type') if parsed else 'project' if g['is_engineering'] else 'knowledge'
            g['scope_warning']=planning_scope_warning(db,g['id']) if g['is_engineering'] else None
            g['target_skill_ids']=json.loads(g.pop('skills'))
            saved_graph=one(db,'SELECT nodes FROM graph_versions WHERE id=:i',i=catalog_context['graph_version']) if catalog_context else None
            nodes=json.loads(saved_graph['nodes']) if saved_graph else graph_snapshot(db)[0]
            names={node['id']:node['name'] for node in nodes}
            catalog_names={row['id']:row for row in rows(db,'SELECT s.id,s.name,c.name AS course_name FROM curriculum_catalog_skills s JOIN curriculum_catalog_courses c ON c.id=s.course_id')}
            g['target_skills']=[]
            for skill_id in g['target_skill_ids']:
                item=catalog_names.get(skill_id.removeprefix('catalog:'),{})
                g['target_skills'].append({'name':names.get(skill_id) or item.get('name') or '知识点名称待同步','course_name':item.get('course_name')})
            g['paths']=rows(db,'SELECT id,status,content_status,reason,created_at,fingerprint FROM paths WHERE goal_id=:id ORDER BY created_at DESC',id=g['id'])
            current_fingerprint=fingerprint(db,user['id'],g['id'])
            for path_item in g['paths']:
                path_item['requires_refresh']=path_item['status']=='pending_acceptance' and path_item['fingerprint']!=current_fingerprint
            current_budget=one(db,'SELECT version FROM budgets WHERE user_id=:u',u=user['id'])
            g['requires_replan']=any(p['status']=='active' and (json.loads(p['fingerprint'])['goal']!=g['version'] or json.loads(p['fingerprint'])['budget']!=current_budget['version']) for p in g['paths'])
            # Compare evidence rather than the user watermark: accepting a path
            # itself advances that watermark and must not request another replan.
            from app.services.planning_evidence import learner_evidence,evidence_changes
            g['replan_reasons']=[]
            diagnostic=one(db,'SELECT * FROM diagnoses WHERE goal_id=:g AND goal_version=:v AND attempt_id IS NOT NULL ORDER BY created_at DESC LIMIT 1',g=g['id'],v=g['version'])
            if diagnostic:
                graph,_=graph_snapshot(db,g['id'])
                evidence=learner_evidence(db,user['id'],{**g,'skills':dump(g['target_skill_ids'])},graph,diagnostic)
                for active in g['paths']:
                    if active['status']=='active':
                        metadata=one(db,'SELECT validation FROM paths WHERE id=:i',i=active['id'])
                        g['replan_reasons'].extend(evidence_changes(json.loads(metadata['validation']).get('learner_evidence'),evidence))
            g['requires_replan']=g['requires_replan'] or bool(g['replan_reasons'])
            g['requires_diagnosis']=not bool(diagnostic)
            for active in g['paths']:
                if active['status']!='active':continue
                before=json.loads(active['fingerprint']);after=json.loads(current_fingerprint)
                for key,label in [('graph','图谱版本变化'),('resources','来源证据变化'),('course','课程题库或资料关联变化'),('project','工程课程题库或资料关联变化'),('memberships','班级权限变化')]:
                    if before.get(key)!=after.get(key):g['replan_reasons'].append(label)
            g['replan_reasons']=list(dict.fromkeys(g['replan_reasons']))
            g['requires_replan']=g['requires_replan'] or bool(g['replan_reasons'])
            g['diagnoses']=rows(db,'SELECT id,attempt_id FROM diagnoses WHERE goal_id=:id ORDER BY created_at DESC',id=g['id'])
        return goals

def validate_goal(db,user,body,goal_id=None):
    if not body.title.strip(): fail(422,'目标标题不能为空')
    try: due=date.fromisoformat(body.due_date)
    except ValueError: fail(422,'截止日期格式错误')
    settings=one(db,'SELECT timezone FROM budgets WHERE user_id=:u',u=user['id'])
    today=datetime.now(ZoneInfo(settings['timezone'])).date()
    if due<today or due>today+timedelta(days=730): fail(422,'截止日期须在未来两年内')
    if body.class_id:
        c=class_access(db,user,body.class_id)
        if c['status']!='active': fail(409,'不能关联归档班级')
    graph,_=graph_snapshot(db,goal_id)
    skills=body.target_skill_ids
    if skills and (len(skills)!=len(set(skills)) or not set(skills)<=set(s['id'] for s in graph)): fail(422,'知识点不存在或重复')
    if not skills and {node['id'] for node in graph}=={node['id'] for node in SKILLS} and any(term in body.title.lower() for term in ('python','函数','递归','调用栈')):
        skills=[node['id'] for node in graph]
    if not skills:
        skills=[skill for skill,aliases in keywords(graph).items() if any(alias.lower() in body.title.lower() for alias in aliases)]
        if not skills and 'python' in body.title.lower():skills=[node['id'] for node in graph if node['id'] in {item['id'] for item in SKILLS}]
    return skills

def preserve_goal(db,g):
    if not one(db,'SELECT id FROM goal_revisions WHERE goal_id=:g AND version=:v',g=g['id'],v=g['version']):
        insert(db,'goal_revisions',id=uid(),goal_id=g['id'],version=g['version'],payload=dump(g),created_at=now())

@router.get('/goals/{id}')
def detail(id:str,user=Depends(current_user)):
    with transaction() as db:
        g=goal_access(db,user,id)
        g['target_skill_ids']=json.loads(g.pop('skills'))
        return g

@router.get('/goals/{id}/history')
def goal_history(id:str,user=Depends(current_user)):
    with transaction() as db:
        goal_access(db,user,id)
        return rows(db,'SELECT version,payload,created_at FROM goal_revisions WHERE goal_id=:g ORDER BY version DESC',g=id)


@router.post('/goals',status_code=201)
def create(body:GoalInput,user=Depends(current_user)):
    role(user,'student')
    with transaction() as db:
        skills=validate_goal(db,user,body);id=uid()
        insert(db,'goals',id=id,student_id=user['id'],title=body.title.strip(),skills=dump(skills),weekly_minutes=body.weekly_minutes,due_date=body.due_date,class_id=body.class_id,preference=body.preference,created_at=now())
        preserve_goal(db,one(db,'SELECT * FROM goals WHERE id=:id',id=id))
        touch(db,user['id'])
    return {'id':id,'target_skill_ids':skills,'message':'请确认技能；当前本地知识图支持函数、递归、调用栈，其他主题需补齐图谱和证据'}

@router.patch('/goals/{id}')
def edit(id:str,body:dict,user=Depends(current_user)):
    with transaction() as db:
        g=goal_access(db,user,id)
        from app.services.course_planning import binding
        cb=binding(db,id)
        from app.services.engineering_goals import context as project_context
        if project_context(db,id) and 'target_skill_ids' in body and set(body['target_skill_ids'])!=set(json.loads(g['skills'])):
            fail(409,'工程能力范围已冻结，请重新解析并确认新目标；时间预算和截止日期仍可修改')
        if cb and 'target_skill_ids' in body and set(body['target_skill_ids'])!=set(json.loads(g['skills'])):
            fail(409,'课程目标的知识点绑定不可直接改写，请完成新的课程初测并创建新目标')
        if body.get('version')!=g['version']: fail(409,'目标版本已变化')
        if g['status']=='archived': fail(409,'归档目标只读')
        if set(body)-{'version','status','title','target_skill_ids','weekly_minutes','due_date','class_id','preference'}: fail(422,'目标包含不支持的字段')
        if body.get('status',g['status']) not in (g['status'],'archived'): fail(422,'目标状态不合法')
        preserve_goal(db,g)
        if body.get('status')=='archived':
            run(db,"UPDATE goals SET status='archived',version=version+1 WHERE id=:id",id=id)
            run(db,"UPDATE reservations SET status='cancelled' WHERE goal_id IN (:id,:project) AND status='active'",id=id,project='project:'+id)
        else:
            try:
                merged=GoalInput(title=body.get('title',g['title']),target_skill_ids=body.get('target_skill_ids',json.loads(g['skills'])),weekly_minutes=body.get('weekly_minutes',g['weekly_minutes']),due_date=body.get('due_date',g['due_date']),class_id=body.get('class_id',g['class_id']),preference=body.get('preference',g['preference']))
            except ValidationError: fail(422,'目标字段不合法')
            skills=validate_goal(db,user,merged,id)
            run(db,'UPDATE goals SET title=:t,skills=:s,weekly_minutes=:w,due_date=:d,class_id=:c,version=version+1 WHERE id=:id',t=merged.title,s=dump(skills),w=merged.weekly_minutes,d=merged.due_date,c=merged.class_id,id=id)
            run(db,'UPDATE goals SET preference=:p WHERE id=:id',p=merged.preference,id=id)
        touch(db,user['id'])
        updated=one(db,'SELECT * FROM goals WHERE id=:id',id=id)
        preserve_goal(db,updated)
        if project_context(db,id) and updated['status']!='archived':
            prior=one(db,'SELECT * FROM diagnoses WHERE goal_id=:g AND attempt_id IS NOT NULL ORDER BY created_at DESC LIMIT 1',g=id)
            if prior and prior['goal_version']!=updated['version']:
                insert(db,'diagnoses',id=uid(),goal_id=id,student_id=user['id'],questions=prior['questions'],attempt_id=prior['attempt_id'],
                    goal_version=updated['version'],bank_version=prior['bank_version'],mastery_snapshot=prior['mastery_snapshot'],created_at=now())
    return {'ok':True,'message':'目标版本已更新，已完成记录保留'}

@router.post('/goals/{id}/curriculum-snapshot')
def accept_curriculum_snapshot(id:str,user=Depends(current_user)):
    from app.services.curriculum_governance import changes,save_snapshot,snapshot
    from app.services.engineering_goals import context,validate_scope
    with transaction() as db:
        goal=goal_access(db,user,id)
        ctx=context(db,id)
        if not ctx or goal['status']=='archived':fail(409,'目标不可更新依赖')
        validate_scope(db,id)
        delta=changes(db,id)
        if not delta:return {'curriculum_snapshot_id':one(db,'SELECT curriculum_snapshot_id FROM goals WHERE id=:g',g=id)['curriculum_snapshot_id'],'changes':[]}
        ident=save_snapshot(db,id,snapshot(db,id,json.loads(ctx['skill_ids'])))
        audit(db,user['id'],'goal_curriculum_snapshot_accepted',id,detail=ident)
        return {'curriculum_snapshot_id':ident,'changes':delta}


@router.post('/goals/{id}/diagnoses',status_code=201)
def diagnose(id:str,user=Depends(current_user)):
    with transaction() as db:
        g=goal_access(db,user,id)
        if g['status']=='archived': fail(409,'目标已归档')
        graph,graph_version=graph_snapshot(db,id)
        if not json.loads(g['skills']) or not set(json.loads(g['skills']))<=set(s['id'] for s in graph): fail(409,'该主题缺少可用题库')
        # Do not allow infinite replay of identical disclosed questions as new evidence.
        existing=one(db,"SELECT * FROM diagnoses WHERE goal_id=:id AND goal_version=:v AND bank_version NOT LIKE 'retired:%' ORDER BY created_at DESC",id=id,v=g['version'])
        if existing:
            from app.services.course_planning import disabled_questions
            if not existing['attempt_id'] and disabled_questions(db,json.loads(existing['questions'])):
                run(db,"UPDATE diagnoses SET bank_version='retired:'||bank_version WHERE id=:i",i=existing['id'])
            else:
                return {'id':existing['id'],'questions':public_questions(json.loads(existing['questions'])),'attempt_id':existing['attempt_id']}
        from app.services.course_planning import binding,attach_diagnosis,closure
        from app.services.engineering_goals import context
        catalog_context=context(db,id)
        if catalog_context and json.loads(catalog_context['analysis']).get('goal_type')=='course':
            previous=one(db,"SELECT * FROM diagnoses WHERE goal_id=:g AND attempt_id IS NOT NULL AND bank_version LIKE 'course:%' ORDER BY goal_version DESC LIMIT 1",g=id)
            if previous:
                did=uid()
                insert(db,'diagnoses',id=did,goal_id=id,student_id=user['id'],goal_version=g['version'],
                       bank_version=previous['bank_version'],questions=previous['questions'],
                       attempt_id=previous['attempt_id'],mastery_snapshot=previous['mastery_snapshot'],created_at=now())
                return {'id':did,'questions':public_questions(json.loads(previous['questions'])),'attempt_id':previous['attempt_id']}
        cb=binding(db,id)
        if cb:
            latest=one(db,"SELECT * FROM learning_assessments WHERE student_id=:u AND course_id=:c AND phase='diagnostic' AND status='submitted' ORDER BY submitted_at DESC,rowid DESC LIMIT 1",u=user['id'],c=cb['course_id'])
            if not latest:fail(409,'请先在课程知识库完成首次诊断')
            did=attach_diagnosis(db,g,latest,cb)
            d=one(db,'SELECT * FROM diagnoses WHERE id=:i',i=did)
            return {'id':did,'questions':public_questions(json.loads(d['questions'])),'attempt_id':d['attempt_id']}
        bank,bank_version=question_bank(db,'diagnostic',graph_version)
        questions=question_snapshot(bank,bank_version)
        published = rows(db, "SELECT * FROM bank_versions WHERE status='published' ORDER BY created_at,id")
        managed = []
        for version in published:
            content = json.loads(version['content'])
            if content.get('kind') == 'subjective':
                continue
            if content['purpose']=='diagnostic' and content['skill'] in {node['id'] for node in graph}:
                managed.append({**content, 'id':version['id'], 'question_id':version['question_id'], 'version':version['version'], 'managed_bank_version':True})
        if managed:
            managed_skills = {question['skill'] for question in managed}
            questions = [question for question in questions if question['skill'] not in managed_skills] + managed
            bank_version = 'managed-diagnostic-v1'
        required=closure(graph,json.loads(g['skills']))
        questions=[q for q in questions if q['skill'] in required]
        missing=required-{q['skill'] for q in questions}
        missing_nodes=[node for node in graph if node['id'] in missing]
        from app.services.diagnostic_materials import candidates as material_candidates
        local_sources=material_candidates(db,user,missing_nodes)
    coverage_report={}
    generated=[]
    if missing_nodes:
        from app.services.public_diagnostic import fill_missing
        generated=fill_missing(missing_nodes,coverage_report,local_sources=local_sources) if any(local_sources.values()) else fill_missing(missing_nodes,coverage_report)
        if generated:
            questions.extend(generated)
            bank_version+=':public-reference'
    with transaction() as db:
        current=goal_access(db,user,id)
        if current['version']!=g['version'] or current['status']=='archived':
            fail(409,'诊断生成期间目标已变化，请重新开始')
        existing=one(db,"SELECT * FROM diagnoses WHERE goal_id=:g AND goal_version=:v AND bank_version NOT LIKE 'retired:%' ORDER BY created_at DESC",g=id,v=g['version'])
        if existing:
            return {'id':existing['id'],'questions':public_questions(json.loads(existing['questions'])),'attempt_id':existing['attempt_id']}
        unresolved=required-{q['skill'] for q in questions}
        if not questions or unresolved:
            fail(409,'诊断尚未完整覆盖，未保存试卷：'+'；'.join(node['name']+'（'+coverage_report.get(node['id'],'缺少有效依据')+'）' for node in graph if node['id'] in unresolved)+'。请联系教师补充对应知识点的资料与诊断题；若提示搜索未配置或模型不可用，请联系管理员检查配置。处理后重新点击“开始／继续本目标诊断”。首次学习路径须先提交诊断，当前尚不能生成。','DIAGNOSTIC_COVERAGE_GAP')
        if missing_nodes and generated:
            from app.services.diagnostic_materials import validate as validate_material
            for question in generated:
                if question.get('_authorized_evidence'):validate_material(db,user,question['_authorized_evidence'])
            from app.services.content_gap_filler import persist_generated
            persist_generated(db,user['id'],id,[q for q in generated if not q.get('_authorized_evidence')])
        # Internal evidence is persisted in resources/citations, never duplicated in the student paper.
        questions=[{k:v for k,v in q.items() if k not in ('_evidence','_authorized_evidence')} for q in questions]
        from app.services.option_order import diagnostic_snapshot
        questions=[diagnostic_snapshot(q) for q in questions]
        did=uid();insert(db,'diagnoses',id=did,goal_id=id,student_id=user['id'],questions=dump(questions),goal_version=g['version'],bank_version=bank_version,created_at=now())
        gaps=[{'name':node['name'],'reason':coverage_report[node['id']]} for node in missing_nodes if node['id'] in coverage_report]
        return {'id':did,'questions':public_questions(questions),'attempt_id':None,'coverage_gaps':gaps}


@router.get('/goals/{id}/content-gaps')
def content_gaps(id:str,user=Depends(current_user)):
    with transaction() as db:
        goal_access(db,user,id)
        return rows(db,'''SELECT j.*,c.title source_title,c.canonical_url,c.resource_id,c.resource_version_id,
            c.status source_status FROM content_gap_jobs j LEFT JOIN external_content_candidates c ON c.job_id=j.id
            WHERE j.goal_id=:g ORDER BY j.created_at DESC''',g=id)


@router.get('/diagnoses/{id}')
def diagnostic(id:str,user=Depends(current_user)):
    with transaction() as db:
        d=one(db,'SELECT * FROM diagnoses WHERE id=:id AND student_id=:u',id=id,u=user['id'])
        if not d: fail(404,'诊断不存在')
        d['questions']=public_questions(json.loads(d['questions']))
        d['draft_answers']=json.loads(d['draft_answers'])
        d['result']=one(db,'SELECT * FROM attempts WHERE id=:id',id=d['attempt_id']) if d['attempt_id'] else None
        d['evidence_corrections']=rows(db,'SELECT o.sequence,x.reason FROM observation_exclusions x JOIN observations o ON o.id=x.observation_id WHERE o.attempt_id=:a',a=d['attempt_id']) if d['attempt_id'] else []
        mapped={q['skill'] for q in d['questions']}
        from app.services.course_planning import closure
        goal=goal_access(db,user,d['goal_id'])
        graph,_=graph_snapshot(db,goal['id'])
        unknown=closure(graph,json.loads(goal['skills']))-mapped
        d['unknown_skills']=[node['name'] for node in graph if node['id'] in unknown]
        d['coverage']={'mapped_skills':sorted(mapped),'question_count':len(d['questions']),'confidence':'normal' if len(d['questions'])>=6 else 'low'}
        from app.services.diagnostic_coverage import summarize
        d['coverage'].update(summarize(graph,json.loads(goal['skills']),d['questions'],goal['version']==d['goal_version']))
        d['mastery']=json.loads(d.pop('mastery_snapshot')) if d['attempt_id'] else {}
        return d

@router.put('/diagnoses/{id}/draft')
def diagnostic_draft(id:str,body:dict,user=Depends(current_user)):
    with transaction() as db:
        d=one(db,'SELECT * FROM diagnoses WHERE id=:id AND student_id=:u',id=id,u=user['id'])
        if not d or d['attempt_id']: fail(409,'诊断不存在或已提交')
        g=goal_access(db,user,d['goal_id'])
        if g['status']=='archived': fail(409,'归档目标不能修改诊断')
        if d['bank_version'].startswith('retired:') or g['version']!=d['goal_version']: fail(409,'目标已变化，请领取当前版本诊断')
        from app.services.course_planning import validate_versions,binding
        binding(db,g['id'])
        validate_versions(db,json.loads(d['questions']))
        validate_answers(json.loads(d['questions']),body,partial=True)
        run(db,'UPDATE diagnoses SET draft_answers=:a WHERE id=:id',a=dump(body),id=id)
    return {'ok':True}

class DiagnosticSubmission(BaseModel):
    answers:dict[str,str]

@router.post('/diagnoses/{id}/submit')
def diagnostic_submit(id:str,body:DiagnosticSubmission,user=Depends(current_user)):
    with transaction() as db:
        d=one(db,'SELECT * FROM diagnoses WHERE id=:id AND student_id=:u',id=id,u=user['id'])
        if not d: fail(404,'诊断不存在')
        if d['attempt_id']: return one(db,'SELECT * FROM attempts WHERE id=:id',id=d['attempt_id'])
        g=goal_access(db,user,d['goal_id']);questions=json.loads(d['questions'])
        if g['status']=='archived': fail(409,'归档目标不能提交新诊断')
        if d['bank_version'].startswith('retired:') or g['version']!=d['goal_version']: fail(409,'目标已变化，请领取当前版本诊断')
        from app.services.course_planning import binding,validate_versions
        binding(db,g['id']);validate_versions(db,questions)
        validate_answers(questions,body.answers)
        from datetime import datetime,timezone
        elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(d['created_at'])).total_seconds()
        measured_minutes=min(1440,max(1,int((max(0,elapsed)+59)//60)))
        aid=uid();insert(db,'attempts',id=aid,student_id=user['id'],goal_id=g['id'],class_id=g['class_id'],answers=dump(body.answers),feedback='[]',status='scored',minutes=measured_minutes,created_at=now())
        f,s=observations(db,aid,questions,body.answers,user['id'],g['class_id'])
        run(db,'UPDATE attempts SET feedback=:f,score=:s WHERE id=:id',f=dump(f),s=s,id=aid)
        run(db,'UPDATE diagnoses SET attempt_id=:a WHERE id=:id',a=aid,id=id)
        run(db,'UPDATE diagnoses SET mastery_snapshot=:m WHERE id=:id',m=dump(mastery(db,user['id'])),id=id)
        save_mastery(db,user['id']);return one(db,'SELECT * FROM attempts WHERE id=:id',id=aid)


def assessment_item(db,user,path_id,item_id):
    p=one(db,"SELECT * FROM paths WHERE id=:id AND student_id=:u AND status='active'",id=path_id,u=user['id'])
    if not p: fail(404,'活动路径不存在')
    if goal_access(db,user,p['goal_id'])['status']=='archived':fail(409,'归档目标不能提交新测验')
    item=next((t for t in json.loads(p['tasks'])+json.loads(p['validation']).get('remediations',[]) if t['id']==item_id),None)
    if not item: fail(404,'任务不存在')
    m=mastery(db,user['id'])
    from app.services.prerequisite_status import require
    require(item.get('prerequisites',[]),m)
    return p,item


@router.post('/goals/interpretations/{id}/supplement',status_code=201)
def supplement_goal(id:str,body:dict,user=Depends(current_user)):
    role(user,'student')
    if body.get('cloud_consent') is not True:fail(422,'请允许模型分析目标并生成补充草稿')
    from app.services.goal_supplement import generate
    return generate(id,user)

@router.get('/goals/interpretations/{id}/supplement')
def supplement_status(id:str,user=Depends(current_user)):
    role(user,'student')
    from app.services.goal_supplement import student_status
    return student_status(id,user)

@router.get('/admin/goal-supplement-units')
def supplement_review_queue(user=Depends(current_user)):
    role(user,'admin')
    from app.services.goal_supplement import review_queue
    return review_queue(user)

@router.post('/admin/goal-supplement-units/{id}/review')
def review_supplement_unit(id:str,body:dict,user=Depends(current_user)):
    role(user,'admin')
    if type(body.get('approved')) is not bool:fail(422,'请选择批准或拒绝')
    from app.services.goal_supplement import review
    return review(id,user,body['approved'],body.get('comment'),body.get('expected_payload'))

@router.post('/admin/goal-supplement-units/{id}/publish')
def publish_supplement_unit(id:str,body:dict,user=Depends(current_user)):
    role(user,'admin')
    from app.services.goal_supplement import publish
    return publish(id,user,body)

@router.get('/admin/goal-supplement-units/{id}/mapping-suggestion')
def supplement_mapping_suggestion(id:str,user=Depends(current_user)):
    role(user,'admin')
    from app.services.goal_supplement import mapping_suggestion
    return mapping_suggestion(id)

@router.post('/admin/goal-supplement-units/{id}/package')
def prepare_supplement_package(id:str,user=Depends(current_user)):
    role(user,'admin')
    from app.services.supplement_package import prepare
    return prepare(id,user)

@router.patch('/admin/goal-supplement-units/{id}/package')
def update_supplement_package(id:str,body:dict,user=Depends(current_user)):
    role(user,'admin')
    from app.services.supplement_package import update
    return update(id,user,body)

@router.post('/admin/goal-supplement-units/{id}/package/recommend')
def recommend_supplement_mapping(id:str,user=Depends(current_user)):
    role(user,'admin')
    from app.services.supplement_package import recommend
    return recommend(id,user)

@router.post('/admin/goal-supplement-units/{id}/package/prerequisites/{index}/generate')
def generate_package_prerequisite(id:str,index:int,user=Depends(current_user)):
    role(user,'admin')
    from app.services.supplement_package import generate
    return generate(id,index,user)

@router.patch('/admin/goal-supplement-units/{id}/package/prerequisites/{index}')
def edit_package_prerequisite(id:str,index:int,body:dict,user=Depends(current_user)):
    role(user,'admin')
    from app.services.supplement_package import edit_child
    return edit_child(id,index,user,body)

@router.post('/admin/goal-supplement-units/{id}/package/publish')
def publish_supplement_package(id:str,body:dict,user=Depends(current_user)):
    role(user,'admin')
    from app.services.supplement_package import publish
    return publish(id,user,body)


@router.post('/goals/{id}/planning-runs',status_code=202)
def planning(id:str,background:BackgroundTasks,engine:str='local',idempotency_key:str=Header(default=''),user=Depends(current_user)):
    return queue_run(id,'initial',background,idempotency_key,user,engine)

@router.post('/goals/{id}/replan-previews',status_code=202)
def replan(id:str,background:BackgroundTasks,engine:str='local',idempotency_key:str=Header(default=''),user=Depends(current_user)):
    return queue_run(id,'replan',background,idempotency_key,user,engine)

def queue_run(id,kind,background,key,user,engine='local'):
    if engine not in ('local','cloud'):fail(422,'规划模式不合法')
    from app.services.planning import execute
    if not key or len(key)>120: fail(422,'请提供Idempotency-Key')
    with transaction() as db:
        g=goal_access(db,user,id)
        if g['status']=='archived': fail(409,'目标已归档')
        existing=one(db,'SELECT * FROM agent_runs WHERE actor_id=:u AND kind=:k AND idem_key=:i',u=user['id'],k=kind,i=key)
        if existing:
            if existing['execution_mode']!=engine:fail(409,'幂等键已用于其他执行模式')
            if existing['goal_id']!=id: fail(409,'幂等键已用于其他目标')
            return {'run_id':existing['id'],'status':existing['status']}
        active=one(db,"SELECT id FROM paths WHERE goal_id=:g AND status='active'",g=id)
        if bool(active)!=(kind=='replan'):fail(409,'请为当前目标选择首次规划或重规划')
        if kind=='initial' and not one(db,'SELECT id FROM diagnoses WHERE goal_id=:g AND goal_version=:v AND attempt_id IS NOT NULL LIMIT 1',g=id,v=g['version']):
            fail(409,'请先完成并提交当前目标的首次诊断，再生成学习路径','DIAGNOSIS_REQUIRED')
        if one(db,"SELECT id FROM agent_runs WHERE goal_id=:g AND status IN ('queued','running')",g=id):
            fail(409,'已有规划运行，请等待完成')
        config=one(db,"SELECT * FROM model_configs WHERE status='active' LIMIT 1") if engine=='cloud' else None
        if engine=='cloud' and not config:fail(409,'请先由管理员评估并激活模型配置')
        from app.services.planning_run_sequence import next_run_number
        rid=uid();insert(db,'agent_runs',execution_mode=engine,model_config_id=config['id'] if config else None,id=rid,actor_id=user['id'],goal_id=id,kind=kind,status='queued',idem_key=key,created_at=now(),sequence_number=next_run_number(db,id))
    background.add_task(execute,rid)
    return {'run_id':rid,'status':'queued'}

@router.get('/runs/{id}')
def planning_run(id:str,user=Depends(current_user)):
    with transaction() as db:
        record=one(db,"SELECT id,goal_id,kind,status,result_id,error,created_at,finished_at,execution_mode,sequence_number,checkpoint,retry_count, (SELECT CAST(json_extract(p.validation,'$.cloud_called') AS INTEGER) FROM paths p WHERE p.id=agent_runs.result_id) AS model_applied, (SELECT json_extract(p.validation,'$.model_fallback_reason') FROM paths p WHERE p.id=agent_runs.result_id) AS model_fallback_reason FROM agent_runs WHERE id=:i AND actor_id=:u",i=id,u=user['id'])
        if not record:fail(404,'规划运行记录不存在')
        goal_access(db,user,record['goal_id'])
        from app.api.models import run_trace
        return run_trace(db,record)

@router.get('/paths/{id}')
def path(id:str,user=Depends(current_user)):
    with transaction() as db:
        p=one(db,'SELECT * FROM paths WHERE id=:id AND student_id=:u',id=id,u=user['id'])
        if not p: fail(404,'路径不存在')
        goal_access(db,user,p['goal_id'])
        for k in ('tasks','sources','validation'): p[k]=json.loads(p[k])
        presentation=path_presentation(db,p,user)
        from app.services.planning import source_changed
        if any(source_changed(db,user,source) for source in p['sources']):
            return {'id':id,'status':p['status'],'created_at':p['created_at'],'source_refresh_required':True,'tasks':[],
                    'remediations':[],'sources':[],'validation':{},**presentation}
        mastered=mastery(db,user['id'])
        p['remediations']=p['validation'].get('remediations',[])
        results=rows(db,"""SELECT linked.item_id,a.score,a.created_at FROM (
                SELECT item_id,attempt_id FROM path_assessments WHERE path_id=:p
                UNION
                SELECT item_id,attempt_id FROM assessment_sessions WHERE path_id=:p AND status='submitted'
            ) linked JOIN attempts a ON a.id=linked.attempt_id
            WHERE a.student_id=:u AND a.status='scored'
            ORDER BY a.created_at,a.rowid""",p=id,u=user['id'])
        first_scores={}
        attempt_counts={}
        for result in results:
            key=result['item_id']
            first_scores.setdefault(key,result['score'])
            attempt_counts[key]=attempt_counts.get(key,0)+1
        latest_attempts={r['item_id']:r for r in results}
        for item in p['tasks']+p['remediations']:
            latest=latest_attempts.get(item['id'],{})
            item['assessment_count']=attempt_counts.get(item['id'],0)
            item['first_assessment_score']=first_scores.get(item['id'])
            item['latest_assessment_score']=latest.get('score')
            item['latest_assessment_at']=latest.get('created_at')
            from app.services.prerequisite_status import status as prerequisite_status
            item['prerequisite_status']=prerequisite_status(item.get('prerequisites',[]),mastered)
            item['locked']=item['prerequisite_status']['locked']
            item['checkin']=one(db,'SELECT * FROM checkins WHERE path_id=:p AND item_id=:i',p=id,i=item['id'])
        p['requires_refresh']=p['fingerprint']!=fingerprint(db,user['id'],p['goal_id'])
        p.update(presentation)
        from app.services.planning import source_changed
        p['source_refresh_required']=any(source_changed(db,user,source) for source in p['sources'])
        warnings=[]
        for rejected in rows(db,"SELECT validation FROM paths WHERE goal_id=:g AND status='rejected' ORDER BY created_at DESC LIMIT 3",g=p['goal_id']):
            warnings.extend(json.loads(rejected['validation']).get('triggers',[]))
        p['replan_warnings']=list(dict.fromkeys(warnings))
        return p


def path_presentation(db,p,user,active_id=None):
    """Use the generating run's immutable number and expose known acceptance blockers."""
    from app.services.planning import source_changed
    origin=one(db,'SELECT sequence_number,kind,execution_mode FROM agent_runs WHERE result_id=:p',p=p['id'])
    if active_id is None:
        active=one(db,"SELECT id FROM paths WHERE goal_id=:g AND status='active'",g=p['goal_id'])
        active_id=active['id'] if active else None
    metadata=p['validation'] if isinstance(p['validation'],dict) else json.loads(p['validation'])
    sources=p['sources'] if isinstance(p['sources'],list) else json.loads(p['sources'])
    reason=None;historical=False
    if p['status']=='pending_acceptance':
        historical=metadata.get('previous')!=active_id
        goal=one(db,'SELECT status,version FROM goals WHERE id=:g',g=p['goal_id'])
        if historical:reason='当前学习路径已变化，请重新生成候选路径'
        elif goal['status']=='archived':reason='目标已归档，不能保存候选路径'
        elif p['content_status']!='verified':reason='候选路径尚未通过内容校验'
        elif metadata.get('mode')=='initial' and not one(db,'SELECT id FROM diagnoses WHERE goal_id=:g AND goal_version=:v AND attempt_id IS NOT NULL LIMIT 1',g=p['goal_id'],v=goal['version']):reason='请先完成并提交当前目标的首次诊断'
        elif not metadata.get('execution',json.loads(p['tasks']) if isinstance(p['tasks'],str) else p['tasks']):reason='这份候选路径没有待学任务，请重新生成'
        elif p['fingerprint']!=fingerprint(db,user['id'],p['goal_id']):reason='规划输入已变化，请重新生成候选路径'
        elif any(source_changed(db,user,source) for source in sources):reason='资料权限或版本已变化，请重新生成候选路径'
    return {'sequence_number':origin['sequence_number'] if origin else None,
            'planning_kind':origin['kind'] if origin else None,
            'execution_mode':origin['execution_mode'] if origin else None,
            'model_applied':bool(metadata.get('cloud_called')),
            'model_fallback_reason':metadata.get('model_fallback_reason'),
            'historical_candidate':historical,
            'can_accept':p['status']=='pending_acceptance' and reason is None,
            'accept_block_reason':reason}

@router.post('/paths/{id}/accept')
def accept(id:str,user=Depends(current_user)):
    with transaction() as db:
        p=one(db,'SELECT * FROM paths WHERE id=:id AND student_id=:u',id=id,u=user['id'])
        if not p: fail(404,'路径不存在')
        if p['status']=='active': return {'ok':True}
        if p['status']!='pending_acceptance' or p['content_status']!='verified': fail(409,'路径尚不满足接受条件')
        recent=rows(db,"SELECT id FROM paths WHERE goal_id=:g AND status='pending_acceptance' ORDER BY created_at DESC,rowid DESC LIMIT 5",g=p['goal_id'])
        if id not in {candidate['id'] for candidate in recent}:fail(409,'候选已超出最近五份，请重新生成')
        g=goal_access(db,user,p['goal_id'])
        metadata=json.loads(p['validation'])
        if metadata.get('mode')=='initial' and not one(db,'SELECT id FROM diagnoses WHERE goal_id=:g AND goal_version=:v AND attempt_id IS NOT NULL LIMIT 1',g=g['id'],v=g['version']):
            fail(409,'请先完成并提交当前目标的首次诊断，再保存学习路径','DIAGNOSIS_REQUIRED')
        if g['status']=='archived' or fingerprint(db,user['id'],g['id'])!=p['fingerprint']: fail(409,'预览已过期，请重新生成','STALE_PREVIEW')
        if g['class_id'] and not one(db,"SELECT 1 FROM memberships WHERE class_id=:c AND user_id=:u AND status='active'",c=g['class_id'],u=user['id']):
            fail(409,'班级关系已变化，请重新规划','STALE_PREVIEW')
        if g['class_id'] and class_access(db,user,g['class_id'])['status']!='active':fail(409,'关联班级已归档')
        from app.core.security import resource_access
        saved_sources=json.loads(p['sources'])
        for source in saved_sources:
            r=resource_access(db,user,source['resource_id'])
            private_owner=r['scope']=='private' and r['owner_id']==user['id']
            if (r['status']!='published' and not private_owner) or r['current_version']!=source['version_id']: fail(409,'来源已变化，请重新生成')
        items=json.loads(p['tasks']);minutes=sum(t['minutes'] for t in items)
        if not metadata.get('execution',items):
            fail(409,'这份历史预览没有待学任务，请重新评估目标','NO_PENDING_LEARNING_TASKS')
        if metadata.get('cloud_called') and metadata.get('method')!='time-planning-v1':
            from app.services.source_activity_review import source_activity_issues
            reviewed_sources=[]
            for source in saved_sources:
                version=one(db,'SELECT body FROM resource_versions WHERE id=:v',v=source['version_id'])
                if not version:fail(409,'来源正文已失效，请重新生成','EVIDENCE_CHANGED')
                reviewed_sources.append({**source,'excerpt':version['body']})
            cloud_skills=metadata.get('cloud_skill_ids')
            cloud_tasks=[item for item in metadata.get('execution',items) if cloud_skills is None or item['skill_id'] in cloud_skills]
            issues=source_activity_issues(cloud_tasks,reviewed_sources)
            if issues:fail(409,'预览活动与来源正文冲突，请重新生成并复核：'+issues[0],'SOURCE_ACTIVITY_CONFLICT')
        active=one(db,"SELECT id FROM paths WHERE goal_id=:g AND status='active'",g=g['id'])
        if (active['id'] if active else None)!=metadata.get('previous'):
            fail(409,'活动路径已变化，请重新生成候选','STALE_PREVIEW')
        remediations=metadata.get('remediations',[])
        minutes+=sum(t['minutes'] for t in remediations)
        if metadata.get('rules'):
            from app.services.planning_rules import validate
            state={'goal':g,'actor':user,'graph':metadata['graph'],'tasks':items,'remediations':remediations,
                   'execution':metadata['execution'],'sources':json.loads(p['sources']),
                   'schedule':metadata['schedule'],'schedule_pace':metadata.get('schedule_pace','early'),'preserved':metadata.get('preserved',[]),
                   'previous':one(db,'SELECT * FROM paths WHERE id=:id',id=metadata['previous']) if metadata.get('previous') else None}
            if not all(rule['passed'] for rule in validate(state,db)):fail(409,'路径规则重新审查失败，请重新生成')
        schedule=allocate(db,user['id'],minutes,g['due_date'],g['id'],g['weekly_minutes'],pace=metadata.get('schedule_pace','early'),topic_minutes=[item['minutes'] for item in metadata.get('execution',[])]) if minutes else []
        if schedule != metadata.get('schedule', schedule):
            fail(409,'排期已变化，请重新生成预览并确认','STALE_PREVIEW')
        run(db,"UPDATE paths SET status='superseded' WHERE goal_id=:g AND status='active'",g=g['id'])
        run(db,"UPDATE reservations SET status='cancelled' WHERE goal_id=:g AND source_type='path' AND status='active'",g=g['id'])
        run(db,"UPDATE remediation_tasks SET status='cancelled' WHERE path_id IN (SELECT id FROM paths WHERE goal_id=:g AND id!=:p) AND status IN ('active','candidate')",g=g['id'],p=id)
        run(db,"UPDATE remediation_tasks SET status='active' WHERE path_id=:p AND status='candidate'",p=id)
        run(db,"UPDATE paths SET status='active' WHERE id=:id",id=id)
        for s in schedule: insert(db,'reservations',id=uid(),student_id=user['id'],source_type='path',source_id=id,goal_id=g['id'],local_date=s['date'],minutes=s['minutes'])
        run(db,"UPDATE goals SET status='active' WHERE id=:id",id=g['id']);touch(db,user['id'])
        run(db,'UPDATE paths SET fingerprint=:f WHERE id=:id',f=fingerprint(db,user['id'],g['id']),id=id)
        from app.services.engineering_goals import context,event_key
        if context(db,g['id']):
            metadata['project_event_key']=event_key(db,g['id'])
            run(db,'UPDATE paths SET validation=:v WHERE id=:id',v=dump(metadata),id=id)
    return {'ok':True}

@router.post('/paths/{id}/reject')
def reject(id:str,user=Depends(current_user)):
    with transaction() as db:
        p=one(db,'SELECT * FROM paths WHERE id=:id AND student_id=:u',id=id,u=user['id'])
        if not p or p['status']!='pending_acceptance': fail(409,'预览不存在或已处理')
        run(db,"UPDATE paths SET status='rejected' WHERE id=:id",id=id)
        run(db,"UPDATE remediation_tasks SET status='rejected' WHERE path_id=:id AND status='candidate'",id=id)
    return {'ok':True,'message':'保留原路径，先修限制和延期风险仍然有效'}

@router.post('/check-ins')
def checkin(body:Checkin,user=Depends(current_user)):
    role(user,'student')
    with transaction() as db:
        p=one(db,"SELECT * FROM paths WHERE id=:id AND student_id=:u AND status='active'",id=body.path_id,u=user['id'])
        if not p: fail(404,'活动路径不存在')
        if goal_access(db,user,p['goal_id'])['status']=='archived': fail(409,'归档目标不能新增学习记录')
        old=one(db,'SELECT * FROM checkins WHERE path_id=:p AND item_id=:i',p=body.path_id,i=body.item_id)
        if old and (body.proportion < old['proportion'] or body.minutes < old['minutes']):
            fail(422,'累计完成比例和累计学习分钟不能减少')
        if old and all(old[key]==getattr(body,key) for key in ('proportion','minutes','difficulty','note')):
            return old
        item=next((t for t in json.loads(p['tasks'])+json.loads(p['validation']).get('remediations',[]) if t['id']==body.item_id),None)
        if not item: fail(404,'路径任务不存在')
        m=mastery(db,user['id'])
        from app.services.prerequisite_status import require
        require(item.get('prerequisites',[]),m)
        if old:
            id=old['id']
            run(db,'UPDATE checkins SET proportion=:p,minutes=:m,difficulty=:d,note=:n WHERE id=:id',p=body.proportion,m=body.minutes,d=body.difficulty,n=body.note,id=id)
        else:
            id=uid();insert(db,'checkins',id=id,student_id=user['id'],**body.model_dump(),created_at=now())
        if body.proportion>=1:
            run(db,"UPDATE remediation_tasks SET status='studied' WHERE id=:id AND path_id=:p",id=body.item_id,p=p['id'])
        # Release this work's planned minutes; actual minutes are counted independently.
        import math
        from app.services.planning import remaining_work
        before=item['minutes']-math.ceil(remaining_work(item,old['proportion'] if old else 0))
        after=item['minutes']-math.ceil(remaining_work(item,body.proportion))
        for day in item.get('dates',[]):
            released_before=min(before,day['minutes']);before-=released_before
            released_after=min(after,day['minutes']);after-=released_after
            remaining=released_after-released_before
            for r in rows(db,"SELECT * FROM reservations WHERE source_id=:p AND status='active' AND local_date=:d ORDER BY id",p=p['id'],d=day['date']):
                release=min(remaining,r['minutes']);remaining-=release
                run(db,'UPDATE reservations SET minutes=minutes-:m WHERE id=:id',m=release,id=r['id'])
                if remaining==0: break
        touch(db,user['id'])
    return {'id':id,'message':'已记录学习；掌握度仅由有效测验证据更新'}



@router.get('/paths/{id}/items/{item}/assessment')
def path_assessment(id: str, item: str, user=Depends(current_user)):
    from app.services.assessment_sessions import begin_session, session_dto
    with transaction() as db:
        return session_dto(db, begin_session(db, id, item, user))

@router.post('/paths/{id}/items/{item}/attempts')
def path_attempt(id: str, item: str, body: Submission, user=Depends(current_user)):
    from app.services.assessment_sessions import begin_session
    from app.api.question_bank import submit, Answers
    with transaction() as db:
        session = begin_session(db, id, item, user)
    return submit(session['id'], Answers(answers=body.answers, minutes=body.minutes), user)['result']


@router.get('/goals/{id}/learning-plans')
def learning_plans(id:str,user=Depends(current_user)):
    with transaction() as db:
        goal=goal_access(db,user,id)
        from app.services.engineering_goals import context
        ctx=context(db,id)
        from app.services.engineering_goals import time_variance,planning_scope_warning
        active=one(db,"SELECT * FROM paths WHERE goal_id=:g AND status='active'",g=id)
        paths=rows(db,"SELECT * FROM paths WHERE goal_id=:g AND student_id=:u AND status='active' ORDER BY created_at DESC,rowid DESC LIMIT 1",g=id,u=user['id']) + rows(db,"SELECT * FROM paths WHERE goal_id=:g AND student_id=:u AND status='pending_acceptance' ORDER BY created_at DESC,rowid DESC LIMIT 5",g=id,u=user['id'])
        path_summaries=[{**{key:p[key] for key in ('id','status','reason','created_at')},
                         **path_presentation(db,p,user,active['id'] if active else None)} for p in paths]
        return {
            'scope_warning':planning_scope_warning(db,id),
            'time_variance':time_variance(db,user['id'],active) if active else None,
            'diagnosed':bool(one(db,"SELECT id FROM diagnoses WHERE goal_id=:g AND goal_version=:v AND attempt_id IS NOT NULL",g=id,v=goal['version'])),
            'auto':{'enabled':bool(ctx['auto_enabled']),'engine':ctx['auto_mode'],'error':ctx['auto_error']} if ctx else None,
            'runs':rows(db,"SELECT id,kind,status,result_id,error,created_at,execution_mode,sequence_number, (SELECT CAST(json_extract(p.validation,'$.cloud_called') AS INTEGER) FROM paths p WHERE p.id=agent_runs.result_id) AS model_applied, (SELECT json_extract(p.validation,'$.model_fallback_reason') FROM paths p WHERE p.id=agent_runs.result_id) AS model_fallback_reason, CASE WHEN status='failed' AND execution_mode='cloud' AND json_extract(checkpoint,'$.last_agent')='PathBuildingAgent' AND (SELECT json_extract(s.output_summary,'$.code') FROM agent_steps s WHERE s.run_id=agent_runs.id ORDER BY s.rowid DESC LIMIT 1) IN ('MODEL_TIMEOUT','MODEL_NETWORK_ERROR') THEN 1 ELSE 0 END AS can_retry_review FROM agent_runs WHERE goal_id=:g AND actor_id=:u ORDER BY created_at DESC,rowid DESC LIMIT 10",g=id,u=user['id']),
            'paths':path_summaries
        }


@router.put('/goals/{id}/replan-settings')
def replan_settings(id:str,body:dict,user=Depends(current_user)):
    if type(body.get('enabled')) is not bool or body.get('engine','local') not in ('local','cloud'):
        fail(422,'自动重规划设置无效')
    with transaction() as db:
        goal=goal_access(db,user,id)
        if goal['status']=='archived':fail(409,'目标已归档')
        from app.services.engineering_goals import context,event_key
        ctx=context(db,id)
        if not ctx:fail(409,'该目标不支持自动重规划')
        active=one(db,"SELECT id FROM paths WHERE goal_id=:g AND status='active'",g=id)
        key=event_key(db,id) if active else None
        run(db,"UPDATE project_goal_contexts SET auto_enabled=:enabled,auto_mode=:mode,auto_last_key=:key,auto_error=NULL WHERE goal_id=:g",
            enabled=int(body['enabled']),mode=body.get('engine','local'),key=key,g=id)
    return {'ok':True}

@router.post('/paths/{id}/items/{item}/retests', status_code=201)
def path_retest(id: str, item: str, user=Depends(current_user)):
    from app.services.assessment_sessions import begin_session, session_dto
    with transaction() as db:
        return session_dto(db, begin_session(db, id, item, user, repeat=True))


@router.delete('/planning-runs/{id}')
def delete_planning_run(id:str,user=Depends(current_user)):
    with transaction() as db:
        record=one(db,"SELECT * FROM agent_runs WHERE id=:i AND actor_id=:u",i=id,u=user['id'])
        if not record: fail(404,'规划运行记录不存在')
        goal_access(db,user,record['goal_id'])
        run(db,"DELETE FROM agent_steps WHERE run_id IN (SELECT id FROM agent_runs WHERE id=:i AND status NOT IN ('queued','running'))",i=id)
        result=run(db,"DELETE FROM agent_runs WHERE id=:i AND status NOT IN ('queued','running')",i=id)
        if not result.rowcount: fail(409,'运行结束后才能删除记录')
        audit(db,user['id'],'planning_run_deleted',id)
    return {'ok':True}


@router.post('/planning-runs/{id}/retry-review',status_code=202)
def retry_review(id:str,background:BackgroundTasks,user=Depends(current_user)):
    from app.services.planning import execute
    with transaction() as db:
        record=one(db,"SELECT * FROM agent_runs WHERE id=:i AND actor_id=:u AND status='failed' AND execution_mode='cloud'",i=id,u=user['id'])
        if not record:fail(404,'审查运行不存在')
        goal=goal_access(db,user,record['goal_id'])
        step=one(db,"SELECT agent, output_summary FROM agent_steps WHERE run_id=:i ORDER BY rowid DESC LIMIT 1",i=id)
        state=json.loads(record['checkpoint'])
        if not step or step['agent']!='PlanReviewAgent' or json.loads(step['output_summary']).get('code') not in ('MODEL_TIMEOUT','MODEL_NETWORK_ERROR'):
            fail(409,'仅支持重试因超时或网络问题中断的审查')
        if goal['status']=='archived' or state.get('last_agent')!='PathBuildingAgent' or fingerprint(db,user['id'],goal['id'])!=state['fingerprint']:
            fail(409,'规划输入已变化，请重新生成')
        if one(db,"SELECT id FROM agent_runs WHERE goal_id=:g AND status IN ('queued','running')",g=goal['id']):
            fail(409,'已有规划运行，请等待完成')
        run(db,"UPDATE agent_runs SET status='queued',error=NULL,finished_at=NULL,retry_count=retry_count+1 WHERE id=:i",i=id)
    background.add_task(execute,id)
    return {'run_id':id,'status':'queued'}


@router.delete('/paths/{id}')
def delete_plan(id:str,user=Depends(current_user)):
    with transaction() as db:
        path=one(db,'SELECT * FROM paths WHERE id=:i AND student_id=:u',i=id,u=user['id'])
        if not path:fail(404,'学习路径不存在')
        goal_access(db,user,path['goal_id'])
        if path['status']=='deleted':return {'ok':True}
        if path['status'] not in ('active','pending_acceptance'):fail(409,'该路径已结束')
        if path['status']=='active' and one(db,"SELECT id FROM agent_runs WHERE goal_id=:g AND status IN ('queued','running')",g=path['goal_id']):
            fail(409,'规划正在运行，请等运行结束后再删除')
        run(db,"UPDATE paths SET status='deleted' WHERE id=:i",i=id)
        run(db,"UPDATE reservations SET status='cancelled' WHERE source_type='path' AND source_id=:i AND status='active'",i=id)
        run(db,"UPDATE remediation_tasks SET status='cancelled' WHERE path_id=:i AND status IN ('active','candidate')",i=id)
        touch(db,user['id'])
        audit(db,user['id'],'learning_plan_deleted',id)
    return {'ok':True}


@router.get('/paths/{id}/daily-study')
def daily_study_list(id:str,user=Depends(current_user)):
    return path_daily_study.listing(id,user)


@router.post('/paths/{id}/daily-study')
def daily_study_save(id:str,body:path_daily_study.DailyStudyInput,user=Depends(current_user)):
    return path_daily_study.record(id,body,user)


@router.post('/paths/{id}/daily-study/{record}/submit')
def daily_study_submit(id:str,record:str,body:dict,background:BackgroundTasks,user=Depends(current_user)):
    result,replan=path_daily_study.submit(id,record,body.get('answers'),user)
    if replan:
        goal_id,engine=replan
        try:
            result['replan']=queue_run(goal_id,'replan',background,'daily-study:'+record,user,engine)
        except HTTPException as exc:
            result['replan_message']=exc.detail.get('message',str(exc.detail)) if isinstance(exc.detail,dict) else str(exc.detail)
    return result


# Routes retained from the published main branch.
@router.post('/goals/course-route-preview')
def course_route_preview(body:dict,user=Depends(current_user)):
    role(user,'student')
    text=body.get('text')
    if not isinstance(text,str) or not 1<=len(text.strip())<=200:fail(422,'请填写200字以内的学习目标')
    if body.get('consent') is not True:fail(422,'请确认允许云端分析目标')
    with transaction() as db:
        entries=rows(db,"SELECT s.id,s.name,c.id course_id,c.name course_name FROM curriculum_catalog_skills s JOIN curriculum_catalog_courses c ON c.id=s.course_id WHERE c.status='published' AND c.assessment_mode!='project_rubric' AND s.status IN ('approved','published') ORDER BY c.id,s.id LIMIT 201")
    def gap(message):return {'cloud_called':False,'route':[],'gaps':[message]}
    if not entries:return gap('目录中还没有可用于推荐的已发布课程及审核知识点。可继续使用已有主题创建目标。')
    if len(entries)>200:return gap('已发布目录超出单次分析范围，需要先限定专业或课程。')
    from app.services.engineering_goals import model_call
    result,model_id=model_call('CourseRouteAdvisor',{'description':text.strip(),'catalog':entries,
        'selection_policy':[
            '先拆出学生明确要求的产出与约束，再选能够完成产出的最简单可行做法。课程名只说明知识点归属，不规定必须采用该课程的全部方法。',
            '逐项做必要性检查：若不学习某项，仍能按题意完成产出，则不将其列为直接目标。不得把自己选的设计风格、工具、可选优化或进阶做法变成必修。',
            '区分实现、解释和比较等动作。要求使用某语言不等于要求采用特定架构；明确指定的架构才属于约束。只要求解释原理时不增设编码任务。',
            '只列直接目标，由服务端按已审核关系补入必要先修。每个reason说明该项对应原目标的哪个要求。若目录没有精确覆盖，说明缺口，不用高级主题替代基础能力。'],
        'instruction':'按学习顺序列出达成目标直接需要的最少知识点。返回route数组，每项含id和reason；id只能来自目录。无匹配时返回空数组。gaps为未覆盖能力的字符串数组。不要安排学时或判断学生已掌握。'})
    known={r['id']:r for r in entries};route=[];seen=set()
    def checked(result):
        route=[];seen=set()
        items=result.get('route');gaps=result.get('gaps')
        if not isinstance(items,list) or len(items)>30 or not isinstance(gaps,list) or len(gaps)>12 or not all(isinstance(g,str) and 0<len(g.strip())<=300 for g in gaps):fail(503,'云端课程路线格式错误')
        for item in items:
            key=item.get('id') if isinstance(item,dict) else None
            if not isinstance(key,str) or key not in known or key in seen or not isinstance(item.get('reason'),str) or not 1<=len(item['reason'].strip())<=500:fail(503,'课程路线包含无效目录编号或理由')
            seen.add(key);route.append({**known[key],'reason':item['reason']})
        return route,gaps
    route,gaps=checked(result)
    excluded=[]
    initial=[r['id'] for r in route]
    if len(route)>1:
        reviewed,_=model_call('CourseRouteScopeReviewer',{
            'goal':text.strip(),'candidate':route,'catalog':[{'id':r['id'],'name':r['name']} for r in entries],
            'instruction':'独立检查候选路线。先写一个满足原目标的最小实例（编程目标用一行伪代码；解释目标用一句话），返回baseline。若用几个标量和运算即可实现函数，不能因为候选方案自行设计了一个类，就要求学生学习对象建模等额外概念。若学生明确要求建模，则应保留。对照最小实例重新从目录选择覆盖每个明确产出的基础能力，允许替换遗漏或选深的项；由系统补先修。返回route（id、reason）及gaps字符串数组。gaps仅列目录缺少的能力，无缺口请返回空数组，不要写剔除理由。不要依据课程标题推断实现方式。'})
        # Some reviewers explain omitted catalogue items in gaps. Keep these
        # rationales separate from missing capabilities and never add their IDs to scope.
        excluded=[]
        if isinstance(reviewed,dict) and isinstance(reviewed.get('gaps'),list) and len(reviewed['gaps'])<=12:
            unresolved=[]
            for entry in reviewed['gaps']:
                if isinstance(entry,dict) and set(entry)=={'id','reason'} and isinstance(entry['id'],str) and entry['id'] in known and isinstance(entry['reason'],str) and 0<len(entry['reason'].strip())<=500:
                    excluded.append(entry)
                else:unresolved.append(entry)
            reviewed={**reviewed,'gaps':unresolved}
        route,review_gaps=checked(reviewed)
        if any(e['id'] in {r['id'] for r in route} for e in excluded):fail(503,'复核结果同时选入和排除了同一知识点')

        gaps=list(dict.fromkeys(gaps+review_gaps))
    if not route:return {'route':[],'gaps':gaps or ['未匹配到支持目标的知识点'],'cloud_called':True}
    from app.services.engineering_goals import scope
    with transaction() as db:
        selected=[r['id'] for r in route]
        expanded,relation=scope(db,selected,pilot=True)
        if any(n['id'] not in known for n in expanded):return {'route':route,'gaps':gaps+['必要先修尚未发布，暂不能确认此范围'],'cloud_called':True}
        proposal=uid()
        analysis=dict(summary=text,skill_ids=selected,skills=expanded,relation_version=relation,
                      milestones=[],uncovered_capabilities=gaps,clarifications=[],route=route,initial_skill_ids=initial,review_notes=excluded)
        insert(db,'project_goal_proposals',id=proposal,student_id=user['id'],description=text,mode='course_route',
               analysis=dump(analysis),model_config_id=model_id,created_at=now())
    return {'route':route,'scope':expanded,'proposal_id':proposal,'gaps':gaps,'cloud_called':True}

@router.get('/goals/{id}/feasibility')
def feasibility(id:str,user=Depends(current_user),
                daily_minutes:int|None=Query(None,ge=1,le=1440),
                weekly_minutes:int|None=Query(None,ge=1,le=10080), due_date:date|None=None):
    with transaction() as db:
        g=goal_access(db,user,id)
        skills=json.loads(g['skills'])
        if not skills:return {'status':'missing_structure','required_minutes':None,'reasons':['请先确认目标知识点映射'],'proven_infeasible':False}
        from app.services.planning_rules import graph_snapshot
        graph,_=graph_snapshot(db,id)
        required_skills=set(skills)
        for node in reversed(graph):
            if node['id'] in required_skills: required_skills.update(node['prerequisites'])
        required=sum(s['minutes'] for s in graph if s['id'] in required_skills)
        try:
            overrides={key:value for key,value in {'daily_minutes':daily_minutes,'weekly_minutes':weekly_minutes}.items() if value is not None}
            schedule=allocate(db,user['id'],required,due_date.isoformat() if due_date else g['due_date'],id,g['weekly_minutes'],budget_override=overrides)
            from app.api.resources import visible
            text=''
            for resource in visible(db,user):
                if resource['status']!='published' and resource['scope']!='private':continue
                version=one(db,"SELECT body FROM resource_versions WHERE id=:id AND parse_status='ready' AND index_status='indexed'",id=resource['current_version'])
                if version:text+=version['body'].lower()+'\n'
            tokens=keywords(graph)
            gaps=[skill for skill in required_skills if not any(token.lower() in text for token in tokens[skill])]
            return {'status':'evidence_gap' if gaps else 'feasible','required_minutes':required,'schedule':schedule,
                    'missing_skills':gaps,'reasons':['缺少授权正文，请补充资料：'+','.join(gaps)] if gaps else [],'proven_infeasible':False}
        except HTTPException as exc:
            if exc.status_code!=409:raise
            return {'status':'budget_conflict','required_minutes':required,'schedule':[],'reasons':[exc.detail['message']],'budget_conflict':exc.detail.get('budget_conflict'),'proven_infeasible':True}

