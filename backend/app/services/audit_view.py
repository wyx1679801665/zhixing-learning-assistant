"""Read-only, human-readable audit projection. Raw audit rows remain unchanged."""
from datetime import datetime, timezone
from app.core.db import rows, one
from app.core.security import fail

CATEGORIES = {'account':'账号与登录','class':'班级管理','task':'课堂任务','resource':'课程与资料',
              'question':'题库与评分审核','planning':'目标与学习规划','system':'系统配置','other':'其他操作'}
GROUPS = [
 ('task','task',{'task_answer_draft_saved':'暂存任务作答','task_answer_submitted':'提交任务作答'}),
 ('account','account',{'login_succeeded':'登录成功','logout':'退出登录','password_changed':'修改密码','account_registered':'注册账号','account_created':'创建账号','disable':'停用账号','enable':'启用账号','reset-password':'重置账号密码','phone_bound':'绑定手机号','password_reset_by_phone':'通过手机号重置密码','desktop_initialized':'完成首次管理员设置'}),
 ('account','unknown',{'login_failed':'登录失败','sms_requested':'申请短信验证码'}),
 ('class','class',{'class_created':'创建班级','class_updated':'修改班级','class_joined':'加入班级','member_removed':'移除班级成员','learner_portrait_share_changed':'修改班级画像共享设置','demo_initialized':'初始化演示班级'}),
 ('class','invite',{'invite_created':'创建班级邀请码','invite_revoked':'撤销班级邀请码'}),
 ('task','task',{'task_created':'创建任务草稿','task_draft_updated':'修改任务草稿','task_published':'发布课堂任务','task_supplement_created':'创建补发任务草稿','task_reissued':'创建任务修订草稿','task_withdraw':'撤回课堂任务','task_close':'关闭任务提交','task_draft_deleted':'删除任务草稿','open_rubric_bound':'启用任务评分版本','open_rubric_suggested':'生成评分维度建议'}),
 ('task','unknown',{'task_questions_imported':'从文档解析题目'}),
 ('question','attempt',{'grade_reviewed':'复核主观题总分','open_rubric_grade_recorded':'保存分维度评分'}),
 ('question','rubric',{'open_rubric_drafted':'起草评分标准','open_rubric_reviewed':'审核评分标准'}),
 ('resource','resource',{'resource_metadata_updated':'修改资料信息','resource_link_imported':'导入网页资料','resource_candidate_uploaded':'上传候选资料','resource_version_created':'创建资料新版本','resource_parse_retried':'重试资料解析','resource_index_rebuilt':'重建资料索引','resource_processing_started':'申请处理资料','resource_processing_cancelled':'申请取消资料处理','resource_processing_retried':'申请重试资料处理','resource_extraction_reviewed':'审核资料提取结果','resource_uploaded':'上传资料','resource_published':'发布资料','resource_withdrawn':'撤回资料'}),
 ('question','bank_question',{'question_created':'创建题目草稿','question_draft_updated':'修改题目草稿','question_submit':'提交题目审核','question_approve':'审核通过题目','question_reject':'驳回题目','question_publish':'发布题目','question_disable':'停用题目'}),
 ('question','course_question',{'learning_question_drafted':'起草课程题目','learning_question_published':'发布课程题目','learning_question_disabled':'停用课程题目'}),
 ('resource','chapter',{'learning_chapter_created':'创建课程章节'}),
 ('resource','chapter',{'chapter_created':'新建课程章节','chapter_renamed':'修改章节名称','chapter_deleted':'删除空章节','chapter_skills_add':'关联章节知识点','chapter_skills_move':'移动章节知识点','chapter_skills_remove':'解除章节知识点关联'}),
 ('resource','course',{'chapters_reordered':'调整课程章节顺序'}),
 ('resource','unknown',{'curriculum_prerequisite_updated':'修改先修关系','curriculum_prerequisite_disabled':'停用先修关系'}),
 ('resource','course',{'curriculum_skill_linked':'关联课程知识点'}),
 ('resource','unknown',{'learning_material_linked':'关联课程资料','content_candidate_rejected':'驳回联网内容候选','content_candidate_approved':'通过联网内容候选','candidate_technical_review':'保存候选内容技术复核','curriculum_structure_imported':'导入课程结构','curriculum_prerequisite_added':'新增先修关系','public_catalog_imported':'导入公开课程目录','question_candidates_imported':'导入候选题目'}),
 ('planning','goal',{'engineering_goal_confirmed':'确认工程学习目标','engineering_private_material_linked':'关联目标补充资料','engineering_question_drafts_created':'生成目标诊断题草稿','learning_goal_created':'创建学习目标','goal_curriculum_snapshot_accepted':'确认目标课程范围','system_replan_preview_queued':'创建自动重规划预览','archived_goal_deleted':'删除归档学习目标','content_gap_drafts_persisted':'保存知识缺口草稿','course_goal_created':'创建课程学习目标','project_spec_saved':'保存项目要求'}),
 ('planning','run',{'planning_run_deleted':'删除规划运行记录'}),
 ('planning','path',{'learning_plan_deleted':'删除学习路径'}),
 ('planning','diagnosis',{'diagnostic_retest_created':'创建诊断复测','diagnostic_question_evidence_excluded':'排除诊断题证据'}),
 ('planning','supplement',{'goal_supplement_approved':'通过补充单元审核','goal_supplement_rejected':'驳回补充单元','goal_supplement_published':'发布补充课程单元','supplement_prerequisite_generated':'生成先修补充草稿','supplement_prerequisite_edited':'修改先修补充草稿'}),
 ('planning','unknown',{'engineering_goal_draft_saved':'保存工程目标草稿','engineering_goal_draft_deleted':'删除工程目标草稿','engineering_goal_interpreted':'解析工程学习目标','learning_goal_interpreted':'解析学习目标','goal_supplement_generated':'生成补充课程草稿','supplement_mapping_prepared':'准备补充单元映射','supplement_mapping_updated':'修改补充单元映射','supplement_mapping_recommended':'生成补充映射建议','supplement_package_published':'发布补充课程包','learning_assessment_submitted':'提交课程测验','course_mapping_reviewed':'审核课程映射','learning_tutor_completed':'完成学习辅导','project_artifact_submitted':'提交项目成果','project_artifact_reviewed':'复核项目成果'}),
 ('system','model',{'model_registered':'登记模型配置','model_deleted':'删除模型配置','model_evaluation_failed':'模型连通性评估失败','model_evaluated':'完成模型连通性评估','model_activated':'启用模型配置','model_activated_with_override':'例外启用模型配置','quality_evaluation_requested':'申请模型质量评价'}),
 ('system','unknown',{'model_quality_reviewed':'审核模型质量报告','search_capability_evaluated':'评估联网搜索能力','quality_v5_content_review':'保存内容质量复核','quality_v5_pilot':'执行教学活动试评','engineering_original_lessons_imported':'导入工程自编讲义','original_foundation_bank_imported':'导入基础自编题库','python_foundations_imported':'导入 Python 基础课程'}),
 ('other','request',{'request_failed':'接口请求失败'}),
]
EVENTS = {action:(label,category,kind) for category,kind,actions in GROUPS for action,label in actions.items()}
SYSTEM_ACTIONS = {'system_replan_preview_queued','engineering_original_lessons_imported','original_foundation_bank_imported','python_foundations_imported'}
TYPE_LABELS = {'account':'账号','class':'班级','invite':'班级邀请码','task':'课堂任务','resource':'课程资料','bank_question':'题目版本',
               'rubric':'评分标准','attempt':'学生提交','course_question':'课程题目','chapter':'课程章节','course':'课程',
               'goal':'学习目标','run':'规划运行','path':'学习路径','diagnosis':'目标诊断','supplement':'补充单元','model':'模型配置','request':'接口请求','unknown':'操作对象'}

