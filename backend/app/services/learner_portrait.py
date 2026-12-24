"""Evidence-based learner portrait and class aggregation."""
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.db import one, rows


def points(numerator, denominator):
    return round(100 * numerator / denominator) if denominator else None


def knowledge_ratings(db, student, mastery, class_id=None):
    ratings = {}
    for key, value in mastery.items():
        ratings.setdefault(key.removeprefix('catalog:'), value['probability'])
    if not class_id:
        for row in rows(db, """SELECT e.skill_id,e.probability FROM learning_skill_evaluations e
            JOIN learning_assessments a ON a.id=e.assessment_id
            WHERE a.student_id=:u AND a.status='submitted' ORDER BY a.submitted_at DESC,a.id DESC""", u=student):
            ratings.setdefault(row['skill_id'], row['probability'])
    return ratings


def portrait(db, student, class_id, mastery, events, assignments, done, ontime, goals):
    details = one(db, 'SELECT grade FROM learner_profile_details WHERE student_id=:u', u=student)
    budget = one(db, 'SELECT timezone FROM budgets WHERE user_id=:u', u=student)
    zone = ZoneInfo(budget['timezone'] if budget else 'Asia/Shanghai')
    today = datetime.now(zone).date()
    since = today - timedelta(days=6)

    ratings = knowledge_ratings(db, student, mastery, class_id)

    target_skills = {key.removeprefix('catalog:') for goal in goals for key in json.loads(goal['skills'])}
    studied = {row['id']: row['name'] for row in rows(db, """SELECT DISTINCT c.id,c.name
        FROM curriculum_catalog_courses c JOIN curriculum_catalog_skills s ON s.course_id=c.id
        JOIN json_each(:skills) evidence ON evidence.value=s.id""", skills=json.dumps(list(ratings)))}
    if not class_id:
        for row in rows(db, """SELECT DISTINCT c.id,c.name FROM curriculum_catalog_courses c
            JOIN learning_material_links l ON l.course_id=c.id
            JOIN learning_sessions s ON s.material_link_id=l.id WHERE s.student_id=:u""", u=student):
            studied[row['id']] = row['name']

    active_days = set()
    from datetime import date
    for event in events:
        if event['minutes'] <= 0:
            continue
        day = date.fromisoformat(event['local_date']) if event.get('local_date') else datetime.fromisoformat(event['created_at']).astimezone(zone).date()
        if since <= day <= today:
            active_days.add(day)
    followups = rows(db, """SELECT DISTINCT goal_id FROM diagnoses
        WHERE student_id=:u AND attempt_id IS NOT NULL""", u=student)
    diagnosed = {row['goal_id'] for row in followups}
    followed = sum(goal['id'] in diagnosed for goal in goals)
    covered = len(target_skills & ratings.keys())
    scores = {
        'mastery': points(sum(ratings.values()), len(ratings)),
        'coverage': points(covered, len(target_skills)),
        'goals': points(followed, len(goals)),
        'tasks': points(len(done), len(assignments)),
        'activity': points(len(active_days), 7),
        'punctuality': points(len(ontime), len(done)),
    }
    evidence = {
        'mastery': f'{len(ratings)} 个有测验证据的知识点',
        'coverage': f'{covered}/{len(target_skills)} 个目标知识点有测验证据',
        'goals': f'{followed}/{len(goals)} 个目标已完成诊断',
        'tasks': f'{len(done)}/{len(assignments)} 个任务已完成',
        'activity': f'近7天有 {len(active_days)} 天学习记录',
        'punctuality': f'{len(ontime)}/{len(done)} 个已完成任务按时提交',
    }
    return {'grade': details['grade'] if details else None,
            'scores': scores, 'evidence': evidence,
            'studied_courses': [studied[key] for key in sorted(studied)]}


def class_average(students):
    keys = ('mastery', 'coverage', 'goals', 'tasks', 'activity', 'punctuality')
    scores, evidence = {}, {}
    for key in keys:
        values = [student['portrait']['scores'][key] for student in students
                  if student['portrait']['scores'][key] is not None]
        scores[key] = round(sum(values)/len(values)) if values else None
        evidence[key] = f'{len(values)}/{len(students)} 位学生有可计算数据'
    return {'scores': scores, 'evidence': evidence}
