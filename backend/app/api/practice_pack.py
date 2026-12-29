"""Teacher review queue for the pinned B01–B06 practice collection."""
import json
import re
import hashlib
from pathlib import Path
from collections import Counter
from typing import Literal
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from app.core.db import transaction, rows, one, insert, run, dump, now, uid, audit
from app.core.security import current_user, role, fail
from app.api.learning_catalog import can_review, skill
from app.api.question_bank import Question, validated, validate_scope
from app.services.curriculum_governance import check_question, normalize_fill_answer

router = APIRouter(prefix='/practice-pack')
PACK = 'zx-practice-3000'
FILE = Path(__file__).resolve().parents[3] / 'docs/curriculum/B01-B06.json'


def issues(q):
    problems = []
    for k in ('prompt','answer','explanation','source'):
        if not isinstance(q.get(k),str) or not q[k].strip():
            problems.append(k+' 为空')
    if q['kind']=='单选题':
        opts=q['options']
        if len(opts)!=4 or len(set(x.strip() for x in opts if x.strip()))!=4 or q['answer'] not in list('ABCD'):
            problems.append('请核对四个互异选项和答案字母')
        elif q['result']!=opts[ord(q['answer'])-65]:
            problems.append('答案与选项不一致')
    elif q['kind']=='填空题':
        if not normalize_fill_answer(q['answer']) or len(q['answer'])>200:
            problems.append('填空答案无效')
    elif q['kind']!='主观题':
        problems.append('题型不支持')
    return problems


def inspect_pack(db,batch):
    raw=FILE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='12e6a046cad6f78e8c0bdbb5f7b3976a91b89b72da6a9a2e62956892973fdfae':
        fail(409,'题包校验失败，请恢复原版文件')
    items=json.loads(raw)
    known={(s['course_id'],s['skill_id']) for s in rows(db,'SELECT course_id,skill_id FROM curriculum_course_skills')}
    existing={r['id'] for r in rows(db,'SELECT id FROM question_review_candidates')}
    ready=[]; errors=[]; skipped=0
    counts=Counter(); seen=set()
    for q in items:
        key=re.sub(r'\s+','',q['prompt'])
        err=issues(q)
        if key in seen or q['id'] in seen:
            err.append('编号或题干重复')
        seen.update([key,q['id']])
        if batch and q['batch']!=batch:continue
        counts[q['kind']]+=1
        if q['id'] in existing:
            skipped+=1
            continue
        if (q['course_id'],q['skill_id']) not in known:
            err.append('缺少课程或知识点关联')
        if err:
            errors.append(dict(code="waiting" if err==["缺少课程或知识点关联"] else "invalid",id=q['id'],reason='、'.join(err)))
        else:ready.append(q)
    waiting=sum(x['code']=='waiting' for x in errors)
    return dict(waiting=waiting,invalid=len(errors)-waiting,counts=counts,ready=len(ready),skipped=skipped,errors=errors),ready


