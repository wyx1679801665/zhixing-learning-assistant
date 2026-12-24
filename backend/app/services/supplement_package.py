"""Persist name-based mapping drafts; publish reviewed prerequisite bundles atomically."""
import json
import unicodedata
from datetime import datetime, timezone, timedelta
from app.core.db import transaction,one,rows,run,insert,uid,now,dump,audit,DATA
from app.core.security import fail
from app.services import goal_supplement as supplement


def normalized(value):
    return ''.join(unicodedata.normalize('NFKC',value).casefold().split())


def choose(options,name):
    hits=[x for x in options if normalized(x['name'])==normalized(name)]
    return hits[0]['id'] if len(hits)==1 else None,len(hits)>1


def matched(db,options,name,kind):
    exact,ambiguous=choose(options,name)
    if exact or ambiguous:return exact,ambiguous
    allowed={x['id'] for x in options};hits=set()
    for row in rows(db,"SELECT p.payload,x.course_id,x.chapter_id,x.skill_id FROM supplement_packages p JOIN goal_supplement_publications x ON x.unit_id=p.unit_id WHERE p.status='published'"):
        previous=json.loads(row['payload']);original=json.loads(previous['root_payload'])
        if normalized(original[{'course':'course','chapter':'chapter','skill':'knowledge'}[kind]])==normalized(name) and row[kind+'_id'] in allowed:
            hits.add(row[kind+'_id'])
        if kind=='skill':
            for p in previous['prerequisites']:
                candidate=p['skill_id'] or 'supplement-skill-'+p['unit_id']
                if normalized(p['name'])==normalized(name) and candidate in allowed:hits.add(candidate)
    return next(iter(hits)) if len(hits)==1 else None,len(hits)>1


def get_unit(db,ident):
    item=one(db,'SELECT * FROM goal_supplement_units WHERE id=:i',i=ident)
    if not item:fail(404,'补充单元不存在')
    if item['status']!='approved':fail(409,'请先完成内容审核')
    return item,json.loads(item['payload'])


def catalog(db,course_id):
    return {'courses':rows(db,"SELECT id,name FROM curriculum_catalog_courses WHERE status='published' ORDER BY name"),
            'chapters':rows(db,'SELECT id,title AS name FROM learning_chapters WHERE course_id=:c ORDER BY position',c=course_id),
            'skills':rows(db,'SELECT DISTINCT s.id,s.name FROM curriculum_catalog_skills s JOIN curriculum_course_skills m ON m.skill_id=s.id WHERE m.course_id=:c ORDER BY s.name',c=course_id)}


def build(db,item,payload,course_override=None,explicit=False):
    options=catalog(db,None)
    course,ambiguous=matched(db,options['courses'],payload['course'],'course')
    if explicit:
        course=course_override;ambiguous=False
        if course and not any(x['id']==course for x in options['courses']):fail(422,'课程不存在或未发布')
    options=catalog(db,course)
    chapter,chapter_ambiguous=matched(db,options['chapters'],payload['chapter'],'chapter')
    skill,skill_ambiguous=matched(db,options['skills'],payload['knowledge'],'skill')
    prereqs=[]
    for name in payload['prerequisites']:
        selected,multiple=matched(db,options['skills'],name,'skill')
        prereqs.append({'name':name,'skill_id':selected,'ambiguous':multiple,'unit_id':uid(),
                        'state':'existing' if selected else 'missing','error':None,'token':None})
    return {'course_id':course,'chapter_id':chapter,'skill_id':skill,'course_ambiguous':ambiguous,
            'chapter_ambiguous':chapter_ambiguous,'skill_ambiguous':skill_ambiguous,
            'course_name':next((x['name'] for x in options['courses'] if x['id']==course),payload['course']),'chapter_name':payload['chapter'],'skill_name':payload['knowledge'],
            'root_payload':item['payload'],'prerequisites':prereqs}


def save(db,ident,payload):
    run(db,'UPDATE supplement_packages SET payload=:p,version=version+1,updated_at=:t WHERE unit_id=:i',p=dump(payload),t=now(),i=ident)


