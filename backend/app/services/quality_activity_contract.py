"""Offline teaching-v5 candidate contract; never publishes a student path."""
from app.services.quality_decision_frame import decision_frame

PROMPT_VERSION='teaching-v5-activities-v3'


class ActivityContractError(ValueError):
    pass


def request(case):
    frame=decision_frame(case)
    if frame['status']!='candidate':
        return {'status':frame['status'],'frame':frame,'model_request':None}
    sources={source['id']:source for source in case['sources']}
    assets={asset['id']:asset for asset in case['assets']}
    tasks=[]
    for index,task in enumerate(frame['tasks']):
        asset=assets[task['asset_id']]
        source=sources[task['source_id']]
        item={'index':index,**task,'source_text':source['text'],
              'source_version':source.get('version'),
              'asset_prompt':asset.get('prompt'),
              'learning_mode':'guided_study' if task['kind']=='remediate' else 'learner_response',
              'answer_policy':'describe_requirements_only'}
        item['coverage_policy']={
            'authoritative_prompt': 'asset_prompt',
            'preserve': ['全部输入条件', '每个待比较对象', '每项操作与判断依据', '有效及无效情况', '要求提交的证据'],
            'no_prefilled_response': True,
        }
        if 'events' in asset:
            item['events']=asset['events']
            item['snapshot_count']=len(asset['states'])
        tasks.append(item)
        # These are exact source excerpts, not answers or model-generated quotes.
        if source.get('version')=='authored-pilot-v3-candidate':
            item['quote_candidates']=[line for line in source['text'].splitlines() if len(line.strip())>=8]
            item['quote_policy']='逐字复制一个quote_candidates片段，不引用asset_prompt，不自行拼接或改写。'
    result={'status':'candidate','frame':frame,'model_request':{
        'contract':'teaching-v5-activities','prompt_version':PROMPT_VERSION,'topic':case['topic'],
        'budget_minutes':case['budget_minutes'],'preference':case['preference'],
        'tasks':tasks,
        'output':{'activities':[{'index':0,'activity':'至少8字的具体操作',
                                 'deliverable':'至少8字的可检查产出','quote':'绑定source_text中的连续原文',
                                 'minutes':2}]},
        'instruction':(
            '只返回JSON对象，顶层仅含activities数组。按tasks的index顺序逐项填写index、activity、deliverable、quote、minutes；'
            '仅含events的任务还须逐字复制trace_events，并将snapshot_count设为给定值。无events的任务不得输出轨迹或快照字段。'
            '活动和产出各至少8字，quote必须是绑定source_text的连续原文，minutes为素材范围内整数。不要增删任务或改知识点、素材、先修门槛、题量。'
            'asset_prompt是本项任务的完整题意，必须保留全部输入约束、计算步骤、有效与无效情况以及待比较对象。'
            'activity描述学习者要执行的操作；deliverable描述应提交的证据或检查清单，不代替学习者完成题目。'
            'learning_mode=learner_response时，包括practice在内，禁止在activity或deliverable提前给出选项、方案结论、数值答案或完成的用例；'
            '对于边界任务，描述应覆盖的边界类别，不擅自列出一组输入替代题意；对于计算任务，区分中间量、变换后量及最终量，不预填结果。'
            'learning_mode=guided_study仅安排阅读、解释概念和学习步骤；示范解答属于另行审核的教学素材，本接口不生成示范解答。'
            '提交前逐项自查：是否覆盖题干所有要求、是否混淆不同量、是否在产出中提前作答。'
            '先在内部将asset_prompt拆为逐项要求，再让activity与deliverable合起来覆盖每一项，不得仅写笼统的“解释原因”。'
            '题干要求说明处理依据时，必须要求学习者提交该依据，不能仅要求提交处理后的结果。'
            '对于方案比较，只要求学习者比较各方案并给出证据；不要在文案中评价某个方案有风险、有效、最优或符合条件。'
            '对于边界与测试，不要补写题干未给出的端点、测试输入、预期输出或用例结论；应要求学习者自行推导并提交。'
            '允许引用题干已经给定的输入和约束，不得把推导结果伪装成提示。'
            '不确定时明确要求核对资料或补充证据，不能用省略作答要求的方式回避。'
        )}}
    if any(t.get('source_version')=='authored-pilot-v3-candidate' for t in tasks):
        payload=result['model_request']
        payload['prompt_version']='teaching-v5-activities-v4'
        payload['activity_slots']=[{'index':t['index'],'asset_id':t['asset_id']} for t in tasks]
        payload['expected_activity_count']=len(tasks)
        payload['instruction']+=(
            'activities数组长度必须严格等于expected_activity_count；activity_slots每个index恰好返回一项，顺序不变。'
            '一项任务有多个要求时，应写在同一activity/deliverable中，禁止拆成多项活动。'
            '学习说明是支撑资料，不是额外任务清单；不要按资料句子新增活动。'
            'quote只能逐字复制本项quote_candidates中的一个片段，不得引用asset_prompt或拼接原文。')
    return result


