"""Private question scope snapshots for rubric review; never mastery evidence."""
from app.core.db import one
from app.core.security import fail
from app.services.quality_open_response_rubric import fingerprint


def context(question):
    return {key: question.get(key, default) for key, default in (
        ('id', ''), ('skill', ''), ('kind', 'single'), ('prompt', ''),
        ('answer', ''), ('explanation', ''), ('bank_version_id', ''),
        ('additional_skills', []), ('rubric_dimensions', []))}


def matches(question, payload):
    digest = payload.get('question_context_sha256')
    if digest:
        return digest == fingerprint(context(question))
    # Older versions only reviewed the primary skill and prompt.
    return not question.get('additional_skills') and not question.get('rubric_dimensions')


def validate_scope(db, question):
    extra = question.get('additional_skills', [])
    dimensions = question.get('rubric_dimensions', [])
    if not extra and not dimensions:
        return  # Preserve legacy task input contracts.
    if question.get('kind') != 'subjective':
        fail(422, '多知识点与评分维度目前仅用于主观题')
    scope = [question['skill'], *extra]
    if len(scope) > 5 or len(set(scope)) != len(scope):
        fail(422, '最多考查5个不同知识点')
    from app.services.planning_rules import graph_snapshot
    known = {node['id'] for node in graph_snapshot(db)[0]}
    for skill in scope:
        if skill not in known and not one(db, 'SELECT id FROM curriculum_catalog_skills WHERE id=:i', i=skill):
            fail(422, '知识点不存在，请从搜索结果中选择')
    if not 1 <= len(dimensions) <= 7:
        fail(422, '多知识点主观题须填写1至7个评分维度')
    names, covered = set(), set()
    for d in dimensions:
        name = d['name'].strip()
        skills = d['skills']
        if not name or name in names or len(set(skills)) != len(skills) or set(skills)-set(scope):
            fail(422, '维度名称或知识点映射无效')
        names.add(name)
        covered.update(skills)
    if covered != set(scope):
        fail(422, '每个考查知识点至少需要一个评分维度映射')


def validate_task_scopes(db, questions):
    for question in questions:
        validate_scope(db, question)
        if question.get('bank_version_id'):
            version = one(db, 'SELECT status FROM bank_versions WHERE id=:i', i=question['bank_version_id'])
            if not version or version['status'] != 'published':
                fail(422, '来源题库版本未发布或已停用，请重新选题')
