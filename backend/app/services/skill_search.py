"""Search canonical skills once, retaining all explicit course/chapter placements."""
from app.core.db import rows


def search(db,query):
    query=query.strip()[:100]
    skills=rows(db,'''SELECT s.id,s.name,c.name AS course FROM curriculum_catalog_skills s
        LEFT JOIN curriculum_catalog_courses c ON c.id=s.course_id
        WHERE :q='' OR instr(lower(s.name),lower(:q))>0 OR instr(lower(s.id),lower(:q))>0
        OR EXISTS (SELECT 1 FROM curriculum_course_skills cs JOIN curriculum_catalog_courses cc ON cc.id=cs.course_id
            WHERE cs.skill_id=s.id AND instr(lower(cc.name),lower(:q))>0)
        OR EXISTS (SELECT 1 FROM learning_skill_chapters sc
            JOIN learning_chapters ch ON ch.id=sc.chapter_id AND ch.course_id=sc.course_id
            JOIN curriculum_course_skills cs ON cs.course_id=sc.course_id AND cs.skill_id=sc.skill_id
            WHERE sc.skill_id=s.id AND instr(lower(ch.title),lower(:q))>0)
        ORDER BY CASE WHEN s.id=:q THEN 0 WHEN s.name=:q THEN 1 ELSE 2 END,c.name,s.id LIMIT 50''',q=query)
    if not skills:return []
    params={f's{i}':s['id'] for i,s in enumerate(skills)}
    placeholders=','.join(':'+key for key in params)
    placements=rows(db,f'''SELECT cs.skill_id,c.id AS course_id,c.name AS course_name,
        ch.id AS chapter_id,ch.title AS chapter_name
        FROM curriculum_course_skills cs JOIN curriculum_catalog_courses c ON c.id=cs.course_id
        LEFT JOIN learning_skill_chapters sc ON sc.course_id=cs.course_id AND sc.skill_id=cs.skill_id
        LEFT JOIN learning_chapters ch ON ch.id=sc.chapter_id AND ch.course_id=cs.course_id
        WHERE cs.skill_id IN ({placeholders}) ORDER BY c.name,c.id,ch.position,ch.id''',**params)
    grouped={s['id']:{} for s in skills}
    for placement in placements:
        courses=grouped[placement['skill_id']]
        course=courses.setdefault(placement['course_id'],{'id':placement['course_id'],'name':placement['course_name'],'chapters':[]})
        if placement['chapter_id'] and placement['chapter_id'] not in {ch['id'] for ch in course['chapters']}:
            course['chapters'].append({'id':placement['chapter_id'],'name':placement['chapter_name']})
    return [{**s,'courses':list(grouped[s['id']].values())} for s in skills]
