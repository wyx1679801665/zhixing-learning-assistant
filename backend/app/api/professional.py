"""Curated local catalogue. Only server-bundled content can be installed."""
import hashlib
import json
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StrictBool
from app.core.db import DATA, transaction, rows, one, insert, run, dump, now, audit, uid
from app.core.security import current_user, role, fail
from app.services import course_offerings as svc
from app.api.school import supersede
from app.api.resources import tokenize

router = APIRouter(prefix='/professional')
FILE = Path(__file__).resolve().parents[3] / 'docs/curriculum/professional.json'


def catalogue():
    return json.loads(FILE.read_bytes())


class Batch(BaseModel):
    action: Literal['import', 'publish', 'permissions', 'archive']
    ids: list[str] = Field(min_length=1, max_length=37)
    revisions: dict[str, int] = Field(default_factory=dict)
    selectable: StrictBool = False
    reusable: StrictBool = False
    confirm: StrictBool = False


def snapshot(db):
    known = {(x['course_id'], x['skill_id']) for x in rows(db,
             'SELECT course_id,skill_id FROM curriculum_course_skills')}
    existing = {x['id']:x for x in rows(db, """SELECT o.id,o.title,o.revision,o.status,
        o.owner_id,v.selectable,v.reusable FROM course_offerings o
        JOIN school_versions v ON o.id=v.oid""")}
    titles = {x['title'] for x in existing.values()}
    for c in catalogue():
        c['oid'] = 'professional-' + c['id']
        c['current'] = existing.get(c['oid'])
        c['missing'] = [l['title'] for l in c['lessons'] if (c['id'],l['skill']) not in known]
        c['duplicate'] = c['title'] in titles and not c['current']
        yield c