# Current names are deliberately labelled as current, not historical snapshots.
OBJECTS = '''objects(kind,id,name,class_name) AS (
 SELECT 'account',id,name,NULL FROM users
 UNION ALL SELECT 'class',id,name,NULL FROM classes
 UNION ALL SELECT 'task',t.id,t.title,c.name FROM tasks t LEFT JOIN classes c ON c.id=t.class_id
 UNION ALL SELECT 'resource',r.id,r.title,c.name FROM resources r LEFT JOIN classes c ON c.id=r.class_id
 UNION ALL SELECT 'goal',g.id,g.title,c.name FROM goals g LEFT JOIN classes c ON c.id=g.class_id
 UNION ALL SELECT 'run',r.id,g.title,c.name FROM agent_runs r LEFT JOIN goals g ON g.id=r.goal_id LEFT JOIN classes c ON c.id=g.class_id
 UNION ALL SELECT 'path',p.id,g.title,c.name FROM paths p LEFT JOIN goals g ON g.id=p.goal_id LEFT JOIN classes c ON c.id=g.class_id
 UNION ALL SELECT 'diagnosis',d.id,g.title,c.name FROM diagnoses d LEFT JOIN goals g ON g.id=d.goal_id LEFT JOIN classes c ON c.id=g.class_id
 UNION ALL SELECT 'bank_question',id,CASE WHEN json_valid(content) THEN json_extract(content,'$.prompt') END,NULL FROM bank_versions
 UNION ALL SELECT 'course_question',id,prompt,NULL FROM learning_question_versions
 UNION ALL SELECT 'chapter',id,title,NULL FROM learning_chapters
 UNION ALL SELECT 'invite',i.id,c.name,c.name FROM invites i LEFT JOIN classes c ON c.id=i.class_id
 UNION ALL SELECT 'course',id,name,NULL FROM curriculum_catalog_courses
 UNION ALL SELECT 'supplement',id,CASE WHEN json_valid(payload) THEN COALESCE(json_extract(payload,'$.knowledge'),json_extract(payload,'$.title')) END,NULL FROM goal_supplement_units
 UNION ALL SELECT 'model',id,model,NULL FROM model_configs
 UNION ALL SELECT 'attempt',a.id,t.title,c.name FROM attempts a JOIN assignments aa ON aa.id=a.assignment_id JOIN tasks t ON t.id=aa.task_id LEFT JOIN classes c ON c.id=t.class_id
 UNION ALL SELECT 'rubric',v.id,t.title,c.name FROM open_rubric_versions v
 LEFT JOIN tasks t ON t.id=(SELECT a.detail FROM audit_logs a WHERE a.action='open_rubric_drafted' AND a.target_id=v.id ORDER BY a.created_at DESC,a.id DESC LIMIT 1)
 LEFT JOIN classes c ON c.id=t.class_id
)'''


