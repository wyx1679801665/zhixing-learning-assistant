"""Cloud-generated diagnostic questions with optional search grounding.

Used as a fallback when the reviewed question bank has no coverage for a
goal's required skills. Generated questions are snapshots inside the
diagnosis record only; they never enter the reviewed bank_versions and are
marked source='cloud_generated' so later audit can tell them apart.
"""
from fastapi import HTTPException

from app.core.db import uid
from app.core.security import fail


def _coerce_index(value):
    if type(value) is int:
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def _validate(raw, skill, want):
    """Validate one batch of model questions for a single skill."""
    if not isinstance(raw, list) or len(raw) != want:
        raise ValueError('count')
    result = []
    prompts = set()
    for q in raw:
        if not isinstance(q, dict):
            raise ValueError('shape')
        prompt = q.get('prompt')
        options = q.get('options')
        answer = _coerce_index(q.get('answer'))
        explanation = q.get('explanation')
        if (not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 1000
                or prompt.strip() in prompts
                or not isinstance(options, list) or len(options) != 4
                or any(not isinstance(o, str) or not o.strip() or len(o) > 500 for o in options)
                or len({o.strip() for o in options}) != 4
                or answer is None or not 0 <= answer < 4
                or not isinstance(explanation, str) or not explanation.strip() or len(explanation) > 1000):
            raise ValueError('field')
        prompts.add(prompt.strip())
        # A numeric answer key must agree with the explicit final calculation.
        # Do not infer calculations or numbers from ordinary prose.
        import re
        from decimal import Decimal
        selected=options[answer].strip()
        if re.fullmatch(r'[+-]?\d+(?:\.\d+)?',selected):
            equations=re.findall(r'[=＝]\s*([+-]?\d+(?:\.\d+)?)\s*(?=[。；;\n]|$)',explanation)
            if equations and Decimal(equations[-1])!=Decimal(selected):
                raise ValueError('正确选项数值与解析最后计算结果不一致，请重新核算并修正答案下标')
        result.append({'id': uid(), 'skill': skill, 'prompt': prompt.strip(),
                       'options': [o.strip() for o in options], 'answer': str(answer),
                       'explanation': explanation.strip(), 'source': 'cloud_generated'})
    return result


def _grounding(skill_name):
    """Best-effort real search snippets; empty list when search is unavailable."""
    try:
        from app.services.web_evidence import search_status, search_web
        if not search_status()['configured']:
            return []
        hits = search_web(skill_name + ' 课程 知识点 讲义')
        return [h['title'] + '：' + h['reason'] for h in hits[:2]]
    except Exception:
        return []


def _review_questions(model_call,skill,questions):
    from app.services.diagnostic_alignment import blueprint,intro_question
    if any(intro_question(q['prompt']) for q in questions):
        raise ValueError('QUESTION_INTRO_ONLY：课程介绍记忆题不能用于知识点诊断')
    response,_=model_call('DiagnosticQuestionReviewAgent',{
        'operation':'retest-question-content-review-v1','skill_name':skill['name'],
        'blueprint':blueprint(skill),
        'alignment_instruction':'按蓝图独立核查题目实际测量的能力，不凭skill_id通过；拒绝跨课程错配、课程宣传记忆与场景混杂。实操目标选择题只形成相关理解证据。不臆造未提供的资料依据。',
        'questions':[{'prompt':q['prompt'],'options':q['options'],'answer':int(q['answer']),'explanation':q['explanation']} for q in questions],
        'instruction':'独立核对每题是否直接测量知识点、有且仅有一个正确选项、答案解析一致、必要条件齐全。数值题自行计算；仅Q-learning数值更新题需要给出奖励、旧Q值、学习率、折扣与下一状态最大Q值，概念题不要求提供数值。接口方法由契约决定，不可无依据宣称PUT等为必选。观测不等于完整状态。不能仅因格式完整判通过；不要重写题目或补猜缺失条件。',
        'output':{'reviews':[{'index':0,'valid':True,'reason':'逐题核算与判断依据'}]}})
    reviews=response.get('reviews') if isinstance(response,dict) else None
    if not isinstance(reviews,list) or len(reviews)!=len(questions):raise ValueError('内容复核数量错误')
    for i,item in enumerate(reviews):
        if not isinstance(item,dict) or type(item.get('index')) is not int or item['index']!=i or item.get('valid') is not True or not isinstance(item.get('reason'),str) or not item['reason'].strip():
            reason=item.get('reason','复核格式错误') if isinstance(item,dict) else '复核格式错误'
            raise ValueError('题目内容复核未通过：'+str(reason)[:500])


def generate_for_skills(skills, per_skill=1, max_total=8, excluded_prompts=None, search_grounding=True,review_content=False):
    """Generate single-choice questions for skills lacking bank coverage.

    skills: [{'id','name'}, ...] in priority order. Raises 503 when the cloud
    model is unavailable; skips a skill after three invalid batches so partial
    coverage still helps the caller.
    """
    from app.services.engineering_goals import model_call
    generated = []
    for skill in skills[:max_total]:
        want = min(per_skill, max_total - len(generated))
        if want <= 0:
            break
        snippets = _grounding(skill['name']) if search_grounding else []
        instruction = ('为知识点生成恰好' + str(want) + '道单选理解题。每题提供4个互异选项、'
                       'answer 为 0 至 3 的整数下标、附简要解释。返回 questions 数组，字段 prompt、options、answer、explanation。'
                       '题目必须直接考查该知识点的概念、计算或场景应用，不出课程介绍、课程名称或教学目标记忆题。'
                       '每题明确场景假设和模块职责，确保只有一个正确选项；观测不必等于环境完整状态。Q-learning须区分旧值、学习率、奖励和折扣。'
                       '不要声称学生已掌握。不得重复已曝光题干或只改写选项顺序，不编造资料来源。')
        for attempt in range(3):
            try:
                response, _ = model_call('DiagnosticQuestionAgent', {
                    'skill_id': skill['id'], 'skill_name': skill['name'],
                    'reference_snippets': snippets,
                    'excluded_prompts': (excluded_prompts or [])[-100:],
                    'instruction': instruction})
                batch=_validate(response.get('questions'), skill['id'], want)
                if excluded_prompts:
                    import re
                    normalize=lambda value:re.sub(r'[\W_]+','',value.casefold())
                    exposed={normalize(prompt) for prompt in excluded_prompts}
                    if any(normalize(q['prompt']) in exposed for q in batch):
                        raise ValueError('题干与已曝光题重复，请更换场景、数值和考查切入点，不能重发旧题')
                if review_content:_review_questions(model_call,skill,batch)
                generated.extend(batch)
                break
            except HTTPException:
                raise
            except (ValueError, KeyError, TypeError) as error:
                instruction = ('上次返回未通过格式校验。必须返回恰好' + str(want) + '道题：questions 数组长度必须为' + str(want) +
                               '，每题 fields 为 prompt、options（4个互异字符串）、answer（0至3整数）、explanation。'
                               '围绕知识点「' + skill['name'] + '」本身出题。上次问题：'+str(error)[:500]+'。请换一个条件齐全、答案唯一的新场景，自行核算后再返回。')
    return generated
