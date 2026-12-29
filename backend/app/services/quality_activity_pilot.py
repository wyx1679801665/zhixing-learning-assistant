"""Admin-only single-case pilot for the offline teaching-v5 activity contract."""
from app.services.ai_runtime import secret as ai_secret
import json
from pathlib import Path
import hashlib
import re
from fastapi import HTTPException

from app.core.db import DATA,transaction,one,now,uid,dump,audit
from app.core.security import fail
from app.services.quality_activity_contract import ActivityContractError,request,validate,student_preview,server_activity_plan
from app.services.quality_evaluation import cases
from app.services.quality_activity_pilot_cases import DOMAINS,domain_case

PILOT_TOPICS={'functions','recursion','stack'}|set(DOMAINS)
REVIEW_CRITERIA=('correctness','coverage','no_answer_leak','alignment')
PILOT_SCENARIOS={'default','weak','mastered','low_budget','missing_source'}


def read_pilot(config_id,report_id):
    if not re.fullmatch(r'[0-9a-f]{32}',report_id):fail(404,'试评记录不存在')
    path=DATA/'quality-runs'/('v5-pilot-'+report_id+'.json')
    if not path.is_file():fail(404,'试评记录不存在')
    raw=path.read_bytes()
    report=json.loads(raw)
    if report.get('model_config_id')!=config_id:fail(404,'试评记录不存在')
    # Old pilots predate release status and safe student previews. Never infer
    # permission to publish or rebuild their preview from today's sources.
    report.setdefault('outcome',{}).setdefault('release_status','blocked_legacy_review_required')
    report['outcome'].setdefault('student_preview',[])
    reviews=[]
    for item in (DATA/'quality-runs'/'pilot-reviews').glob(report_id+'-*.json'):
        review=json.loads(item.read_text('utf-8'))
        if review.get('report_hash')==hashlib.sha256(raw).hexdigest():reviews.append(review)
    return {'id':report_id,'report':report,'reviews':sorted(reviews,key=lambda item:(item['created_at'],item['id']))}