def ready_existing(db,course,skill):
    if not one(db,'SELECT 1 FROM curriculum_course_skills WHERE course_id=:c AND skill_id=:s',c=course,s=skill):return False
    phases={x['phase'] for x in rows(db,"SELECT DISTINCT phase FROM learning_question_versions WHERE course_id=:c AND skill_id=:s AND status='published'",c=course,s=skill)}
    material=one(db,"""SELECT 1 FROM learning_material_links l JOIN resources r ON r.id=l.resource_id
        JOIN resource_versions v ON v.id=l.resource_version_id
        WHERE l.course_id=:c AND l.skill_id=:s AND r.status='published' AND v.parse_status='ready'
        AND v.review_status='approved' AND length(trim(v.body))>0""",c=course,s=skill)
    return bool(material) and {'diagnostic','practice','retest'}<=phases


def issues(db,item,plan):
    problems=[]
    from fastapi import HTTPException
    payload=json.loads(item['payload'])
    try:
        supplement.validate_unit({**payload,'addressed_capability':payload.get('addressed_capability') or payload['knowledge']},
                                 [payload.get('addressed_capability') or payload['knowledge']])
    except HTTPException:problems.append('目标单元正文或三类题目不完整，需要修改后重新审核')
    if plan['course_id'] and not one(db,"SELECT id FROM curriculum_catalog_courses WHERE id=:i AND status='published'",i=plan['course_id']):problems.append('课程已失效，请重新选择')
    if plan['chapter_id'] and not one(db,'SELECT id FROM learning_chapters WHERE id=:i AND course_id=:c',i=plan['chapter_id'],c=plan['course_id']):problems.append('章节已不属于当前课程')
    if plan['skill_id'] and not one(db,'SELECT 1 FROM curriculum_course_skills WHERE skill_id=:s AND course_id=:c',s=plan['skill_id'],c=plan['course_id']):problems.append('目标知识点已不属于当前课程')
    if item['payload']!=plan['root_payload']:problems.append('目标内容已变化，请重新准备映射')
    for key,label in [('course','课程'),('chapter','章节'),('skill','目标知识点')]:
        if plan.get(key+'_ambiguous'):problems.append(label+'存在多个同名候选，请选择')
    names=[normalized(p['name']) for p in plan['prerequisites']]
    if len(set(names))!=len(names):problems.append('先修名称重复，请修改原单元后重新审核')
    if normalized(plan['skill_name']) in names:problems.append('目标知识点不能是自己的先修')
    selected=[p['skill_id'] for p in plan['prerequisites'] if p['skill_id']]
    if len(set(selected))!=len(selected):problems.append('多个先修不能映射为同一知识点')
    for p in plan['prerequisites']:
        if p['ambiguous']:problems.append(p['name']+'：存在同名歧义');continue
        if p['skill_id']:
            if p['skill_id']==plan['skill_id']:problems.append(p['name']+'：先修不能指向目标自身')
            if not one(db,'SELECT 1 FROM curriculum_course_skills WHERE course_id=:c AND skill_id=:s',c=plan['course_id'],s=p['skill_id']):
                problems.append(p['name']+'：所选知识点不属于当前课程')
        if not p['skill_id'] or not ready_existing(db,plan['course_id'],p['skill_id']):
            child=one(db,'SELECT status,payload FROM goal_supplement_units WHERE id=:i',i=p['unit_id'])
            if not child or child['status']!='approved':problems.append(p['name']+'：先修草稿尚未审核通过')
            elif json.loads(child['payload']).get('prerequisites'):problems.append(p['name']+'：存在更早的先修依赖，需要人工核对')
    if plan['skill_id']:
        from app.services.curriculum_structure import topological_order
        relation=one(db,'SELECT id FROM curriculum_relation_versions WHERE active=1')
        edges=rows(db,'SELECT before_id,after_id,kind FROM curriculum_skill_prerequisites WHERE version_id=:v',v=relation['id'] if relation else '')
        nodes={r['id'] for r in rows(db,'SELECT id FROM curriculum_catalog_skills')}
        for p in plan['prerequisites']:
            before=p['skill_id'] or 'supplement-skill-'+p['unit_id'];nodes.add(before)
            edges.append({'before_id':before,'after_id':plan['skill_id'],'kind':'required'})
        try:topological_order(nodes,edges)
        except ValueError:problems.append('先修映射存在循环或重复关系，请调整')
    return problems