@router.get('/preview')
def preview(batch:str='',user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:return inspect_pack(db,batch)[0]


class Import(BaseModel):
    batch:str=Field(default='',pattern='^(B0[1-6])?$')
    confirm:Literal[True]


@router.post('/import')
def load(body:Import,user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:
        report,items=inspect_pack(db,body.batch)
        if not items:return report
        operation=uid()
        run(db,'INSERT OR IGNORE INTO question_source_packs(id,payload,imported_at) VALUES(:i,:p,:t)',i=PACK,p=dump({'id':PACK}),t=now())
        for q in items:
            q.update(operation=operation,revision=1)
            insert(db,'question_review_candidates',id=q['id'],pack_id=PACK,skill_id=q['skill_id'],payload=dump(q),status='draft',imported_at=now())
        audit(db,user['id'],'practice_import',operation,dump({'count':len(items)}))
        return {**report,'operation':operation}


@router.get('')
def listing(batch:str='',kind:str='',status:str='',search:str='',page:int=Query(1,ge=1),user=Depends(current_user),course:str="",selection:bool=False):
    role(user,'teacher','admin')
    with transaction() as db:
        allowed=None if user['role']=='admin' else {r['course_id'] for r in rows(db,'SELECT course_id FROM course_reviewers WHERE teacher_id=:u',u=user['id'])}
        found=[];ops=Counter();groups=Counter()
        for row in rows(db,'SELECT payload,status FROM question_review_candidates WHERE pack_id=:p ORDER BY id',p=PACK):
            q=json.loads(row['payload'])
            if allowed is not None and q['course_id'] not in allowed:continue
            if row['status']=='draft' and q['revision']==1:ops[q['operation']]+=1
            if (batch and batch!=q['batch']) or (kind and kind!=q['kind']) or (status and status!=row['status']):continue
            groups[q['course']]+=1
            if course and q['course']!=course:continue
            if search.lower() not in ' '.join(q[k] for k in ('id','course','skill_name','prompt','course_id')).lower():continue
            found.append({**q,'status':row['status']})
        if selection:
            return dict(refs=[dict(id=q['id'],revision=q['revision']) for q in found])
        return dict(groups=groups,total=len(found),items=found[10*(page-1):10*page],operations=ops if allowed is None else {})


@router.post('/rollback/{operation}')
def rollback(operation:str,body:Import,user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:
        result=run(db,"""DELETE FROM question_review_candidates WHERE pack_id=:p AND status='draft'
            AND json_extract(payload,'$.operation')=:o AND json_extract(payload,'$.revision')=1""",p=PACK,o=operation)
        audit(db,user['id'],'practice_rollback',operation,str(result.rowcount))
        return {'removed':result.rowcount}


class Ref(BaseModel):
    id:str
    revision:int


class Change(BaseModel):
    items:list[Ref]=Field(min_length=1,max_length=20)
    action:Literal['edit','approve','reject','publish']
    comment:str=Field(default='',max_length=500)
    prompt:str=Field(default='',max_length=4000)
    answer:str=Field(default='',max_length=1000)
    explanation:str=Field(default='',max_length=4000)
    options:list[str]=Field(default_factory=list,max_length=4)
    skill_id:str=''
    confirmed:bool=False


def release(db,q,user,reason):
    sid=q['skill_id'];cid=q['course_id']
    skill(db,cid,sid)
    vid=uid();qid=uid()
    source=q['id']+' · '+q['source']+' · 公开练习'
    if q['kind']=='主观题':
        content=validated(Question(skill=sid,prompt=q['prompt'],kind='subjective',purpose='practice',
            answer='参考答案：'+q['answer'],explanation='评分提示：'+q['explanation'],group=q['batch'],
            family=q['family'],source=source,rubric_dimensions=[dict(name='依据、推理与结论',maximum=10,skills=[sid])]))
        validate_scope(db,content)
        insert(db,'bank_versions',id=vid,question_id=qid,version=1,owner_id=user['id'],content=dump(content),status='published',created_at=now())
        for action in ('submit','approve','publish'):
            insert(db,'bank_reviews',id=uid(),version_id=vid,actor_id=user['id'],action=action,comment=reason,created_at=now())
    else:
        choice=q['kind']=='单选题'
        insert(db,'learning_questions',id=qid,course_id=cid,owner_id=user['id'],created_at=now())
        insert(db,'learning_question_versions',id=vid,question_id=qid,course_id=cid,skill_id=sid,version=1,
               phase='practice',kind='choice' if choice else 'fill',prompt=q['prompt'],
               options=dump(q['options'] if choice else [q['answer']]),answer=ord(q['answer'])-65 if choice else 0,
               explanation=q['explanation'],source=source,created_at=now())
        check=check_question(db,vid)
        if check['status']!='passed':fail(422,'课程题目结构校验失败')
        run(db,"UPDATE learning_question_versions SET status='published',reviewer_id=:u WHERE id=:i",u=user['id'],i=vid)
        insert(db,'curriculum_validation_events',id=uid(),revision_id=check['revision_id'],method='human_review',status='passed',checks=dump({'confirmed':True,'reason':reason}),reviewer_id=user['id'],created_at=now())
    return vid


@router.post('/review')
def review(body:Change,user=Depends(current_user)):
    role(user,'teacher','admin')
    action=body.action
    if action=='publish':role(user,'admin')
    if action=='edit' and len(body.items)!=1:fail(422,'一次只能修改一道题')
    if action!='edit' and (not body.comment.strip() or not body.confirmed):fail(422,'请确认审核并填写依据')
    with transaction() as db:
        for ref in body.items:
            row=one(db,'SELECT * FROM question_review_candidates WHERE id=:i AND pack_id=:p',i=ref.id,p=PACK)
            if not row:fail(404,'草稿不存在')
            q=json.loads(row['payload'])
            if not can_review(db,user,q['course_id']):fail(403,'未获本课程审核权限')
            if ref.revision!=q['revision'] or row['status']=='published':fail(409,'状态已变化，请刷新')
            status={'edit':'draft','approve':'approved','reject':'rejected','publish':'published'}[action]
            if action=='edit':
                sid=body.skill_id.strip() or q['skill_id']
                q.update(prompt=body.prompt.strip(),answer=body.answer.strip(),explanation=body.explanation.strip(),
                         skill_id=sid,skill_name=skill(db,q['course_id'],sid)['name'])
                if q['kind']=='单选题':q['options']=[v.strip() for v in body.options]
                q['result']=q['options'][ord(q['answer'])-65] if q['kind']=='单选题' and len(q['options'])==4 and q['answer'] in list('ABCD') else q['answer']
            if action=='approve' and row['status']!='draft':fail(409,'请先修订并保存为草稿')
            if action!='reject' and issues(q):fail(422,'、'.join(issues(q)))
            if action=='publish':
                if row['status']!='approved':fail(409,'须先逐题核对并审核通过')
                q['version_id']=release(db,q,user,body.comment)
            q.update(revision=q['revision']+1,comment=body.comment,status=status)
            run(db,'UPDATE question_review_candidates SET skill_id=:s,payload=:v,status=:a WHERE id=:i',s=q['skill_id'],v=dump(q),a=status,i=ref.id)
            audit(db,user['id'],'practice_'+action,ref.id,body.comment)
    return {'count':len(body.items)}