def readable_audits(db, *, page=1, page_size=25, actor='', target='', category='', action='', result='', start_at='', end_at=''):
    if page<1 or not 1<=page_size<=100:fail(422,'页码或每页条数不合法')
    if category and category not in CATEGORIES:fail(422,'操作类别不合法')
    if result and result not in ('success','failed','queued','cancelled'):fail(422,'操作结果筛选不合法')
    params={};bounds={}
    for key,value in [('start',start_at),('end',end_at)]:
        if value:
            try:
                parsed=datetime.fromisoformat(value)
                if parsed.tzinfo is None:raise ValueError()
                bounds[key]=parsed.astimezone(timezone.utc).isoformat()
            except ValueError:fail(422,'筛选时间格式错误，需包含时区')
    if bounds.get('start','')>bounds.get('end','9999'):fail(422,'开始时间晚于结束时间')
    entries=[]
    for i,(code,(label,cat,kind)) in enumerate(EVENTS.items()):
        keys=[f'{key}{i}' for key in ('code','label','cat','kind')]
        params.update(zip(keys,(code,label,cat,kind)))
        entries.append('('+','.join(':'+key for key in keys)+')')
    cte='WITH event_types(action,label,category,kind) AS (VALUES '+','.join(entries)+'), '+OBJECTS+''', enriched AS (
      SELECT l.id,l.actor_id,l.action,l.target_id,l.created_at,l.result,
        u.name AS actor_name,u.username AS actor_username,u.role AS actor_role,
        COALESCE(e.label,'未识别操作') AS action_label,COALESCE(e.category,'other') AS category,
        COALESCE(e.kind,'unknown') AS target_kind,o.name AS target_name,o.class_name,
        CASE WHEN l.result='failed' THEN 'failed'
          WHEN l.result='success' AND l.action IN ('system_replan_preview_queued','quality_evaluation_requested','resource_processing_started','resource_processing_cancelled','resource_processing_retried') THEN 'queued'
          ELSE l.result END AS display_result,
        CASE WHEN l.action='request_failed' AND l.detail GLOB '[1-5][0-9][0-9]' AND length(l.detail)=3 THEN l.detail END AS http_status
      FROM audit_logs l LEFT JOIN users u ON u.id=l.actor_id
      LEFT JOIN event_types e ON e.action=l.action
      LEFT JOIN objects o ON o.id=l.target_id AND o.kind=e.kind
    ) '''
    conditions=[]
    for key,value,expr in [
        ('actor',actor,"COALESCE(actor_name,'')||' '||COALESCE(actor_username,'')||' '||COALESCE(actor_id,'')"),
        ('target',target,"COALESCE(target_name,'')||' '||COALESCE(class_name,'')||' '||COALESCE(target_id,'')"),
        ('action_query',action,"action_label||' '||action")]:
        if value.strip():
            conditions.append(f'instr(lower({expr}),lower(:{key}))>0');params[key]=value.strip()[:100]
    if category:conditions.append('category=:category');params['category']=category
    if result:conditions.append('display_result=:result');params['result']=result
    for key,op in [('start','>='),('end','<=')]:
        if key in bounds:conditions.append(f'created_at{op}:{key}');params[key]=bounds[key]
    where=' WHERE '+' AND '.join(conditions) if conditions else ''
    total=one(db,cte+'SELECT COUNT(*) n FROM enriched'+where,**params)['n']
    data=rows(db,cte+'SELECT * FROM enriched'+where+' ORDER BY created_at DESC,id DESC LIMIT :limit OFFSET :offset',**params,limit=page_size,offset=(page-1)*page_size)
    for record in data:
        system=record['action'] in SYSTEM_ACTIONS or (not record['actor_id'] and record['action'] not in ('login_failed','request_failed','sms_requested'))
        record['actor_label']='系统自动执行' if system else record['actor_name'] or ('历史账号' if record['actor_id'] else '未登录访问者')
        record['actor_is_system']=system
        record['actor_role_label']={'admin':'管理员','teacher':'教师','student':'学生'}.get(record['actor_role'],'角色信息不可用')
        record['target_type_label']=TYPE_LABELS[record['target_kind']]
        if record['action'] in ('login_succeeded','logout') and record['actor_id']==record['target_id']:
            record['target_label']='本人账号'
        else:record['target_label']=record['target_name'] or ('历史'+record['target_type_label']+'／名称不可用' if record['target_id'] else '未记录具体对象')
        record['target_name_basis']='current' if record['target_name'] else 'unavailable'
        record['category_label']=CATEGORIES[record['category']]
        record['result_label']={'success':'操作成功','failed':'操作失败','queued':'请求已提交','cancelled':'已取消'}.get(record['display_result'],'未识别结果')
        if record['action']=='system_replan_preview_queued' and record['display_result']=='queued':record['result_label']='已加入队列'
        record['detail_summary']='HTTP '+record['http_status'] if record['http_status'] else '未记录可展示的变更前后内容'
        # Arbitrary raw detail may contain credentials, internal responses or student content.
        # Only the generated summary and technical identifiers are projected here.
    return {'items':data,'total':total,'page':page,'page_size':page_size,'has_next':page*page_size<total,
            'categories':[{'value':key,'label':value} for key,value in CATEGORIES.items()]}