@router.get('')
def inspect(user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:
        return list(snapshot(db))


def create(db, user, c, files):
    chapters = []
    for i,l in enumerate(c['lessons']):
        if i % 2 == 0:
            chapters.append(dict(title='与'.join(a['title'] for a in c['lessons'][i:i+2]), lessons=[]))
        rid,vid = uid(),uid()
        title = l['title']
        text = f"{c['title']} · {title}\n\n{l['note']}\n\n自检：用自己的话说明上述判断的适用条件，给出一个具体例子并解释结果。"
        data = text.encode()
        key = vid+'.txt'
        path = DATA/'files'/key
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:
            files.append(path)
            f.write(data)
        insert(db,'resources',id=rid,owner_id=user['id'],scope='school',title=title+' · 导读',
               description=l['note'],tags=c['title'],source_license='知行自编导读，仅限本地教学',
               cloud_allowed=0,kind='text',status='published',current_version=vid,created_at=now())
        insert(db,'resource_versions',id=vid,resource_id=rid,filename=title+'.txt',storage_key=key,
               mime='text/plain',bytes=len(data),hash=hashlib.sha256(data).hexdigest(),body=text,
               parse_status='ready',index_status='indexed',review_status='approved',
               extraction_json=dump({'kind':'professional_intro'}),created_at=now())
        run(db,'INSERT INTO chunks VALUES(:r,:v,:b)',r=rid,v=vid,b=tokenize(text))
        insert(db,'learning_material_links',id=uid(),course_id=c['id'],skill_id=l['skill'],
               resource_id=rid,resource_version_id=vid,locator=title)
        videos = [dict(source_type='external',source_url=v['url'],title=v['title']+' · 课程主页',
                 source_license=v['school']+' · 中国大学MOOC原站观看',description=v['scope'])
                 for v in c['links']] if i==0 else []
        chapters[-1]['lessons'].append(dict(title=title,skill_ids=[l['skill']],videos=videos,
            resources=[dict(resource_id=rid,version_id=vid)]))
    draft = svc.Draft(title=c['title'],mode='school_optional',course_id=c['id'],
        description='学习'+'、'.join(l['title'] for l in c['lessons'][:3])+'等主题。',
        prerequisites=c['prior'],chapters=chapters)
    svc.validate(db,user,draft)
    insert(db,'course_offerings',id=c['oid'],owner_id=user['id'],updated_at=now(),status='draft',
           **draft.model_dump(exclude={'id','revision','chapters'}))
    svc.replace_outline(db,c['oid'],draft)
    run(db,'UPDATE school_versions SET subject=:s,selectable=0,reusable=0 WHERE oid=:o',
        s=c['subject'],o=c['oid'])


@router.post('')
def apply(body:Batch,user=Depends(current_user)):
    role(user,'admin')
    files,changed,skipped = [],[],[]
    if not body.confirm:
        fail(422,'请确认操作范围')
    try:
        with transaction() as db:
            index = {c['id']:c for c in snapshot(db)}
            if set(body.ids)-index.keys():
                fail(422,'课程不在资源包内')
            for k in dict.fromkeys(body.ids):
                c = index[k]
                oid,old = c['oid'],c['current']
                if body.action=='import':
                    if old or c['duplicate']:
                        skipped.append(k)
                        continue
                    if c['missing']:
                        fail(409,'请先在题库审核中准备课程目录')
                    create(db,user,c,files)
                else:
                    if not old or old['owner_id']!=user['id'] or old['revision']!=body.revisions.get(k):
                        fail(409,'请刷新列表并核对负责人')
                    obj = svc.get(db,user,oid,True)
                    publish = body.action=='publish'
                    if old['status']!=('draft' if publish else 'published'):
                        fail(409,'所选课程状态不适用')
                    if body.action=='permissions' and (body.selectable or body.reusable) and one(db,
                        "SELECT 1 FROM school_versions v JOIN course_offerings o ON v.oid=o.id WHERE v.series=:s AND v.number>1 AND o.status!='draft'",s=oid):
                        fail(409,'请在课程管理中设置最新发布版本')
                    if publish:
                        svc.validate(db,user,svc.Draft.model_validate(svc.detail(db,obj,user)),True)
                        supersede(db,obj,user)
                    archive = body.action=='archive'
                    run(db,"""UPDATE course_offerings SET status=:s,revision=revision+1,
                        updated_at=:t WHERE id=:o""",s='archived' if archive else 'published',t=now(),o=oid)
                    run(db,'UPDATE school_versions SET selectable=:s,reusable=:r WHERE oid=:o',
                        s=int(body.selectable and not archive),r=int(body.reusable and not archive),o=oid)
                changed.append(k)
            audit(db,user['id'],'professional_'+body.action,'professional',dump(changed))
    except Exception:
        for path in files:
            path.unlink(missing_ok=True)
        raise
    return dict(changed=changed,skipped=skipped)

from app.services import lesson_companion as companion


class Switch(BaseModel):
    course: str
    enabled: StrictBool


class Flag(BaseModel):
    offering: str
    lesson: str
    issue: Literal['视频无法播放','分集不匹配','讲义需修订']


@router.get('/supplements')
def quality(user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:
        flags=companion.switches(db)
        counts={r['target_id']:r['n'] for r in rows(db,
            "SELECT target_id,count(*) n FROM audit_logs WHERE action='lesson_issue' GROUP BY target_id")}
        issues={}
        for r in rows(db,"SELECT target_id, detail, count(*) n FROM audit_logs WHERE action='lesson_issue' GROUP BY target_id,detail"):
            issues.setdefault(r['target_id'],[]).append(r['detail']+' · '+str(r['n']))
        result=[]
        for c in catalogue():
            items=[dict(companion.index()[l['skill']], issues=issues.get(l['skill'],[]), reports=counts.get(l['skill'],0)) for l in c['lessons']]
            result.append(dict(id=c['id'],title=c['title'],enabled=flags.get(c['id'],True),items=items))
        return result


@router.put('/supplements')
def configure(body:Switch,user=Depends(current_user)):
    role(user,'admin')
    if body.course not in {c['id'] for c in catalogue()}:
        fail(404,'未找到课程')
    with transaction() as db:
        companion.toggle(db,body.course,body.enabled)
        audit(db,user['id'],'lesson_supplement',body.course,str(body.enabled))
    return {'enabled':body.enabled}


@router.post('/feedback')
def feedback(body:Flag,user=Depends(current_user)):
    role(user,'student','teacher')
    with transaction() as db:
        obj=svc.get(db,user,body.offering)
        detail=svc.detail(db,obj,user)
        item=next((l.get('companion') for c in detail['chapters'] for l in c['lessons']
                   if l['id']==body.lesson),None)
        if not item:
            fail(404,'当前课时没有可反馈的补充资料')
        sid=item['skill']
        if not one(db,"SELECT id FROM audit_logs WHERE actor_id=:a AND action='lesson_issue' AND target_id=:s AND detail=:d",
                   a=user['id'],s=sid,d=body.issue):
            audit(db,user['id'],'lesson_issue',sid,body.issue)
        return {'recorded':True}