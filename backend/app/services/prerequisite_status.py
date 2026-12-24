"""One evidence-based prerequisite policy for every planning method."""
import math
from app.core.security import fail

def status(prerequisites,mastered):
    items=[]
    for skill in dict.fromkeys(prerequisites):
        evidence=mastered.get(skill,{})
        probability=evidence.get('probability')
        valid=type(probability) in (int,float) and math.isfinite(probability) and 0<=probability<=1
        count=evidence.get('evidence_count',0)
        measured=type(count) is int and count>0 and valid
        state='unmeasured' if not measured else 'passed' if probability>=.75 else 'not_passed'
        items.append({'skill_id':skill,'status':state,'probability':probability if measured else None,'evidence_count':count if measured else 0})
    return {'locked':any(i['status']!='passed' for i in items),'items':items,'threshold':.75}

def require(prerequisites,mastered):
    result=status(prerequisites,mastered)
    if result['locked']:
        missing=sum(i['status']=='unmeasured' for i in result['items'])
        fail(409,'先修基础尚未完成有效检测，请先检测基础知识点' if missing else '先修基础尚未达标，请先补学并复测')
    return result
