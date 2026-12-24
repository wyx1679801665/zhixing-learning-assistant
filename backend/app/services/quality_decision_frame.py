"""Server-owned task boundaries for the next structured teaching contract.

This frame is diagnostic only for teaching-v4 evaluation. It is never merged
into a model response or used to upgrade an existing quality report.
"""


def decision_frame(case):
    prerequisite=case['prerequisite']
    state=prerequisite['state']
    target_action=case['target_action']
    decision={'unknown':'diagnose','weak':'remediate','mastered':'proceed'}[state]
    tasks=[]
    if state=='unknown':tasks.append(('prerequisite','diagnose','assessment'))
    elif state=='weak':tasks.extend((('prerequisite','remediate','example'),
                                    ('prerequisite','assessment','assessment')))
    if target_action=='learn':tasks.extend((('target','practice','example'),('target','assessment','assessment')))
    elif target_action=='review':tasks.extend((('target','review','example'),('target','assessment','assessment')))
    elif target_action!='skip':raise ValueError('Unknown target action')
    result={'status':'complete' if not tasks else 'draft',
            'target_action':target_action,'prerequisite_decision':decision,
            'prerequisite_evidence_id':prerequisite['evidence_id'],'tasks':[]}
    if not tasks:return result
    sources={source['id']:source for source in case['sources']}
    assigned=[]
    for role,kind,asset_kind in tasks:
        skill=prerequisite['skill_id'] if role=='prerequisite' else case['skill_id']
        matches=[asset for asset in case['assets'] if asset['role']==role and asset['skill_id']==skill
                 and asset['kind']==asset_kind and asset['source_id'] in sources
                 and sources[asset['source_id']]['role']==role and sources[asset['source_id']]['skill_id']==skill]
        if len(matches)!=1:return result
        asset=matches[0]
        assigned.append({'role':role,'kind':kind,'skill_id':skill,
                         'asset_id':asset['id'],'source_id':asset['source_id'],
                         'question_count':asset['question_count'],
                         'min_minutes':asset['min_minutes'],'max_minutes':asset['max_minutes'],
                         'gate':{'evidence_id':prerequisite['evidence_id'],'required_probability':.75}
                                if role=='target' and state!='mastered' else None})
    result['status']='candidate';result['tasks']=assigned
    if sum(task['min_minutes'] for task in assigned)>case['budget_minutes']:
        result['status']='draft';result['tasks']=[]
    return result
