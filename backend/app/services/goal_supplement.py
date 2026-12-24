"""Generate missing curriculum material as explicit, unpublished proposal drafts."""
import hashlib,json
from app.core.db import DATA,transaction,one,rows,run,insert,uid,now,dump,audit
from app.core.security import fail
from app.services.engineering_goals import model_call


def validate_unit(unit,visible_missing):
    if not isinstance(unit,dict):fail(503,'补充单元格式错误，请重试','MODEL_SCHEMA_INVALID')
    if unit.get('addressed_capability') not in visible_missing:
        fail(503,'补充单元未对应本次能力缺口，请重试','MODEL_SCOPE_INVALID')
    for key,limit in [('course',200),('chapter',200),('knowledge',200),('body',8000)]:
        if not isinstance(unit.get(key),str) or not unit[key].strip() or len(unit[key])>limit:fail(503,'补充字段错误：'+key,'MODEL_SCHEMA_INVALID')
    if len(unit['body'])<200:fail(503,'补充正文不足200字','MODEL_SCHEMA_INVALID')
    if not isinstance(unit.get('prerequisites'),list) or len(unit['prerequisites'])>12 or any(not isinstance(v,str) or len(v)>200 for v in unit['prerequisites']):fail(503,'先修格式错误','MODEL_SCHEMA_INVALID')
    qs=unit.get('questions')
    if (not isinstance(qs,list) or len(qs)!=3 or
            any(not isinstance(q,dict) or not isinstance(q.get('phase'),str) or
                not isinstance(q.get('prompt'),str) for q in qs) or
            {q['phase'] for q in qs}!={'diagnostic','practice','retest'} or
            len({q['prompt'].strip() for q in qs})!=3):
        fail(503,'补充单元须有题干不同的初测、练习、重测各一题','MODEL_SCHEMA_INVALID')
    for q in qs:
        opts=q.get('options',[]) if isinstance(q,dict) else []
        if not isinstance(opts,list) or not 2<=len(opts)<=6 or any(not isinstance(o,str) or not o.strip() or len(o)>1000 for o in opts) or len({o.strip() for o in opts})!=len(opts) or type(q.get('answer')) is not int or not 0<=q['answer']<len(opts):fail(503,'题目选项答案格式错误','MODEL_SCHEMA_INVALID')
        if q.get('phase') not in ('diagnostic','practice','retest') or any(not isinstance(q.get(k),str) or not q[k].strip() or len(q[k])>4000 for k in ('prompt','explanation')):fail(503,'题干解释格式错误','MODEL_SCHEMA_INVALID')


