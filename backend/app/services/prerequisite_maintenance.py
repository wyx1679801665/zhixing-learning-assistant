"""Preview and append prerequisite versions; never rewrite saved goals or paths."""
import json
from app.core.db import rows,one,run,insert,uid,now,dump,audit
from app.core.security import fail
from app.services.quality_open_response_rubric import fingerprint
from app.services.curriculum_structure import topological_order

TABLES={'course':'curriculum_course_prerequisites','skill':'curriculum_skill_prerequisites','chapter':'curriculum_chapter_prerequisites'}
LABELS={'course':'课程','skill':'知识点','chapter':'章节'}

def current(db):
    version=one(db,'SELECT id,payload_hash FROM curriculum_relation_versions WHERE active=1')
    vid=version['id'] if version else None
    edges={level:rows(db,f'SELECT before_id,after_id,kind,reason FROM {table} WHERE version_id=:v ORDER BY before_id,after_id',v=vid) for level,table in TABLES.items()}
    external=rows(db,'SELECT course_id,name,kind,reason FROM curriculum_external_requirements WHERE version_id=:v ORDER BY course_id,name',v=vid)
    return {'version':vid,'edges':edges,'external':external}

def identities(db):
    return {level:{r['id']:r for r in rows(db,sql)} for level,sql in {
        'course':'SELECT id,name FROM curriculum_catalog_courses',
        'skill':'SELECT id,name,course_id FROM curriculum_catalog_skills',
        'chapter':'SELECT id,title AS name,course_id FROM learning_chapters'}.items()}

def memberships(db):
    result={}
    for r in rows(db,'SELECT course_id,skill_id FROM curriculum_course_skills ORDER BY course_id,skill_id'):result.setdefault(r['skill_id'],set()).add(r['course_id'])
    return result

def validate_graphs(edges,nodes):
    warnings=[]
    for level,items in edges.items():
        known=nodes[level]
        if any(e['before_id'] not in known or e['after_id'] not in known for e in items):fail(409,'现有关系引用了不存在的对象，请先核对数据')
        try:topological_order(known,[e for e in items if e['kind']=='required'])
        except ValueError:fail(409,LABELS[level]+'必需先修会形成循环，不能保存')
        try:topological_order(known,items)
        except ValueError:warnings.append(LABELS[level]+'的建议关系与其他关系形成方向冲突；建议不会作为强制准入条件，请核对教学依据。')
    # Course ordering and shared-skill prerequisites can conflict even if each level is acyclic.
    by_origin={}
    for sid,s in nodes['skill'].items():by_origin.setdefault(s['course_id'],[]).append(sid)
    combined={(e['before_id'],e['after_id']) for e in edges['skill'] if e['kind']=='required'}
    for edge in edges['course']:
        if edge['kind']=='required':
            combined.update((a,b) for a in by_origin.get(edge['before_id'],[]) for b in by_origin.get(edge['after_id'],[]) if a!=b)
    try:topological_order(nodes['skill'],[{'before_id':a,'after_id':b} for a,b in sorted(combined)])
    except ValueError:fail(409,'课程与知识点的必需先修组合后形成循环，请核对共享知识点及课程方向')
    return warnings

def impact(db,level,after,old_edges,new_edges,nodes):
    affected={after}
    union=old_edges[level]+new_edges[level]
    while True:
        expanded=affected|{e['after_id'] for e in union if e['before_id'] in affected}
        if expanded==affected:break
        affected=expanded
    if level=='skill':skills=set(affected)
    elif level=='course':skills={r['skill_id'] for r in rows(db,'SELECT course_id,skill_id FROM curriculum_course_skills') if r['course_id'] in affected}
    else:skills={r['skill_id'] for r in rows(db,'SELECT chapter_id,skill_id FROM learning_skill_chapters') if r['chapter_id'] in affected}
    aliases=set(skills)|{'catalog:'+s for s in skills}
    for r in rows(db,'SELECT alias,skill_id FROM knowledge_id_aliases'):
        if r['skill_id'] in skills:aliases.add(r['alias'])
    for r in rows(db,'SELECT graph_skill_id,skill_id FROM curriculum_graph_mappings'):
        if r['skill_id'] in skills:aliases.add(r['graph_skill_id'])
    contexts={r['goal_id']:r for r in rows(db,'SELECT goal_id,skill_ids FROM project_goal_contexts')}
    tracked={r['goal_id'] for r in rows(db,'SELECT DISTINCT goal_id FROM goal_curriculum_dependencies')}
    dependencies={}
    for r in rows(db,"SELECT goal_id,object_id FROM goal_curriculum_dependencies WHERE object_type IN ('skill','prerequisites')"):dependencies.setdefault(r['goal_id'],set()).add(r['object_id'])
    goals=rows(db,"SELECT id,version,skills FROM goals WHERE status!='archived' ORDER BY id")
    all_known=set(nodes['skill'])|{'catalog:'+s for s in nodes['skill']}
    all_known.update(r['alias'] for r in rows(db,'SELECT alias FROM knowledge_id_aliases'))
    matched=set();unresolved=0;legacy=0
    for g in goals:
        saved=set(json.loads(g['skills']))|dependencies.get(g['id'],set())
        if g['id'] in contexts:saved.update(json.loads(contexts[g['id']]['skill_ids']))
        global_check=g['id'] in contexts and g['id'] not in tracked
        if global_check:legacy+=1
        if saved&aliases or global_check:matched.add(g['id'])
        elif saved and not saved&all_known:unresolved+=1
    paths=rows(db,"SELECT id,goal_id FROM paths WHERE status='active' ORDER BY id")
    result={'possible_goal_count':len(matched),'active_path_count':sum(p['goal_id'] in matched for p in paths),
            'affected_skill_count':len(skills),'unresolved_goal_count':unresolved,'legacy_global_check_count':legacy,
            'note':'按当前目标范围、依赖记录和旧版本检查估算；不会自动修改已有目标、路径或掌握度。'}
    guard={'goals':goals,'contexts':contexts,'dependencies':{k:sorted(v) for k,v in dependencies.items()},'tracked':sorted(tracked),'paths':paths}
    return result,guard

