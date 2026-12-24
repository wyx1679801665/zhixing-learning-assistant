"""Build project diagnostic questions from publicly readable course references."""
from fastapi import HTTPException
import http.client
import httpx
import time

from app.services import engineering_goals, web_evidence
from app.services.path_daily_study import validated_questions
from app.services.diagnostic_run import event,MODEL_ERRORS,error_code


def fill_missing(nodes, report=None,local_sources=None):
    if report is None:
        report={}
    if not nodes:
        return []
    from app.services.diagnostic_candidate_cache import load as load_candidates,save as save_candidate
    cached=load_candidates(nodes)
    cached_skills={q['skill'] for q in cached}
    nodes=[node for node in nodes if node['id'] not in cached_skills]
    if not nodes:return cached
    search_configured=web_evidence.search_status()['configured']
    from app.services.diagnostic_reference_catalog import hint,excerpt as reference_excerpt
    if not search_configured and not local_sources and not any(hint(node) for node in nodes):
        report.update((node['id'],'联网搜索未配置') for node in nodes)
        return cached
    import re
    from concurrent.futures import ThreadPoolExecutor
    topics=[{'id':node['id'],'name':node['name']} for node in nodes[:12]]
    report.update((node['id'],'本次超出联网诊断数量上限') for node in nodes[12:])

    def find_reference(topic):
        event('source_search','started',topic['id'])
        deadline=time.monotonic()+90
        search_attempts=0
        from app.services.diagnostic_alignment import review,course_landing_source
        for candidate in (local_sources or {}).get(topic['id'],[])[:3]:
            accepted,reason=review(topic,candidate)
            event('authorized_source_review',reason,topic['id'])
            if accepted:return candidate,None
            if reason in MODEL_ERRORS or reason in ('ALIGNMENT_REVIEW_UNAVAILABLE','ALIGNMENT_REVIEW_INVALID'):return None,reason
        reference=hint(next(node for node in nodes if node['id']==topic['id']))
        if reference:
            url,terms=reference
            try:
                page=web_evidence.fetch_page(url)
                candidate={'skill_id':topic['id'],'title':page['title'],'url':page['url'],
                    'excerpt':reference_excerpt(page['body'],terms),'provider':'public_reference_catalog'}
                accepted,reason=review(topic,candidate)
                event('reference_catalog_review',reason,topic['id'])
                if accepted:return candidate,None
                if reason in MODEL_ERRORS or reason in ('ALIGNMENT_REVIEW_UNAVAILABLE','ALIGNMENT_REVIEW_INVALID'):return None,reason
            except (ValueError,OSError,httpx.HTTPError,http.client.HTTPException,LookupError):
                event('reference_catalog_fetch','SOURCE_FETCH_FAILED',topic['id'])
        if not search_configured:return None,'联网搜索未配置，授权正文也未通过适配审查'
        keywords=re.sub(r'^(实现|添加|集成|支持|完成)\s*','',topic['name']).replace('功能','').strip() or topic['name']
        keywords=keywords[:150]
        status='未找到公开资料'
        seen=set()
        reviewed=0
        # Try substantive teaching pages before course landing pages consume the
        # bounded review budget. Every source still requires the same review.
        for domain,suffix in ((None,' 教程 方法 示例'),(None,' 教学正文 实例 步骤'),('ocw.mit.edu','')):
            remaining=deadline-time.monotonic()
            if remaining<=0 or search_attempts>=3:
                event('source_search','SEARCH_BUDGET_EXHAUSTED',topic['id'])
                return None,'SEARCH_BUDGET_EXHAUSTED'
            prefix=('site:'+domain+' ') if domain else ''
            try:
                query=prefix+keywords+suffix
                search_attempts+=1
                records=web_evidence.search_web(query,timeout=min(20.0,remaining))
                event('source_search','completed',topic['id'])
                if not records:
                    status='SEARCH_EMPTY'
                    event('source_search','SEARCH_EMPTY',topic['id'])
            except web_evidence.SearchProviderError as exc:
                status=str(exc)
                if exc.status in (401,403,429):
                    return None,status
                continue
            except httpx.TimeoutException:
                event('source_search','SEARCH_TIMEOUT',topic['id'])
                status='SEARCH_TIMEOUT'
                continue
            except (ValueError,OSError,httpx.HTTPError):
                status='联网搜索连接失败或响应格式异常'
                continue
            if domain:
                records=[item for item in records if item['domain']==domain or item['domain'].endswith('.'+domain)]
            for source in records[:2]:
                if time.monotonic()>=deadline:
                    event('source_fetch','SEARCH_BUDGET_EXHAUSTED',topic['id'])
                    return None,'SEARCH_BUDGET_EXHAUSTED'
                if source['url'] in seen:continue
                seen.add(source['url'])
                if course_landing_source(source):
                    status='SOURCE_COURSE_LANDING_PAGE'
                    continue
                try:
                    page=web_evidence.fetch_page(source['url'])
                except (ValueError,OSError,httpx.HTTPError,http.client.HTTPException,LookupError):
                    event('source_fetch','SOURCE_FETCH_FAILED',topic['id'])
                    status='找到链接，但无法读取网页正文'
                    continue
                body=page['body']
                terms=re.findall(r'[A-Za-z][A-Za-z0-9+]*|[一-鿿]{2,5}',keywords)
                paragraphs=[line.strip() for line in body.splitlines() if len(line.strip())>=20]
                paragraphs.sort(key=lambda line:sum(term.lower() in line.lower() for term in terms),reverse=True)
                excerpt=('\n'.join(paragraphs) or body)[:2200]
                candidate={'skill_id':topic['id'],'title':page['title'],'url':page['url'],'excerpt':excerpt,
                        'provider':source.get('provider','web_search')}
                reviewed+=1
                if time.monotonic()>=deadline:
                    event('source_review','SEARCH_BUDGET_EXHAUSTED',topic['id'])
                    return None,'SEARCH_BUDGET_EXHAUSTED'
                accepted,reason=review(topic,candidate)
                event('source_review',reason,topic['id'])
                if accepted:return candidate,None
                status=reason
                if reason in MODEL_ERRORS or reason in ('ALIGNMENT_REVIEW_UNAVAILABLE','ALIGNMENT_REVIEW_INVALID'):return None,reason
                if reviewed>=3:return None,status
        if search_attempts>=3 and status=='SEARCH_TIMEOUT':
            event('source_search','SEARCH_BUDGET_EXHAUSTED',topic['id'])
            return None,'SEARCH_BUDGET_EXHAUSTED'
        return None,status

    with ThreadPoolExecutor(max_workers=3) as executor:
        from contextvars import copy_context
        futures=[executor.submit(copy_context().run,find_reference,topic) for topic in topics]
        references=[future.result() for future in futures]
    evidence=[]
    for topic,(source,error) in zip(topics,references):
        if source:
            evidence.append(source)
            report[topic['id']]='已读到资料，但模型未返回符合要求的题目'
        else:
            report[topic['id']]=alignment_message(error)
    if not evidence:
        return cached
    try:
        event('question_generation','started')
        from app.services.diagnostic_alignment import blueprint
        response,_=engineering_goals.model_call('ProjectDiagnosticQuiz',{
            'topics':topics,'sources':evidence,'blueprints':[blueprint(topic) for topic in topics],
            'measurement_scope':'每题须考查对应知识点名称中的具体活动或能力。例如需求获取与用例建模应考查访谈问题、参与者或用例场景，不能以需求工程定义或学科特征代替。任何课程、慕课介绍记忆题均禁止。题干不得复述目标名称提示答案，解析必须说明学科原理，不得引用本请求的字段名或出题约束。',
            'instruction':'仅依据 sources 中 skill_id 相同的实质教学正文给每个有足够依据的任务生成一道直接考查知识点的单选理解题。禁止课程介绍、宣传、教学目标或教学维度记忆题，禁止跨课程错配和场景混杂。实操目标只能形成相关理解证据。跳过无依据的任务。返回 questions 数组，每项含 skill_id、source_index（从0开始）、prompt、4个不同的 options、answer（正确选项下标0至3）和 explanation。'})
    except HTTPException as exc:
        code=error_code(exc)
        event('question_generation',code)
        reason=alignment_message(code)
        for source in evidence:report[source['skill_id']]=reason
        return cached
    candidates=response.get('questions') if isinstance(response,dict) else None
    if not isinstance(candidates,list):
        return cached
    # A repeated stem cannot establish independent coverage of different skills.
    # Reject every copy, rather than crediting whichever skill appeared first.
    normalized_prompts={}
    for item in candidates[:24]:
        if isinstance(item,dict) and isinstance(item.get('prompt'),str):
            key=''.join(item['prompt'].split()).casefold()
            normalized_prompts[key]=normalized_prompts.get(key,0)+1
    allowed={topic['id'] for topic in topics}
    used=set()
    questions=[]
    for item in candidates[:24]:
        if not isinstance(item,dict):
            continue
        skill=item.get('skill_id')
        index=item.get('source_index')
        if not isinstance(skill,str) or skill not in allowed or skill in used or type(index) is not int or not 0<=index<len(evidence):
            continue
        if isinstance(item.get('prompt'),str) and normalized_prompts.get(''.join(item['prompt'].split()).casefold(),0)>1:
            report[skill]='模型重复使用相同题干，不能作为不同知识点的独立诊断题'
            continue
        try:
            question=validated_questions([item],skill,count=1)[0]
        except HTTPException:
            continue
        source=evidence[index]
        if source['skill_id']!=skill:
            continue
        from app.services.diagnostic_alignment import review
        accepted,reason=review(next(t for t in topics if t['id']==skill),source,question)
        event('question_review',reason,skill)
        if not accepted:
            report[skill]=alignment_message(reason)
            continue
        question['source']={'kind':'public_reference','title':source['title'],'url':source['url'],'review':'pending'}
        question['source']['alignment']='passed-v1'
        if source.get('provider')=='authorized_material':
            question['source']={'kind':'authorized_material','title':source['title'],
                'resource_id':source['resource_id'],'resource_version_id':source['resource_version_id'],
                'alignment':'passed-v1','review':'pending'}
            question['_authorized_evidence']=source
        else:question['_evidence']=source
        save_candidate(question)
        questions.append(question)
        used.add(skill)
        report.pop(skill,None)
    return cached+questions