def generate(proposal_id,user):
    with transaction() as db:
        p=one(db,'SELECT * FROM project_goal_proposals WHERE id=:i AND student_id=:u',i=proposal_id,u=user['id'])
        if not p:fail(404,'目标解析提案不存在')
        if one(db,"SELECT id FROM goal_supplement_units WHERE proposal_id=:p AND status='pending_review'",p=proposal_id):
            fail(409,'已有补充单元待审核，请等待管理员处理')
        analysis=json.loads(p['analysis'])
    missing=analysis.get('uncovered_capabilities',[])
    if (not isinstance(missing,list) or not missing or
            any(not isinstance(value,str) or not value.strip() for value in missing)):
        fail(409,'当前目标没有已确认的能力缺口，请重新解析目标后再申请补充草稿')
    visible_missing=missing[:6]
    response,config=model_call('GoalDiagnosisAgent',{'operation':'missing-curriculum-draft-v2','goal':p['description'][:1200],
        'matched_skills':analysis.get('skills',[])[:12],'missing':visible_missing,
        'output':{'units':[{'addressed_capability':'从missing数组逐字复制的一项能力缺口','course':'课程名','chapter':'章节名','knowledge':'知识点名','prerequisites':['前置知识名称'],'body':'中文原创教学正文，200至500字','questions':[{'phase':'diagnostic','prompt':'完整题干','options':['选项A','选项B'],'answer':0,'explanation':'简短解析'},{'phase':'practice','prompt':'不同题干','options':['选项A','选项B'],'answer':0,'explanation':'简短解析'},{'phase':'retest','prompt':'不同题干','options':['选项A','选项B'],'answer':0,'explanation':'简短解析'}]}]},
        'instruction':'只生成1个最急需的补充单元，addressed_capability必须逐字复制missing数组中的一项，正文与三道题须围绕该能力缺口。正文200至500个中文字，题目严格3道，初测、练习、重测各1道，题干互不重复。用简洁JSON控制输出长度。分析真实能力，不固定使用任何学科示例；不捏造外部来源。所有内容仅为AI待审核草稿，不声称已发布或已掌握。'})
    units=response.get('units') if isinstance(response,dict) else None
    if not isinstance(units,list) or len(units)!=1:fail(503,'模型须返回恰好1个补充单元，请重试','MODEL_SCHEMA_INVALID')
    for unit in units:validate_unit(unit,visible_missing)
    with transaction() as db:
        current=one(db,'SELECT analysis FROM project_goal_proposals WHERE id=:i AND student_id=:u',i=proposal_id,u=user['id'])
        if not current:fail(404,'解析提案已删除')
        if current['analysis']!=p['analysis']:
            fail(409,'生成期间提案已变化，请重新申请')
        if one(db,"SELECT id FROM goal_supplement_units WHERE proposal_id=:p",p=proposal_id):
            fail(409,'此提案已有补充审核记录；请新建提案以生成新版')
        saved=json.loads(current['analysis']);saved['supplement_draft']={'status':'pending_review','origin':'model_generated','model_config_id':config,'unit_count':len(units)}
        run(db,'UPDATE project_goal_proposals SET analysis=:a WHERE id=:i',a=dump(saved),i=proposal_id)
        for ordinal,unit in enumerate(units):
            insert(db,'goal_supplement_units',id=uid(),proposal_id=proposal_id,student_id=user['id'],
                   ordinal=ordinal,payload=dump(unit),status='pending_review',created_at=now())
        audit(db,user['id'],'goal_supplement_generated',proposal_id)
    return {'status':'pending_review','units':[{'addressed_capability':u['addressed_capability'],'course':u['course'],'chapter':u['chapter'],'knowledge':u['knowledge'],'body':u['body'],'question_count':len(u['questions'])} for u in units],
        'message':'补充草稿已保存；未经审核不作为正式课程证据或诊断题，答案不返回学生。'}

def student_status(proposal_id,user):
    with transaction() as db:
        if not one(db,'SELECT id FROM project_goal_proposals WHERE id=:p AND student_id=:u',p=proposal_id,u=user['id']):
            fail(404,'目标提案不存在')
        units=rows(db,'''SELECT u.id,u.ordinal,u.status,u.review_comment,u.created_at,u.reviewed_at,u.payload,
            p.course_id,p.skill_id,p.published_at FROM goal_supplement_units u
            LEFT JOIN goal_supplement_publications p ON p.unit_id=u.id
            WHERE u.proposal_id=:proposal ORDER BY u.ordinal''',proposal=proposal_id)
    for unit in units:
        payload=json.loads(unit.pop('payload'))
        capability=payload.get('addressed_capability')
        unit['addressed_capability']=capability if isinstance(capability,str) else None
    return {'items':units}

def review_queue(user):
    with transaction() as db:
        child_ids={p['unit_id'] for row in rows(db,'SELECT payload FROM supplement_packages') for p in json.loads(row['payload'])['prerequisites']}
        result=rows(db,"""SELECT u.*,p.description,x.published_at FROM goal_supplement_units u
            JOIN project_goal_proposals p ON p.id=u.proposal_id
            LEFT JOIN goal_supplement_publications x ON x.unit_id=u.id
            WHERE u.status='pending_review' OR (u.status='approved' AND x.unit_id IS NULL)
            ORDER BY u.created_at,u.id LIMIT 100""")
    result=[item for item in result if item['id'] not in child_ids]
    for item in result:item['payload']=json.loads(item['payload'])
    return result