def view(db,ident):
    item,payload=get_unit(db,ident)
    record=one(db,'SELECT * FROM supplement_packages WHERE unit_id=:i',i=ident)
    if not record:return None
    plan=json.loads(record['payload'])
    for p in plan['prerequisites']:
        p['needs_content']=not p['skill_id'] or not ready_existing(db,plan['course_id'],p['skill_id'])
        child=one(db,'SELECT status,payload,review_comment FROM goal_supplement_units WHERE id=:i',i=p['unit_id'])
        if child:p['draft']={**child,'payload':json.loads(child['payload'])}
    return {'version':record['version'],'status':record['status'],'plan':plan,'options':catalog(db,plan['course_id']),
            'issues':issues(db,item,plan),'planned_ids':{'course':plan['course_id'] or 'supplement-course-'+ident,
            'chapter':plan['chapter_id'] or 'supplement-chapter-'+ident,'skill':plan['skill_id'] or 'supplement-skill-'+ident}}


def prepare(ident,user):
    with transaction() as db:
        item,payload=get_unit(db,ident)
        if any(p['unit_id']==ident for row in rows(db,'SELECT payload FROM supplement_packages') for p in json.loads(row['payload'])['prerequisites']):
            fail(409,'该先修属于已有课程包，请从原课程包统一处理')
        if not one(db,'SELECT unit_id FROM supplement_packages WHERE unit_id=:i',i=ident):
            insert(db,'supplement_packages',unit_id=ident,payload=dump(build(db,item,payload)),created_at=now(),updated_at=now())
            audit(db,user['id'],'supplement_mapping_prepared',ident)
        return view(db,ident)


def update(ident,user,body):
    for key in ('course_id','chapter_id','skill_id'):
        if key in body and body[key] is not None and (not isinstance(body[key],str) or not body[key]):fail(422,'映射选择格式错误')
    with transaction() as db:
        item,payload=get_unit(db,ident)
        record=one(db,'SELECT * FROM supplement_packages WHERE unit_id=:i',i=ident)
        if not record or record['version']!=body.get('version'):fail(409,'方案已变化，请刷新')
        if record['status']!='draft':fail(409,'课程包已发布')
        plan=json.loads(record['payload'])
        if any(p['state']=='generating' for p in plan['prerequisites']):fail(409,'生成中，请稍后修改映射')
        if 'course_id' in body:
            previous=plan
            plan=build(db,item,payload,body['course_id'],True)
            for p,old in zip(plan['prerequisites'],previous['prerequisites']):
                for key in ('unit_id','state','error','token'):
                    p[key]=old[key]
        else:
            opts=catalog(db,plan['course_id'])
            for key,group in [('chapter_id','chapters'),('skill_id','skills')]:
                if key in body:
                    value=body[key]
                    if value and not any(x['id']==value for x in opts[group]):fail(422,'选择不属于当前课程')
                    plan[key]=value;plan[key.replace('_id','_ambiguous')]=False
            if 'prerequisites' in body:
                values=body['prerequisites']
                if not isinstance(values,list) or len(values)!=len(plan['prerequisites']):fail(422,'先修映射数量错误')
                for p,value in zip(plan['prerequisites'],values):
                    if value is not None and (not isinstance(value,str) or not value):fail(422,'先修选择格式错误')
                    if value and not any(x['id']==value for x in opts['skills']):fail(422,'先修不属于当前课程')
                    p['skill_id']=value;p['ambiguous']=False
        plan.pop('recommendation',None)
        save(db,ident,plan);audit(db,user['id'],'supplement_mapping_updated',ident)
        return view(db,ident)