def list_pilots(config_id):
    paths=sorted((DATA/'quality-runs').glob('v5-pilot-*.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    result=[]
    for path in paths:
        report=json.loads(path.read_text('utf-8'))
        if report.get('model_config_id')!=config_id:continue
        result.append({'id':path.stem.removeprefix('v5-pilot-'),'topic':report['topic'],
                       'material_version':report.get('material_version','v1'),
                       'scenario':report.get('scenario','default'),
                       'finished_at':report['finished_at'],'release_status':report.get('outcome',{}).get('release_status','blocked_legacy_review_required')})
        if len(result)==50:break
    return result


def review_pilot(config_id,report_id,body,actor):
    data=read_pilot(config_id,report_id)
    if not data['report']['outcome']['valid']:fail(409,'模型调用或结构校验失败，不能登记内容通过结论')
    checks=body.get('checks')
    if not isinstance(checks,dict) or set(checks)!=set(REVIEW_CRITERIA) or any(type(value) is not bool for value in checks.values()):
        fail(422,'请逐项填写四项内容复核结论')
    comment=body.get('comment')
    if not isinstance(comment,str) or not 10<=len(comment.strip())<=4000:fail(422,'请填写10至4000字的复核依据')
    raw=(DATA/'quality-runs'/('v5-pilot-'+report_id+'.json')).read_bytes()
    review={'id':uid(),'report_id':report_id,'report_hash':hashlib.sha256(raw).hexdigest(),
            'reviewer_id':actor,'created_at':now(),'checks':checks,'comment':comment.strip(),
            'verdict':'content_pass' if all(checks.values()) else 'content_rejected',
            'release_status':'blocked_pilot_only'}
    folder=DATA/'quality-runs'/'pilot-reviews';folder.mkdir(exist_ok=True)
    with (folder/(report_id+'-'+review['id']+'.json')).open('x',encoding='utf-8') as file:file.write(dump(review))
    with transaction() as db:audit(db,actor,'quality_v5_content_review',report_id,dump({'review_id':review['id'],'verdict':review['verdict']}))
    return read_pilot(config_id,report_id)


def run_pilot(config_id,topic,actor,scenario='default',material_version='v1'):
    import os
    from app.api.models import call_model
    if not isinstance(topic,str) or topic not in PILOT_TOPICS:fail(422,'试评主题无效')
    if not isinstance(scenario,str) or scenario not in PILOT_SCENARIOS:fail(422,'试评状态无效')
    if material_version not in ('v1','v2','v3') or (material_version in ('v2','v3') and topic not in DOMAINS):
        fail(422,'该主题不支持所选素材版本')
    with transaction() as db:
        config=one(db,"SELECT * FROM model_configs WHERE id=:i AND status IN ('active','approved')",i=config_id)
        if not config:fail(404,'请先选择服务并完成基础测试，再运行单场景试评')
    sample=(domain_case(topic) if topic in DOMAINS else
            next(case for case in cases() if case['skill_id']==topic and request(case)['status']=='candidate'))
    if material_version=='v2':
        from app.services.quality_activity_pilot_cases_v2 import domain_case_v2
        sample=domain_case_v2(topic)
    elif material_version=='v3':
        from app.services.quality_activity_pilot_cases_v3 import domain_case_v3
        sample=domain_case_v3(topic)
    if scenario in ('weak','mastered'):sample['prerequisite']['state']=scenario
    elif scenario=='low_budget':sample['budget_minutes']=1
    elif scenario=='missing_source':sample['sources']=[source for source in sample['sources'] if source['role']!='target']
    if scenario!='default':sample['id']+='-'+scenario
    spec=request(sample)
    if spec['status']=='candidate' and not ai_secret(config['secret_env']):fail(409,'服务端没有模型密钥','MODEL_KEY_MISSING')
    started=now()
    response=None
    metadata=None
    try:
        if spec['status']!='candidate':
            raise ActivityContractError('服务端前置检查未通过：预算或资料不足，未调用模型')
        response=call_model(config,dump(spec['model_request']))
        metadata=response.pop('_provider_meta',None)
        accepted=validate(sample,response)
        outcome={'valid':True,'accepted':accepted,'student_preview':student_preview(sample),
                 'server_activity_plan':server_activity_plan(sample),
                 'release_status':'blocked_pending_human_review','error':None}
    except ActivityContractError as exc:
        outcome={'valid':False,'accepted':None,'student_preview':[],
                 'release_status':'blocked_precondition' if spec['model_request'] is None else 'blocked_invalid','error':str(exc)}
    except HTTPException as exc:
        detail=exc.detail if isinstance(exc.detail,dict) else {}
        code=detail.get('code')
        # Keep provider failures reviewable without storing raw errors or secrets.
        code=code if isinstance(code,str) and code.startswith('MODEL_') and code.replace('_','').isalnum() and len(code)<=80 else 'MODEL_CALL_FAILED'
        outcome={'valid':False,'accepted':None,'student_preview':[],
                 'release_status':'blocked_model_error','error':'模型调用失败，请核查服务配置后重新试评。',
                 'error_code':code}
    report={'contract':'teaching-v5-activities','case_id':sample['id'],'topic':topic,'scenario':scenario,
            'material_version':material_version,
            'usage_policy':{
                'scope':'isolated_admin_pilot',
                'model_response_audience':'admin_review_only',
                'model_response_may_be_student_activity':False,
                'student_arrangement_origin':'server_asset_prompt',
                'formal_path_eligible':False,
                'human_review_does_not_authorize_publication':True},
            'server_decision':spec['frame'],'model_called':spec['model_request'] is not None,
            'model_config_id':config_id,'model':config['model'],'started_at':started,
            'finished_at':now(),'request':spec['model_request'],'response':response,
            'provider_meta':metadata,'outcome':outcome,'human_review':'pending',
            'note':'单场景试评；不计入正式质量报告或学生路径'}
    folder=DATA/'quality-runs';folder.mkdir(exist_ok=True)
    report_id=uid()
    path=folder/('v5-pilot-'+report_id+'.json')
    path.write_text(dump(report),encoding='utf-8')
    with transaction() as db:audit(db,actor,'quality_v5_pilot',report_id,dump({'case_id':sample['id'],'valid':outcome['valid']}))
    return {'id':report_id,'report':report}
