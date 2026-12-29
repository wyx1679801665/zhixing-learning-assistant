"""Local administrator workflow. Each business operation owns its transaction."""
import hashlib
import json
import threading
from typing import Literal
from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel, Field, StrictBool
from app.api import practice_pack as bank, professional as courses, deployment
from app.api.ai_setup import admin
from app.core.db import transaction, one, rows, audit, now, dump
from app.core.security import fail
from app.services import deploy_backup as backup, lesson_companion as notes

router = APIRouter(prefix='/admin/onboarding')
# The desktop service already holds an exclusive database instance lock.
gate = threading.RLock()
running = set()


class Plan(BaseModel):
    fingerprint: str
    scope: Literal['all', 'questions', 'courses', 'catalog'] = 'all'
    batch: str = Field(default='', pattern='^(B0[1-6])?$')
    confirm: StrictBool = False
    request_id: str = Field(min_length=8, max_length=80, pattern='^[a-zA-Z0-9_-]+$')
    previous: str = ''


def latest(db):
    row = one(db, "SELECT detail FROM audit_logs WHERE action='resource_setup' ORDER BY rowid DESC LIMIT 1")
    if not row:
        return None
    job = json.loads(row['detail'])
    if job['state']=='running' and job['id'] not in running:
        job.update(state='interrupted', message='服务已重启，请核对清单后继续。')
    return job


def save(job, user):
    job['updated'] = now()
    with transaction() as db:
        audit(db,user['id'],'resource_setup',job['id'],dump(job))


def inspect(db):
    items = list(courses.snapshot(db))
    report, ready = bank.inspect_pack(db,'')
    lessons = [(c['id'],l['skill']) for c in items for l in c['lessons']]
    raw = (courses.FILE.parent/'companion.json').read_bytes()
    entries = json.loads(raw)
    valid = [entries[k] for cid,k in lessons if entries.get(k,{}).get('course')==cid and entries[k].get('guide')]
    pending = [c for c in items if not c['current'] and not c['duplicate']]
    revisions = [(c['id'],c['current'],c['duplicate'],c['missing']) for c in items]
    files = ('bit-cs-all-years-draft.json','public-sources-catalog.json','python-foundations/pack.json')
    source = b''.join((courses.FILE.parent/f).read_bytes() for f in files)
    signature = hashlib.sha256(source+raw+courses.FILE.read_bytes()+bank.FILE.read_bytes()+
        dump([revisions,[q['id'] for q in ready],report['errors']]).encode()).hexdigest()
    linked=set()
    for row in rows(db, """SELECT c.offering_id,l.id,l.skill_ids,m.skill_id,m.course_id,v.extraction_json
        FROM offering_chapters c JOIN offering_lessons l ON l.chapter_id=c.id
        JOIN offering_lesson_resources r ON r.lesson_id=l.id
        JOIN resource_versions v ON v.id=r.version_id
        JOIN learning_material_links m ON m.resource_version_id=v.id
        WHERE c.offering_id LIKE 'professional-%'"""):
        if (row['offering_id']=='professional-'+row['course_id'] and
            json.loads(row['skill_ids'])==[row['skill_id']] and row['skill_id'] in entries and
            json.loads(row['extraction_json'] or '{}').get('kind')=='professional_intro'):
            linked.add(row['id'])
    stages = {x['status']:x['n'] for x in rows(db,
        'SELECT status,count(*) n FROM question_review_candidates WHERE pack_id=:p GROUP BY status',p=bank.PACK)}
    return dict(linked=len(linked),fingerprint=signature, total=len(items), catalog=sum(not c['missing'] for c in items),
        foundation=any(c['missing'] and not c['id'].startswith('public-') for c in items),
        professional=any(c['missing'] and c['id'].startswith('public-') for c in items),
        new=len(pending), conflicts=[c['title'] for c in items if c['duplicate']],
        drafts=sum((c['current'] or {}).get('status')=='draft' for c in items),
        published=sum((c['current'] or {}).get('status')=='published' for c in items),
        archived=sum((c['current'] or {}).get('status')=='archived' for c in items),
        lessons=len(lessons), guides=len(valid), videos=sum(bool(x.get('video',{}).get('url')) for x in valid),
        pending=sum(bool(x.get('video',{}).get('pending')) for x in valid),
        paused=sum(not v for v in notes.switches(db).values()),
        questions=sum(report['counts'].values()), ready=report['ready'], waiting=report['waiting'],
        issues=report['invalid'], existing=report['skipped'], stages=stages)


@router.get('/status')
@router.post('/preview')
def status(user=Depends(admin)):
    with gate, transaction() as db:
        first = one(db,"SELECT id FROM audit_logs WHERE action='setup_welcome' AND actor_id=:u",u=user['id'])
        dismissed = one(db,"SELECT id FROM audit_logs WHERE action='setup_dismissed' AND actor_id=:u",u=user['id'])
        return dict(**inspect(db),welcome=bool(first and not dismissed),job=latest(db))