def prepare(db,body):
    level=body['level'];operation=body['operation'];before=body['before_id'];after=body['after_id'];reason=body['reason'].strip()
    if not reason:fail(422,'请填写变更依据')
    state=current(db);nodes=identities(db)
    if before==after or before not in nodes[level] or after not in nodes[level]:fail(422,'先修与目标必须是两个真实且不同的对象')
    links=memberships(db)
    if level=='skill' and not links.get(before,set())&links.get(after,set()):fail(422,'知识点先修须有共同关联课程；跨课程基础请维护课程先修')
    if level=='chapter' and nodes[level][before]['course_id']!=nodes[level][after]['course_id']:fail(422,'章节先修必须属于同一课程')
    proposed={key:[dict(e) for e in items] for key,items in state['edges'].items()}
    previous=next((e for e in proposed[level] if (e['before_id'],e['after_id'])==(before,after)),None)
    if operation=='add' and previous:fail(409,'这条关系已存在，请使用修改或停用')
    if operation!='add' and not previous:fail(409,'关系已不存在，请刷新')
    proposed[level]=[e for e in proposed[level] if (e['before_id'],e['after_id'])!=(before,after)]
    updated=None if operation=='disable' else {'before_id':before,'after_id':after,'kind':body['kind'],'reason':reason}
    if updated:proposed[level].append(updated)
    proposed[level].sort(key=lambda e:(e['before_id'],e['after_id']))
    if proposed==state['edges']:fail(409,'关系内容没有变化')
    warnings=validate_graphs(proposed,nodes)
    if level=='chapter':warnings.append('章节先修目前用于目录与建议展示，尚未统一转换为知识点测验准入条件。')
    estimated,goal_guard=impact(db,level,after,state['edges'],proposed,nodes)
    if estimated['legacy_global_check_count']:warnings.append('部分旧目标仍按整体关系版本检查，也可能提示重新复核。')
    payload={key:body[key] for key in ('level','operation','before_id','after_id','kind')};payload['reason']=reason
    token=fingerprint({'state':state,'change':payload,'nodes':nodes,'memberships':{k:sorted(v) for k,v in links.items()},'goal_guard':goal_guard})
    preview={'base_version':state['version'],'preview_token':token,'level':level,'operation':operation,
             'before_name':nodes[level][before]['name'],'after_name':nodes[level][after]['name'],
             'previous':previous,'proposed':updated,'reason':reason,'warnings':warnings,'impact':estimated}
    return preview,proposed,state['external']

def apply(db,body,actor,expected,token):
    preview,edges,external=prepare(db,body)
    if expected!=preview['base_version'] or token!=preview['preview_token']:fail(409,'关系版本、目录或影响范围已变化，请重新预览')
    ident=uid();action={'add':'added','update':'updated','disable':'disabled'}[body['operation']]
    insert(db,'curriculum_relation_versions',id=ident,payload_hash=fingerprint({'edges':edges,'external':external}),basis='管理员先修关系维护；'+preview['reason'],created_at=now())
    for level,table in TABLES.items():
        for edge in edges[level]:insert(db,table,version_id=ident,**edge)
    for item in external:insert(db,'curriculum_external_requirements',version_id=ident,**item)
    run(db,'UPDATE curriculum_relation_versions SET active=0 WHERE active=1')
    run(db,'UPDATE curriculum_relation_versions SET active=1 WHERE id=:i',i=ident)
    audit(db,actor,'curriculum_prerequisite_'+action,ident,dump({'previous_version':expected,'change':preview}))
    return {'id':ident,'previous_version':expected,'change':preview,'message':'先修关系新版本已保存；已有目标与学习路径未改写'}

def listing(db,level,course_id):
    if level not in TABLES:fail(422,'请选择关系层级')
    nodes=identities(db)
    if course_id not in nodes['course']:fail(404,'课程不存在')
    if level=='course':available=list(nodes[level].values());targets={course_id}
    elif level=='skill':
        available=[nodes[level][sid] for sid,courses in memberships(db).items() if course_id in courses]
        targets={r['id'] for r in available}
    else:available=[n for n in nodes[level].values() if n['course_id']==course_id];targets={n['id'] for n in available}
    state=current(db)
    edges=[{**e,'before_name':nodes[level].get(e['before_id'],{}).get('name','历史对象'),
            'after_name':nodes[level].get(e['after_id'],{}).get('name','历史对象')} for e in state['edges'][level] if e['after_id'] in targets]
    history=rows(db,'SELECT id,basis,created_at,active FROM curriculum_relation_versions ORDER BY created_at DESC,id DESC LIMIT 10')
    for version in history:
        event=one(db,"SELECT detail FROM audit_logs WHERE target_id=:i AND action IN ('curriculum_prerequisite_added','curriculum_prerequisite_updated','curriculum_prerequisite_disabled') ORDER BY created_at DESC,id DESC LIMIT 1",i=version['id'])
        detail=json.loads(event['detail']) if event and event['detail'] else {}
        change=detail.get('change')
        version['change']={k:change.get(k) for k in ('level','operation','before_name','after_name','previous','proposed','reason')} if isinstance(change,dict) else None
    return {'version':state['version'],'nodes':sorted(available,key=lambda n:(n['name'],n['id'])),'edges':edges,'history':history}
