"""Course chapter organization; independent of prerequisites and mastery evidence."""
import hashlib
from app.core.db import one,rows,run,insert,uid,dump,audit
from app.core.security import fail


def snapshot(db,course_id):
    if not one(db,'SELECT id FROM curriculum_catalog_courses WHERE id=:i',i=course_id):fail(404,'课程不存在')
    skills=[r['skill_id'] for r in rows(db,'SELECT skill_id FROM curriculum_course_skills WHERE course_id=:c ORDER BY skill_id',c=course_id)]
    chapters=rows(db,'SELECT id,title,position FROM learning_chapters WHERE course_id=:c ORDER BY position,id',c=course_id)
    links=rows(db,'SELECT chapter_id,skill_id FROM learning_skill_chapters WHERE course_id=:c ORDER BY chapter_id,skill_id',c=course_id)
    grouped={ch['id']:[] for ch in chapters}
    for link in links:
        if link['chapter_id'] in grouped:grouped[link['chapter_id']].append(link['skill_id'])
    for chapter in chapters:chapter['skill_ids']=grouped[chapter['id']]
    assigned={link['skill_id'] for link in links}&set(skills)
    revision=hashlib.sha256(dump({'chapters':chapters,'course_skill_ids':skills}).encode()).hexdigest()
    return {'revision':revision,'chapters':chapters,'chapter_count':len(chapters),'total_skill_count':len(skills),
            'assigned_skill_count':len(assigned),'unassigned_skill_ids':[s for s in skills if s not in assigned]}


def checked(db,cid,expected):
    current=snapshot(db,cid)
    if expected!=current['revision']:fail(409,'章节结构已变化，请刷新后重新核对')
    return current


def chapter(db,cid,ident):
    found=one(db,'SELECT * FROM learning_chapters WHERE id=:i AND course_id=:c',i=ident,c=cid)
    if not found:fail(404,'章节不存在或不属于当前课程')
    return found


def finish(db,cid,before,actor,action,target):
    after=snapshot(db,cid)
    if before['revision']!=after['revision']:
        from app.services.curriculum_search import refresh_course
        refresh_course(db,cid)
        audit(db,actor,action,target,dump({'course_id':cid,'before':before,'after':after}))
    return after


def create(db,cid,title,expected,actor):
    before=checked(db,cid,expected);title=title.strip()
    if not title:fail(422,'章节名称不能为空')
    if any(ch['title']==title for ch in before['chapters']):fail(409,'同课程已存在同名章节')
    ident=uid();position=max((ch['position'] for ch in before['chapters']),default=-1)+1
    insert(db,'learning_chapters',id=ident,course_id=cid,title=title,position=position)
    result=finish(db,cid,before,actor,'chapter_created',ident)
    return {**result,'created_chapter_id':ident}


def rename(db,cid,ident,title,expected,actor):
    before=checked(db,cid,expected);chapter(db,cid,ident);title=title.strip()
    if not title:fail(422,'章节名称不能为空')
    if any(ch['id']!=ident and ch['title']==title for ch in before['chapters']):fail(409,'同课程已存在同名章节')
    run(db,'UPDATE learning_chapters SET title=:t WHERE id=:i',t=title,i=ident)
    return finish(db,cid,before,actor,'chapter_renamed',ident)


def reorder(db,cid,identifiers,expected,actor):
    before=checked(db,cid,expected)
    if len(set(identifiers))!=len(identifiers) or set(identifiers)!={ch['id'] for ch in before['chapters']}:fail(422,'排序须包含本课程全部章节且不能重复')
    # Temporary positive positions avoid the existing UNIQUE(course_id,position).
    offset=max((ch['position'] for ch in before['chapters']),default=0)+len(identifiers)+1
    for i,ident in enumerate(identifiers):run(db,'UPDATE learning_chapters SET position=:p WHERE id=:i AND course_id=:c',p=offset+i,i=ident,c=cid)
    for i,ident in enumerate(identifiers):run(db,'UPDATE learning_chapters SET position=:p WHERE id=:i AND course_id=:c',p=i,i=ident,c=cid)
    return finish(db,cid,before,actor,'chapters_reordered',cid)


def link(db,cid,chapter_id,skills,operation,expected,actor):
    before=checked(db,cid,expected);chapter(db,cid,chapter_id)
    if not skills or len(set(skills))!=len(skills):fail(422,'请选择不重复的知识点')
    known={r['skill_id'] for r in rows(db,'SELECT skill_id FROM curriculum_course_skills WHERE course_id=:c',c=cid)}
    if not set(skills)<=known:fail(422,'只能关联当前课程已有的知识点')
    if operation not in ('add','move','remove'):fail(422,'请选择关联、移动或解除关联')
    for skill in skills:
        if operation=='move':run(db,'DELETE FROM learning_skill_chapters WHERE course_id=:c AND skill_id=:s',c=cid,s=skill)
        if operation=='remove':run(db,'DELETE FROM learning_skill_chapters WHERE course_id=:c AND chapter_id=:h AND skill_id=:s',c=cid,h=chapter_id,s=skill)
        else:run(db,'INSERT OR IGNORE INTO learning_skill_chapters(course_id,chapter_id,skill_id) VALUES(:c,:h,:s)',c=cid,h=chapter_id,s=skill)
    return finish(db,cid,before,actor,'chapter_skills_'+operation,chapter_id)


def delete(db,cid,ident,expected,actor):
    before=checked(db,cid,expected);chapter(db,cid,ident)
    if one(db,'SELECT skill_id FROM learning_skill_chapters WHERE chapter_id=:i LIMIT 1',i=ident):fail(409,'章节仍有关联知识点，请先移动或解除关联')
    if one(db,'SELECT version_id FROM curriculum_chapter_prerequisites WHERE before_id=:i OR after_id=:i LIMIT 1',i=ident):fail(409,'章节被先修关系历史版本引用，暂不支持直接删除')
    run(db,'DELETE FROM learning_chapters WHERE id=:i AND course_id=:c',i=ident,c=cid)
    return finish(db,cid,before,actor,'chapter_deleted',ident)
