"""Apply model-owned activity decomposition and durations to server-owned skills."""
from copy import deepcopy
from app.core.db import uid
from app.core.security import fail


def apply(state,proposed,sources):
    base={x['skill_id']:x for x in state['execution']};groups={};order=[]
    if not isinstance(proposed,list) or len(proposed)>30:fail(503,'模型最多规划30项活动','MODEL_SCHEMA_INVALID')
    for index,entry in enumerate(proposed):
        skill=entry['skill_id']
        if skill not in base:fail(503,'模型活动超出已确认知识范围，请先重新解析目标','MODEL_SCOPE_INVALID')
        allowed={s['version_id'] for s in sources if skill in s['supported_skills']}
        refs=entry['citation_version_ids']
        if (allowed and not refs) or not set(refs)<=allowed:fail(503,'模型引用不支持对应知识点或未授权','MODEL_CITATION_INVALID')
        if skill in groups and order[-1]!=skill:fail(503,'同一知识点的活动须连续排列，不能静默改变模型顺序','MODEL_SCHEMA_INVALID')
        if skill not in groups:groups[skill]=[];order.append(skill)
        groups[skill].append({'id':uid(),'title':entry.get('title',base[skill]['name']),
            'instructions':entry['instructions'],'minutes':entry['minutes'],'citation_version_ids':refs,'dates':[]})
    if set(groups)!=set(base):fail(503,'模型方案遗漏待学知识点，请补全活动而不是静默删除范围','MODEL_SCOPE_INVALID')
    execution=[]
    for skill in order:
        item=deepcopy(base[skill]);activities=groups[skill]
        item['activities']=activities;item['minutes']=sum(a['minutes'] for a in activities)
        item['proposed_minutes']=item['minutes'];item['duration_source']='model'
        item['instructions']='\n'.join(str(i+1)+'. '+a['instructions'] for i,a in enumerate(activities))
        versions={v for a in activities for v in a['citation_version_ids']}
        item['citations']=[{'resource_id':s['resource_id'],'version_id':s['version_id']} for s in sources if s['version_id'] in versions]
        execution.append(item)
    state['execution']=execution
    state['tasks']=[x for x in execution if x.get('kind')!='remediation']
    state['remediations']=[x for x in execution if x.get('kind')=='remediation']
    return execution


def allocate_activities(execution):
    for item in execution:
        days=[dict(d) for d in item['dates']];cursor=0
        for activity in item.get('activities',[]):
            activity['dates']=[];remaining=activity['minutes']
            while remaining and cursor<len(days):
                day=days[cursor];amount=min(day['minutes'],remaining)
                if amount:activity['dates'].append({'date':day['date'],'minutes':amount})
                remaining-=amount;day['minutes']-=amount
                if not day['minutes']:cursor+=1