def alignment_message(code):
    if code in MODEL_ERRORS:return MODEL_ERRORS[code]
    return {
        'SOURCE_NOT_RELEVANT':'已找到资料，但内容与该知识点不匹配',
        'SEARCH_TIMEOUT':'联网搜索超时，请稍后重试或由教师补充教学正文',
        'SEARCH_EMPTY':'搜索已完成，但未找到可用正文来源，请调整范围或补充教学正文',
        'SEARCH_BUDGET_EXHAUSTED':'本轮资料检索次数或时间预算已用尽，请重试缺失知识点或补充教学正文',
        'SOURCE_INTRO_ONLY':'资料只有课程介绍或宣传，缺少可用于诊断的教学正文',
        'SOURCE_COURSE_LANDING_PAGE':'找到的是课程介绍入口，需提供讲解方法或案例的教学正文',
        'SOURCE_SUPPORT_NOT_VERIFIED':'审查引用未能在正文中核实，不能作为出题依据',
        'QUESTION_INTRO_ONLY':'生成题只考查课程介绍，不能用于知识点诊断',
        'QUESTION_SKILL_MISMATCH':'题目未通过知识点适配、场景或答案审查',
        'QUESTION_INTERNAL_TEXT':'题干或解析含内部出题字段，不能作为学生诊断题',
        'QUESTION_EXPLANATION_MISMATCH':'解析引用了题干中不存在的内容，题目需重新生成',
        'ALIGNMENT_REVIEW_UNAVAILABLE':'诊断适配审查暂不可用，请稍后重试或联系管理员',
        'ALIGNMENT_REVIEW_INVALID':'诊断适配审查回复格式无效，请稍后重试或联系管理员',
    }.get(code,code)