def review(unit_id,user,approved,comment,expected_payload=None):
    if not isinstance(comment,str) or not comment.strip() or len(comment)>1000:
        fail(422,'请填写审核依据，最多1000字')
    with transaction() as db:
        unit=one(db,'SELECT * FROM goal_supplement_units WHERE id=:i',i=unit_id)
        if not unit:fail(404,'补充单元不存在')
        if unit['status']!='pending_review':fail(409,'补充单元已审核')
        if expected_payload is not None and json.loads(unit['payload'])!=expected_payload:fail(409,'内容已变化，请刷新后重新审核')
        status='approved' if approved else 'rejected'
        run(db,'UPDATE goal_supplement_units SET status=:s,reviewer_id=:u,review_comment=:c,reviewed_at=:t WHERE id=:i',
            s=status,u=user['id'],c=comment.strip(),t=now(),i=unit_id)
        audit(db,user['id'],'goal_supplement_'+status,unit_id,comment.strip())
    return {'id':unit_id,'status':status}

def mapping_suggestion(unit_id):
    with transaction() as db:
        item=one(db,'SELECT status,payload FROM goal_supplement_units WHERE id=:i',i=unit_id)
        if not item:fail(404,'补充单元不存在')
        if item['status']!='approved':fail(409,'请先完成内容审核')
        payload=json.loads(item['payload'])
        courses=rows(db,"SELECT id FROM curriculum_catalog_courses WHERE name=:n AND status='published'",n=payload['course'])
        course_id=courses[0]['id'] if len(courses)==1 else None
        def unique(sql,**params):
            found=rows(db,sql,**params)
            return found[0]['id'] if len(found)==1 else None
        chapter_id=unique('SELECT id FROM learning_chapters WHERE course_id=:c AND title=:n',c=course_id,n=payload['chapter']) if course_id else None
        skill_id=unique('SELECT s.id FROM curriculum_catalog_skills s JOIN curriculum_course_skills m ON m.skill_id=s.id WHERE m.course_id=:c AND s.name=:n',c=course_id,n=payload['knowledge']) if course_id else None
        prerequisites=[unique('SELECT s.id FROM curriculum_catalog_skills s JOIN curriculum_course_skills m ON m.skill_id=s.id WHERE m.course_id=:c AND s.name=:n',c=course_id,n=name) if course_id else None for name in payload['prerequisites']]
        return {'course_id':course_id,'chapter_id':chapter_id,'skill_id':skill_id,'prerequisite_skill_ids':prerequisites,'course_matches':len(courses),
                'planned_ids':{'course_id':course_id or 'supplement-course-'+unit_id,
                               'chapter_id':chapter_id or 'supplement-chapter-'+unit_id,
                               'skill_id':skill_id or 'supplement-skill-'+unit_id,
                               'prerequisite_skill_ids':[sid or 'supplement-prereq-'+unit_id+'-'+str(i+1) for i,sid in enumerate(prerequisites)]},
                'unresolved_prerequisites':[name for name,sid in zip(payload['prerequisites'],prerequisites) if sid is None]}

def publish(unit_id,user,mapping):
    with transaction() as db:
        packages=rows(db,'SELECT unit_id,payload FROM supplement_packages')
        if any(p['unit_id']==unit_id or any(c['unit_id']==unit_id for c in json.loads(p['payload'])['prerequisites']) for p in packages):
            fail(409,'该单元属于课程包，请从课程包入口统一发布')
    storage=uid()+'.txt'
    try:return _publish_impl(unit_id,user,mapping,storage)
    except Exception:
        (DATA/'files'/storage).unlink(missing_ok=True)
        raise