def recommend(ident,user):
    with transaction() as db:
        get_unit(db,ident)
        record=one(db,"SELECT * FROM supplement_packages WHERE unit_id=:i AND status='draft'",i=ident)
        if not record:fail(409,'请先准备映射')
        plan=json.loads(record['payload']);options=catalog(db,plan['course_id'])
    course_mode=not plan['course_id']
    response,_=supplement.model_call('GoalDiagnosisAgent',{'operation':'supplement-mapping-candidates-v1',
        'requested':{'course':plan['course_name'],'chapter':plan['chapter_name'],'knowledge':plan['skill_name'],'prerequisites':[p['name'] for p in plan['prerequisites']]},
        'candidates':{'courses':options['courses']} if course_mode else {'chapters':options['chapters'],'skills':options['skills']},
        'instruction':'只推荐给定候选中语义一致的已有项目，不得编造ID；无合适项用null。说明差异和依据，供管理员确认。',
        'output':({'course_id':None,'reason':'推荐依据或无匹配原因'} if course_mode else
                  {'chapter_id':None,'skill_id':None,'prerequisites':[None for p in plan['prerequisites']],'reason':'逐项推荐依据与差异'})})
    if not isinstance(response,dict) or not isinstance(response.get('reason'),str) or len(response['reason'])>2000:fail(503,'推荐结果格式错误')
    selection={}
    for key,group in ([('course_id','courses')] if course_mode else [('chapter_id','chapters'),('skill_id','skills')]):
        value=response.get(key)
        if value is not None and (not isinstance(value,str) or value not in {x['id'] for x in options[group]}):fail(503,'模型推荐了候选范围之外的编号')
        selection[key]=value
    if not course_mode:
        values=response.get('prerequisites')
        if not isinstance(values,list) or len(values)!=len(plan['prerequisites']):fail(503,'模型推荐的先修数量错误')
        if any(v is not None and (not isinstance(v,str) or v not in {x['id'] for x in options['skills']}) for v in values):fail(503,'模型推荐了候选范围之外的先修编号')
        selection['prerequisites']=values
    with transaction() as db:
        current=one(db,'SELECT version FROM supplement_packages WHERE unit_id=:i',i=ident)
        if current['version']!=record['version']:fail(409,'推荐期间方案已变化，请重新推荐')
        plan['recommendation']={'selection':selection,'reason':response['reason']}
        save(db,ident,plan);audit(db,user['id'],'supplement_mapping_recommended',ident)
        return view(db,ident)


def generate(ident,index,user):
    token=uid()
    with transaction() as db:
        item,payload=get_unit(db,ident)
        record=one(db,"SELECT * FROM supplement_packages WHERE unit_id=:i AND status='draft'",i=ident)
        if not record:fail(409,'请先准备映射')
        plan=json.loads(record['payload'])
        if not 0<=index<len(plan['prerequisites']):fail(404,'先修项不存在')
        p=plan['prerequisites'][index]
        if p['skill_id'] and ready_existing(db,plan['course_id'],p['skill_id']):fail(409,'该先修已有完整内容')
        if one(db,'SELECT id FROM goal_supplement_units WHERE id=:i',i=p['unit_id']):fail(409,'草稿已生成，请编辑或审核')
        if p['state']=='generating' and datetime.fromisoformat(p['started_at'])>datetime.now(timezone.utc)-timedelta(minutes=10):fail(409,'该先修正在生成')
        p.update(state='generating',token=token,started_at=now(),error=None);save(db,ident,plan)
    try:
        response,config=supplement.model_call('GoalDiagnosisAgent',{'operation':'supplement-prerequisite-v1',
            'knowledge':p['name'],'course':plan['course_name'],'target':plan['skill_name'],
            'instruction':'生成一个基础先修教学单元。只返回unit对象，addressed_capability和knowledge必须等于knowledge输入。正文至少200字；初测、练习、重测各一题，题干不同，选项2至6个，answer为从0开始的索引。准确填写更早先修名称，不递归生成，不伪造来源。',
            'output':{'unit':{'addressed_capability':p['name'],'course':plan['course_name'],'chapter':'基础先修',
                'knowledge':p['name'],'prerequisites':[],'body':'教学正文',
                'questions':[{'phase':phase,'prompt':'题干','options':['选项一','选项二'],'answer':0,'explanation':'解析'} for phase in ('diagnostic','practice','retest')]}}})
        child=response.get('unit') if isinstance(response,dict) else None
        supplement.validate_unit(child,[p['name']])
        if child['knowledge']!=p['name']:fail(503,'模型生成的知识点偏离先修名称')
        child['course']=plan['course_name'];child['chapter']='基础先修'
        with transaction() as db:
            current=one(db,'SELECT payload FROM supplement_packages WHERE unit_id=:i',i=ident)
            latest=json.loads(current['payload']);entry=latest['prerequisites'][index]
            if entry.get('token')!=token:fail(409,'生成期间映射已变化')
            ordinal=one(db,'SELECT COALESCE(MAX(ordinal),-1)+1 AS n FROM goal_supplement_units WHERE proposal_id=:p',p=item['proposal_id'])['n']
            insert(db,'goal_supplement_units',id=p['unit_id'],proposal_id=item['proposal_id'],student_id=item['student_id'],
                   ordinal=ordinal,payload=dump(child),status='pending_review',created_at=now())
            entry.update(state='generated',token=None,error=None);save(db,ident,latest)
            audit(db,user['id'],'supplement_prerequisite_generated',p['unit_id'])
            return view(db,ident)
    except Exception:
        with transaction() as db:
            current=one(db,'SELECT payload FROM supplement_packages WHERE unit_id=:i',i=ident)
            latest=json.loads(current['payload']);entry=latest['prerequisites'][index]
            if entry.get('token')==token:
                entry.update(state='failed',token=None,error='生成失败，请检查服务提示后重试');save(db,ident,latest)
        raise


