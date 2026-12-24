"""Offline rubric calculation; no authentication, grading API or mastery writes."""
import hashlib
import json
from decimal import Decimal,InvalidOperation


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def number(value):
    if type(value) not in (int,float,str):raise ValueError('Numeric score required')
    try:result=Decimal(str(value))
    except InvalidOperation:raise ValueError('Invalid score')
    if not result.is_finite():raise ValueError('Finite score required')
    return result


def evaluate(*,question,prompt_sha256,rubric,rubric_sha256,marks,reviewer_id,reviewer_role):
    if not reviewer_id or reviewer_role not in ('teacher','admin'):
        raise ValueError('Trusted teacher context required')
    if hashlib.sha256(question['prompt'].encode()).hexdigest()!=prompt_sha256:
        raise ValueError('Question content changed')
    if fingerprint(rubric)!=rubric_sha256:
        raise ValueError('Rubric changed')
    if rubric.get('question_id')!=question['id'] or rubric.get('prompt_sha256')!=prompt_sha256 or not rubric.get('version'):
        raise ValueError('Rubric question binding invalid')
    dimensions=rubric.get('dimensions')
    if not isinstance(dimensions,dict) or not dimensions or not isinstance(marks,dict) or set(marks)!=set(dimensions):
        raise ValueError('All rubric dimensions required')
    maximum=sum((number(v) for v in dimensions.values()),Decimal(0))
    if any(number(v)<=0 for v in dimensions.values()) or maximum<=0:
        raise ValueError('Positive rubric weights required')
    if maximum!=number(rubric['total']):raise ValueError('Rubric total mismatch')
    total=Decimal(0)
    for key,mark in marks.items():
        if not isinstance(mark,dict) or 'score' not in mark:raise ValueError('Dimension score required')
        score=number(mark['score'])
        if not Decimal(0)<=score<=number(dimensions[key]):raise ValueError('Dimension score out of range')
        if not isinstance(mark.get('evidence'),str) or not mark['evidence'].strip():
            raise ValueError('Dimension evidence required')
        total+=score
    return {'question_id':question['id'],'prompt_sha256':prompt_sha256,
            'rubric_version':rubric['version'],'rubric_sha256':rubric_sha256,
            'reviewer_id':reviewer_id,'marks':json.loads(json.dumps(marks)),
            'earned':str(total),'maximum':str(maximum),'ratio':str(total/maximum),
            'status':'offline_review_result','formal_grade_eligible':False,
            'mastery_updated':False}