def _publish_impl(unit_id,user,mapping,storage,connection=None):
    if not isinstance(mapping,dict) or mapping.get('confirmed') is not True:
        fail(422,'请确认课程、知识点、先修和题目审核结果')
    for key in ('course_id','chapter_id','skill_id'):
        if mapping.get(key) is not None and (not isinstance(mapping[key],str) or not mapping[key].strip()):
            fail(422,key+'不合法')
    prerequisite_ids=mapping.get('prerequisite_skill_ids',[])
    if not isinstance(prerequisite_ids,list) or any(not isinstance(x,str) or not x for x in prerequisite_ids):
        fail(422,'先修知识点映射不合法')
    from contextlib import nullcontext
    with (nullcontext(connection) if connection is not None else transaction()) as db:
        item=one(db,'SELECT * FROM goal_supplement_units WHERE id=:i',i=unit_id)
        if not item:fail(404,'补充单元不存在')
        if item['status']!='approved':fail(409,'补充单元尚未通过内容审核')
        if one(db,'SELECT unit_id FROM goal_supplement_publications WHERE unit_id=:i',i=unit_id):
            fail(409,'补充单元已发布')
        payload=json.loads(item['payload']);questions=payload['questions']
        phases={q['phase'] for q in questions}
        if len(questions)!=3 or phases!={'diagnostic','practice','retest'} or len({q['prompt'].strip() for q in questions})!=3:
            fail(409,'正式发布需初测、练习、重测各一题且题干互不重复')
        if len(prerequisite_ids)!=len(payload['prerequisites']) or len(set(prerequisite_ids))!=len(prerequisite_ids):
            fail(422,'请按顺序为每条先修建议映射一个不同的知识点')
        course_id=mapping.get('course_id')
        if course_id:
            course=one(db,'SELECT id FROM curriculum_catalog_courses WHERE id=:i',i=course_id)
            if not course:fail(404,'课程不存在')
        else:
            course_id='supplement-course-'+unit_id
            insert(db,'curriculum_catalog_courses',id=course_id,name=payload['course'],
                   category='管理员审核工程补充',elective=1,assessment_mode='single_choice',
                   status='published',source_basis='模型原创草稿；管理员内容审核；非官方课程大纲')
        chapter_id=mapping.get('chapter_id')
        if chapter_id:
            if not one(db,'SELECT id FROM learning_chapters WHERE id=:i AND course_id=:c',i=chapter_id,c=course_id):
                fail(422,'章节不属于指定课程')
        else:
            chapter_id='supplement-chapter-'+unit_id
            position=one(db,'SELECT COALESCE(MAX(position),0)+1 AS n FROM learning_chapters WHERE course_id=:c',c=course_id)['n']
            insert(db,'learning_chapters',id=chapter_id,course_id=course_id,title=payload['chapter'],position=position)
        skill_id=mapping.get('skill_id')
        if skill_id:
            if not one(db,'SELECT id FROM curriculum_catalog_skills WHERE id=:i',i=skill_id):fail(404,'知识点不存在')
            run(db,'INSERT OR IGNORE INTO curriculum_course_skills(course_id,skill_id) VALUES(:c,:s)',c=course_id,s=skill_id)
        else:
            skill_id='supplement-skill-'+unit_id
            insert(db,'curriculum_catalog_skills',id=skill_id,course_id=course_id,
                   name=payload['knowledge'],status='project_technical_checked')
        run(db,'INSERT OR IGNORE INTO learning_skill_chapters(course_id,chapter_id,skill_id) VALUES(:c,:h,:s)',
            c=course_id,h=chapter_id,s=skill_id)
        for before_id in prerequisite_ids:
            if before_id==skill_id or not one(db,'SELECT 1 FROM curriculum_course_skills WHERE course_id=:c AND skill_id=:s',c=course_id,s=before_id):
                fail(422,'先修知识点必须是同课程中的其他正式知识点')
        relation_version=_publish_prerequisites(db,skill_id,prerequisite_ids,payload['prerequisites'],unit_id) if prerequisite_ids else None
        rid='supplement-resource-'+unit_id;vid='supplement-version-'+unit_id
        body=payload['body'];data=body.encode('utf-8')
        (DATA/'files'/storage).write_bytes(data)
        insert(db,'resources',id=rid,owner_id=user['id'],class_id=None,scope='school',
               title=payload['knowledge']+' · 工程补充正文',description='模型原创草稿，经管理员逐单元审核',
               tags=dump(['工程补充',payload['course'],payload['knowledge']]),
               source_license='本项目模型生成原创内容；管理员已核对教学适用性，非外部教材转载',
               cloud_allowed=0,kind='text',status='published',current_version=vid,version=1,created_at=now())
        insert(db,'resource_versions',id=vid,resource_id=rid,filename='engineering-supplement.txt',
               storage_key=storage,mime='text/plain',bytes=len(data),hash=hashlib.sha256(data).hexdigest(),
               body=body,parse_status='ready',index_status='indexed',review_status='approved',
               extraction_json=dump({'origin':'model_generated','unit_id':unit_id,'reviewer_id':item['reviewer_id']}),
               created_at=now())
        run(db,'INSERT INTO chunks(resource_id,version_id,body) VALUES(:r,:v,:b)',r=rid,v=vid,b=body)
        insert(db,'learning_material_links',id=uid(),course_id=course_id,skill_id=skill_id,
               resource_id=rid,resource_version_id=vid,locator='工程补充正文全文')
        question_ids=[]
        from app.services.curriculum_governance import check_question
        for question in questions:
            qid=uid();qvid=uid()
            insert(db,'learning_questions',id=qid,course_id=course_id,owner_id=user['id'],created_at=now())
            insert(db,'learning_question_versions',id=qvid,question_id=qid,course_id=course_id,skill_id=skill_id,
                   version=1,phase=question['phase'],kind='choice',prompt=question['prompt'].strip(),
                   options=dump(question['options']),answer=question['answer'],explanation=question['explanation'].strip(),
                   source=dump({'kind':'reviewed_engineering_supplement','unit_id':unit_id,'resource_version_id':vid}),
                   status='published',reviewer_id=user['id'],created_at=now())
            validation=check_question(db,qvid)
            if validation['status']!='passed':fail(422,'题目结构校验未通过')
            insert(db,'curriculum_validation_events',id=uid(),revision_id=validation['revision_id'],
                   method='human_review',status='passed',checks=dump({'unit_id':unit_id,'confirmed':True}),
                   reviewer_id=user['id'],created_at=now())
            question_ids.append(qvid)
        insert(db,'goal_supplement_publications',unit_id=unit_id,course_id=course_id,chapter_id=chapter_id,
               skill_id=skill_id,resource_id=rid,relation_version_id=relation_version,
               question_version_ids=dump(question_ids),publisher_id=user['id'],published_at=now())
        from app.services.curriculum_search import rebuild
        rebuild(db)
        audit(db,user['id'],'goal_supplement_published',unit_id,dump({'course_id':course_id,'skill_id':skill_id}))
    return {'status':'published','course_id':course_id,'chapter_id':chapter_id,'skill_id':skill_id,
            'resource_id':rid,'question_version_ids':question_ids}

