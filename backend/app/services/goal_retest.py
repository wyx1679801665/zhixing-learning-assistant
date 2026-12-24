"""Create fresh goal retests; model calls run outside database transactions."""
import json
from app.core.db import transaction,rows,one,insert,uid,now,dump,audit
from app.core.security import goal_access,fail,role
from app.services.planning_rules import graph_snapshot
from app.services.course_planning import binding,bank as course_bank,closure
from app.services.topic_bank import question_bank
from app.services.assessment_sessions import recover_history,question_keys,expose


def create(ident,user,consent=False):
    role(user,'student')
    from app.api.goals import question_snapshot
    with transaction() as db:
        goal=goal_access(db,user,ident)
        if goal['status']=='archived':fail(409,'目标已归档')
        history=rows(db,"SELECT * FROM diagnoses WHERE goal_id=:g AND goal_version=:v AND bank_version NOT LIKE 'retired:%' ORDER BY created_at,id",g=ident,v=goal['version'])
        if not history or not history[0]['attempt_id']:fail(409,'请先完成首次诊断')
        if not history[-1]['attempt_id']:return {'id':history[-1]['id']}
        if len(history)>1 and not consent:fail(409,'等价题库已用尽；可允许模型补充未曝光新题','RETEST_BANK_EXHAUSTED')
        graph,_=graph_snapshot(db,ident);cb=binding(db,ident)
        if cb:
            from app.services.curriculum_structure import extend_graph
            graph=extend_graph(db,cb['course_id'],json.loads(cb['mappings']),graph)
        required=closure(graph,json.loads(goal['skills']))
        version=history[0]['bank_version'].split(':public-reference')[0]
        bank,bank_version=(course_bank(db,cb,'retest',required),'course:'+cb['course_id']) if cb else question_bank(db,'retest',version if version not in ('diagnostic-v1','curated-v1') else None)
        questions=bank if cb else question_snapshot(bank,bank_version)
        recover_history(db,user['id'])
        seen={r['identity'] for r in rows(db,'SELECT identity FROM question_exposures WHERE student_id=:u',u=user['id'])}
        questions=[q for q in questions if q['skill'] in required and not any(k in seen for k in question_keys(q))]
        missing=required-{q['skill'] for q in questions}
        nodes={n['id']:n for n in graph}
        if missing and not consent:fail(409,'重测缺少未曝光新题，请允许模型按缺失知识点补题','RETEST_BANK_EXHAUSTED')
        if required-set(nodes):fail(409,'目标包含无法定位的先修知识点，请先修复目标范围','RETEST_SCOPE_INVALID')
        prior=[q['prompt'] for r in rows(db,'SELECT questions FROM diagnoses WHERE student_id=:u',u=user['id']) for q in json.loads(r['questions'])]
        snapshot=dump(graph)
    generated=[]
    if missing:
        from app.services.cloud_questions import generate_for_skills
        from concurrent.futures import ThreadPoolExecutor
        from app.core.db import DATA
        from fastapi import HTTPException
        import hashlib,os
        folder=DATA/'retest-drafts';folder.mkdir(exist_ok=True)
        namespace=hashlib.sha256(dump({'student':user['id'],'goal':ident,'version':goal['version'],'graph':snapshot,'contract':'content-review-v5-specific-skill-scope'}).encode()).hexdigest()
        def fill(skill):
            path=folder/(namespace+'-'+hashlib.sha256(skill.encode()).hexdigest()+'.json')
            try:
                cached=json.loads(path.read_text(encoding='utf-8'))
                if cached and all(q['skill']==skill and not any(k in seen for k in question_keys(q)) for q in cached):return cached
            except (OSError,ValueError,KeyError,TypeError):pass
            try:
                batch=generate_for_skills([{'id':skill,'name':nodes[skill]['name']}],max_total=1,
                                          excluded_prompts=prior,search_grounding=False,review_content=True)
            except HTTPException as error:
                if error.status_code!=503:raise
                return []
            if batch:
                temporary=folder/(uid()+'.tmp')
                temporary.write_text(dump(batch),encoding='utf-8');os.replace(temporary,path)
            return batch
        with ThreadPoolExecutor(max_workers=4) as pool:
            generated=[q for batch in pool.map(fill,sorted(missing)) for q in batch]
        questions.extend(generated);bank_version+=':cloud-retest'
    with transaction() as db:
        current=goal_access(db,user,ident)
        if current['version']!=goal['version'] or current['status']=='archived':fail(409,'补题期间目标已变化，请重新开始')
        if binding(db,ident)!=cb:fail(409,'补题期间课程绑定已变化，请重新开始')
        current_graph,_=graph_snapshot(db,ident)
        if cb:
            from app.services.curriculum_structure import extend_graph
            current_graph=extend_graph(db,cb['course_id'],json.loads(cb['mappings']),current_graph)
        if dump(current_graph)!=snapshot:fail(409,'补题期间先修范围已变化，请重试')
        pending=one(db,"SELECT id FROM diagnoses WHERE goal_id=:g AND goal_version=:v AND attempt_id IS NULL AND bank_version NOT LIKE 'retired:%' ORDER BY created_at DESC",g=ident,v=goal['version'])
        if pending:return {'id':pending['id']}
        recover_history(db,user['id'])
        seen={r['identity'] for r in rows(db,'SELECT identity FROM question_exposures WHERE student_id=:u',u=user['id'])}
        fresh=[]
        for q in questions:
            keys=question_keys(q)
            if any(k in seen for k in keys):continue
            fresh.append(q);seen.update(keys)
        gaps=required-{q['skill'] for q in fresh}
        if gaps:fail(503,'模型补题仍缺少有效新题：'+'、'.join(nodes[s]['name'] for s in sorted(gaps))+'。请重试；本次未创建不完整试卷','RETEST_GENERATION_INCOMPLETE')
        did=uid()
        from app.services.option_order import diagnostic_snapshot
        fresh=[diagnostic_snapshot(q) for q in fresh]
        insert(db,'diagnoses',id=did,goal_id=ident,student_id=user['id'],questions=dump(fresh),goal_version=goal['version'],bank_version=bank_version,created_at=now())
        expose(db,user['id'],fresh,source='diagnosis_retest')
        audit(db,user['id'],'diagnostic_retest_created',did,dump({'generated_count':len(generated),'covered_skills':len(required)}))
        return {'id':did}
