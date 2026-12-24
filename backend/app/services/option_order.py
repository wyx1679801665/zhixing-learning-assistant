"""Shuffle only newly created course item snapshots, never stored papers."""
import json
import secrets
import re


def course_snapshot(question):
    result=dict(question)
    if question.get('kind','choice')!='choice':return result
    options=json.loads(question['options'])
    # Position-dependent wording requires editorial revision before reordering.
    text=' '.join([question.get('prompt',''),question.get('explanation',''),*map(str, options)])
    if re.search(r'以上|上述选项|前[两三四]项|选项\s*[A-HＡ-Ｈ1-8]|第[一二三四五六七八1-8]个选项',text):return result
    answer=question['answer']
    if type(answer) is not int or not 0<=answer<len(options):return result
    order=list(range(len(options)))
    secrets.SystemRandom().shuffle(order)
    result['options']=json.dumps([options[index] for index in order],ensure_ascii=False)
    result['answer']=order.index(answer)
    return result


def diagnostic_snapshot(question):
    """The diagnostic/path contract stores options as a list and answer as text."""
    if question.get('kind','single') not in ('single','choice'):return dict(question)
    options=question.get('options')
    answer=str(question.get('answer',''))
    if not isinstance(options,list) or not answer.isdecimal():return dict(question)
    adapted={**question,'kind':'choice','options':json.dumps(options,ensure_ascii=False),'answer':int(answer)}
    shuffled=course_snapshot(adapted)
    return {**question,'options':json.loads(shuffled['options']),'answer':str(shuffled['answer'])}