def _publish_prerequisites(db,skill_id,before_ids,names,unit_id):
    from app.services.curriculum_structure import topological_order
    old=one(db,'SELECT * FROM curriculum_relation_versions WHERE active=1')
    prior=rows(db,'SELECT before_id,after_id,kind FROM curriculum_skill_prerequisites WHERE version_id=:v',
               v=old['id'] if old else '')
    new_edges=[{'before_id':sid,'after_id':skill_id,'kind':'required'} for sid in before_ids]
    edges=prior+new_edges
    nodes={r['id'] for r in rows(db,'SELECT id FROM curriculum_catalog_skills')}
    try:topological_order(nodes,edges)
    except ValueError:fail(409,'先修映射会形成环或重复边，请重新核对')
    version_id=uid()
    digest=hashlib.sha256(dump({'parent':old['id'] if old else None,'unit':unit_id,'edges':new_edges}).encode()).hexdigest()
    insert(db,'curriculum_relation_versions',id=version_id,payload_hash=digest,
           basis='管理员审核工程补充单元；继承前一版本并增加明确先修映射',active=0,created_at=now())
    for table,columns in [('curriculum_course_prerequisites','before_id,after_id,kind,reason'),
                          ('curriculum_skill_prerequisites','before_id,after_id,kind,reason'),
                          ('curriculum_chapter_prerequisites','before_id,after_id,kind,reason'),
                          ('curriculum_external_requirements','course_id,name,kind,reason')]:
        run(db,f'INSERT INTO {table}(version_id,{columns}) SELECT :new,{columns} FROM {table} WHERE version_id=:old',
            new=version_id,old=old['id'] if old else '')
    for before_id,name in zip(before_ids,names):
        insert(db,'curriculum_skill_prerequisites',version_id=version_id,before_id=before_id,
               after_id=skill_id,kind='required',reason='管理员映射工程补充先修：'+name)
    run(db,'UPDATE curriculum_relation_versions SET active=0 WHERE active=1')
    run(db,'UPDATE curriculum_relation_versions SET active=1 WHERE id=:i',i=version_id)
    return version_id