@router.post('/skip')
def skip(user=Depends(admin)):
    with transaction() as db:
        audit(db,user['id'],'setup_dismissed',user['id'])
    return {'skipped':True}


@router.get('/progress')
def progress(id:str='',user=Depends(admin)):
    with gate, transaction() as db:
        job=latest(db)
        if id and (not job or job['id']!=id):
            row=one(db,"SELECT detail FROM audit_logs WHERE action='resource_setup' AND target_id=:i ORDER BY rowid DESC LIMIT 1",i=id)
            if not row:fail(404,'任务不存在')
            job=json.loads(row['detail'])
            if job['state']=='running':job['state']='interrupted'
        return {'job':job}


def execute(job,user,plan):
    def step(label):
        job['step']=label
        save(job,user)

    try:
        step('创建并校验备份')
        job['backup']=backup.create(user=user['id'])
        if not backup.prepare(job['backup'],user['id'])['verified']:
            raise ValueError()
        with transaction() as db:
            if inspect(db)['fingerprint']!=plan.fingerprint:
                raise ValueError()
        job['done']+=1
        if job['foundation']:
            step('准备 Python 基础内容')
            deployment.foundations()
            job['done']+=1
        if job['professional']:
            step('准备专业目录与公开导读')
            deployment.practice_catalog(True)
            job['done']+=1
        for batch in job['batches']:
            step('检查并导入 '+batch+' 题目草稿')
            result=bank.load(bank.Import(batch=batch,confirm=True),user)
            job['added']+=result['ready']
            if result.get('operation'):job['operations'].append(result['operation'])
            job['done']+=1
        if plan.scope in ('all','courses'):
            step('补充专业课程草稿')
            eligible=[c['id'] for c in courses.inspect(user) if not (c['missing'] or c['current'] or c['duplicate'])]
            if eligible:
                result=courses.apply(courses.Batch(action='import',ids=eligible,confirm=True),user)
                job['created']=len(result['changed'])
            job['done']+=1
        step('核对目录、题目与课时')
        with transaction() as db:
            final=inspect(db)
            partial=final['catalog']!=final['total'] or final['guides']!=final['lessons'] or final['videos']!=final['lessons']
            if plan.scope in ('all','questions'):
                check=bank.inspect_pack(db,plan.batch)[0]
                partial |= bool(check['errors'] or check['ready'])
            if plan.scope in ('all','courses'):
                partial |= bool(final['new'] or final['conflicts'])
        job.update(state='partial' if partial else 'done',done=job['total'],
                   message='部分资料需核对，请查看清单。' if partial else '所选资料已准备。新增课程与练习题仍需审核发布。')
    except (Exception,SystemExit):
        job.update(state='failed',message=job['step']+'未完成，请检查磁盘、备份和资料版本，再核对清单续办。')
    finally:
        with gate:
            running.discard(job['id'])
            save(job,user)


@router.post('/start')
def start(plan:Plan, background:BackgroundTasks,user=Depends(admin)):
    if not plan.confirm:fail(422,'请确认备份、导入范围和导读公开范围')
    with gate:
        with transaction() as db:
            ident=hashlib.sha256((user['id']+'|'+plan.request_id).encode()).hexdigest()
            old=one(db,"SELECT detail FROM audit_logs WHERE action='resource_setup' AND target_id=:i ORDER BY rowid DESC LIMIT 1",i=ident)
            if old:
                cached=json.loads(old['detail'])
                if (cached['fingerprint'],cached['scope'],cached['batch'])!=(plan.fingerprint,plan.scope,plan.batch):
                    fail(409,'请求编号已使用，请重新预检')
                if cached['state']=='running' and ident not in running:
                    cached.update(state='interrupted',message='请重新检查清单并继续')
                return cached
            if running:fail(409,'当前已有准备任务，刷新查看进度')
            last=latest(db)
            if plan.previous and (not last or last['id']!=plan.previous or last['state'] not in ('failed','partial','interrupted')
                                  or last['scope']!=plan.scope or last['batch']!=plan.batch):
                fail(409,'请重新查看上次任务及范围')
            preview=inspect(db)
            if preview['fingerprint']!=plan.fingerprint:fail(409,'资料已变化，请重新检查清单')
        batches=([plan.batch] if plan.batch else ['B0'+str(i) for i in range(1,7)]) if plan.scope in ('all','questions') else []
        job=dict(id=ident,state='running',step='等待备份',scope=plan.scope,batch=plan.batch,
                 batches=batches,foundation=preview['foundation'],professional=preview['professional'],
                 total=2+len(batches)+int(preview['foundation'])+int(preview['professional'])+int(plan.scope in ('all','courses')),
                 done=0,added=0,created=0,operations=[],fingerprint=plan.fingerprint,previous=plan.previous)
        save(job,user)
        running.add(ident)
        background.add_task(execute,job,user,plan)
        return dict(job)


@router.post('/retry')
def retry(plan:Plan,background:BackgroundTasks,user=Depends(admin)):
    if not plan.previous:
        fail(422,'请指定待续办任务')
    return start(plan,background,user)