def validate(case,response):
    """Accept model prose only after checking every server-owned boundary."""
    spec=request(case)
    if spec['status']!='candidate':
        raise ActivityContractError('当前没有可由模型填写的候选任务')
    if not isinstance(response,dict) or not isinstance(response.get('activities'),list):
        raise ActivityContractError('活动输出格式错误')
    activities=response['activities'];frames=spec['frame']['tasks']
    if len(activities)!=len(frames):raise ActivityContractError('活动数量与服务端任务不符')
    sources={source['id']:source for source in case['sources']}
    assets={asset['id']:asset for asset in case['assets']}
    tasks=[]
    for index,(activity,frame) in enumerate(zip(activities,frames)):
        if not isinstance(activity,dict) or type(activity.get('index')) is not int or activity['index']!=index:
            raise ActivityContractError('活动顺序错误')
        if set(activity)-{'index','activity','deliverable','quote','minutes','trace_events','snapshot_count'}:
            raise ActivityContractError('模型尝试修改服务端任务边界')
        if any(not isinstance(activity.get(key),str) or len(activity[key].strip())<8 or len(activity[key])>2000
               for key in ('activity','deliverable')):
            raise ActivityContractError('活动或产出不完整')
        source=sources[frame['source_id']]
        quote=activity.get('quote')
        if not isinstance(quote,str) or len(quote.strip())<8 or quote not in source['text']:
            raise ActivityContractError('引用不属于绑定资料')
        candidates=spec['model_request']['tasks'][index].get('quote_candidates')
        if candidates is not None and quote not in candidates:
            raise ActivityContractError('引用未逐字使用服务端候选片段')
        minutes=activity.get('minutes')
        if type(minutes) is not int or not frame['min_minutes']<=minutes<=frame['max_minutes']:
            raise ActivityContractError('活动用时超出素材范围')
        asset=assets[frame['asset_id']]
        if 'events' in asset:
            if activity.get('trace_events')!=asset['events'] or type(activity.get('snapshot_count')) is not int or activity['snapshot_count']!=len(asset['states']):
                raise ActivityContractError('轨迹或快照不完整')
        elif 'trace_events' in activity or 'snapshot_count' in activity:
            raise ActivityContractError('活动添加了不存在的轨迹')
        tasks.append({key:value for key,value in frame.items() if key not in ('min_minutes','max_minutes')}
                     |{key:activity[key] for key in ('activity','deliverable','quote','minutes')}
                     |({'trace_events':activity['trace_events'],'snapshot_count':activity['snapshot_count']} if 'events' in asset else {}))
    if sum(task['minutes'] for task in tasks)>case['budget_minutes']:
        raise ActivityContractError('活动总用时超过预算')
    return {'contract':'teaching-v5-activities','status':'candidate',
            'target_action':spec['frame']['target_action'],
            'prerequisite_decision':spec['frame']['prerequisite_decision'],
            'prerequisite_evidence_id':spec['frame']['prerequisite_evidence_id'],
            'tasks':tasks}


def student_preview(case):
    """Server-authored task prompts only; never include model prose or answer assets."""
    frame=decision_frame(case)
    if frame['status']!='candidate':return []
    assets={asset['id']:asset for asset in case['assets']}
    preview=[]
    for task in frame['tasks']:
        prompt=assets[task['asset_id']].get('prompt')
        if not isinstance(prompt,str) or not prompt.strip():
            raise ActivityContractError('学生题干缺失')
        preview.append({'role':task['role'],'kind':task['kind'],'skill_id':task['skill_id'],
                        'prompt':prompt,'source_id':task['source_id'],
                        'gate':task['gate']})
    return preview


def server_activity_plan(case):
    """Keep all response requirements verbatim; never rewrite them using model prose."""
    return [{**item,
             'activity': ('阅读绑定资料，对照完整题干学习并记录疑问。' if item['kind']=='remediate'
                          else '依据完整题干逐项作答，自行推导并提交所要求的证据。'),
             'required_response': item['prompt'],
             'requirements_origin': 'server_asset_prompt',
             'model_prose_included': False}
            for item in student_preview(case)]