def edit_child(ident,index,user,body):
    with transaction() as db:
        record=one(db,"SELECT * FROM supplement_packages WHERE unit_id=:i AND status='draft'",i=ident)
        if not record:fail(404,'待发布课程包不存在')
        if record['version']!=body.get('version'):fail(409,'方案已变化，请刷新')
        plan=json.loads(record['payload'])
        if not 0<=index<len(plan['prerequisites']):fail(404,'先修项不存在')
        p=plan['prerequisites'][index];payload=body.get('payload')
        supplement.validate_unit(payload,[p['name']])
        if payload['knowledge']!=p['name']:fail(422,'请保持先修知识点名称一致')
        if not one(db,'SELECT id FROM goal_supplement_units WHERE id=:i',i=p['unit_id']):fail(404,'请先生成草稿')
        payload['course']=plan['course_name']
        run(db,"UPDATE goal_supplement_units SET payload=:p,status='pending_review',reviewer_id=NULL,reviewed_at=NULL,review_comment='' WHERE id=:i",p=dump(payload),i=p['unit_id'])
        save(db,ident,plan);audit(db,user['id'],'supplement_prerequisite_edited',p['unit_id'])
        return view(db,ident)


def publish(ident,user,body):
    files=[]
    try:
        with transaction() as db:
            item,payload=get_unit(db,ident)
            record=one(db,'SELECT * FROM supplement_packages WHERE unit_id=:i',i=ident)
            if not record or record['version']!=body.get('version'):fail(409,'方案已变化，请刷新后核对')
            if body.get('confirmed') is not True:fail(422,'请确认课程包内容与映射')
            if record['status']!='draft':fail(409,'课程包已发布')
            plan=json.loads(record['payload']);problems=issues(db,item,plan)
            if problems:fail(409,'；'.join(problems))
            course=plan['course_id'];before=[]
            if not course:
                course='supplement-course-'+ident
                insert(db,'curriculum_catalog_courses',id=course,name=plan['course_name'],category='管理员审核工程补充',
                       elective=1,assessment_mode='single_choice',status='published',source_basis='管理员审核课程包')
            for p in plan['prerequisites']:
                if p['skill_id'] and ready_existing(db,plan['course_id'],p['skill_id']):before.append(p['skill_id']);continue
                storage=uid()+'.txt';files.append(storage)
                result=supplement._publish_impl(p['unit_id'],user,{'confirmed':True,'course_id':course,'skill_id':p['skill_id'],'prerequisite_skill_ids':[]},storage,db)
                course=result['course_id'];before.append(result['skill_id'])
            storage=uid()+'.txt';files.append(storage)
            result=supplement._publish_impl(ident,user,{'confirmed':True,'course_id':course,
                'chapter_id':plan['chapter_id'],'skill_id':plan['skill_id'],'prerequisite_skill_ids':before},storage,db)
            run(db,"UPDATE supplement_packages SET status='published',version=version+1,updated_at=:t WHERE unit_id=:i",t=now(),i=ident)
            audit(db,user['id'],'supplement_package_published',ident)
            return result
    except Exception:
        for filename in files:(DATA/'files'/filename).unlink(missing_ok=True)
        raise
