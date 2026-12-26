"""Portable course outlines contain no enrollment, account, or local file references."""
import json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from fastapi import HTTPException
from pydantic import ValidationError
from app.core.db import transaction, one, rows, run, insert, now, uid, audit
from app.core.security import fail
from app.services import course_offerings as svc
from app.services import course_video

SAMPLES = {
    'ds': ('计算机基础', '学习复杂度、基本数据结构和排序，结合中文图解与公开课练习。'),
    'rag': ('人工智能', '从提示词、向量检索到查询重写，结合 Microsoft Learn 自学。'),
}


def samples():
    root = Path(__file__).parent
    catalog = json.loads((root/'public_courses.json').read_text(encoding='utf8'))
    videos = json.loads((root.parents[2]/'scripts/course_videos.json').read_text(encoding='utf8'))
    for slug, name, mode, base, lessons in catalog['courses']:
        if slug not in SAMPLES:
            continue
        chapters = {}
        for entry, media in zip(lessons, videos[slug], strict=True):
            chapter, title, _, links, *optional = entry
            chapters.setdefault(chapter, []).append(dict(title=title, required=not any(optional),
                videos=media, extensions=links.split()))
        subject, summary = SAMPLES[slug]
        yield slug, subject, svc.Draft(title=name, mode='school_optional',description=summary,
            chapters=[dict(title=k,lessons=v) for k,v in chapters.items()])


def catalog():
    with transaction() as db:
        existing = rows(db, """SELECT id,title,status FROM course_offerings
            WHERE mode='school_optional' ORDER BY updated_at DESC""")
    return dict(courses=existing, samples=[dict(id=k,title=d.title,subject=s,
        lessons=sum(len(c.lessons) for c in d.chapters),
        videos=sum(len(l.videos) for c in d.chapters for l in c.lessons),
        exists=any(x['title']==d.title for x in existing)) for k,s,d in samples()])


def save(db, user, draft, subject, published):
    if one(db,"SELECT id FROM course_offerings WHERE mode='school_optional' AND title=:t",t=draft.title):
        return False
    svc.validate(db,user,draft,published)
    oid=uid()
    insert(db,'course_offerings',id=oid,owner_id=user['id'],updated_at=now(),
           status='published' if published else 'draft',
           **draft.model_dump(exclude={'id','revision','chapters'}))
    svc.replace_outline(db,oid,draft)
    run(db,'UPDATE school_versions SET subject=:s, selectable=:p,reusable=:p WHERE oid=:o',
        s=subject,p=int(published),o=oid)
    audit(db,user['id'],'sample_installed' if published else 'outline_imported',oid)
    return True


def seed(user, selected):
    result=[]
    with transaction() as db:
        for key,subject,draft in samples():
            if key in selected and save(db,user,draft,subject,True):
                result.append(draft.title)
    return result


def portable(raw):
    # Reconstruct only portable fields. Strip private attachments, captions and progress.
    chapters=[]
    for ch in raw['chapters']:
        lessons=[]
        for lesson in ch['lessons']:
            videos=[]
            for item in lesson.get('videos',[]):
                if item['source_type']!='bilibili':
                    continue
                url=item['source_url']
                if set(parse_qs(urlsplit(url).query)) - {'p'} or urlsplit(url).fragment:
                    continue
                videos.append(course_video.Video.model_validate({k:item[k] for k in
                    ('source_type','source_url','title','source_license','duration_seconds','required') if k in item}))
            lessons.append(dict(title=lesson['title'],required=lesson['required'],
                extensions=lesson.get('extensions',[]),videos=videos))
        chapters.append(dict(title=ch['title'],lessons=lessons))
    return svc.Draft(title=raw['title'],description=raw.get('description',''),
        prerequisites=raw.get('prerequisites',''),mode='school_optional',chapters=chapters)


def export_outline(user,oid):
    with transaction() as db:
        row=one(db,svc.BASE+" WHERE o.id=:o AND o.mode='school_optional'",o=oid)
        if not row:
            fail(404,'未找到校级课程')
        draft=portable(svc.detail(db,row,user))
        audit(db,user['id'],'outline_exported',oid)
        return {'format':'zhixing-course-1','course':draft.model_dump(exclude_none=True)}


def import_outline(user,raw):
    try:
        if raw['format']!='zhixing-course-1':
            fail(422,'不支持此课程包格式')
        draft=portable(raw['course'])
    except (ValueError,TypeError,KeyError,AttributeError,ValidationError):
        fail(422,'请检查课程文件及视频字段')
    with transaction() as db:
        if not save(db,user,draft,'',False):
            fail(409,'已有同名课程，请检查名称')
    return {'title':draft.title}
