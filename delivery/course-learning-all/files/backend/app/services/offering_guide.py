"""Read-only course recommendations. Assessment ownership and scoring stay in learning_catalog."""

import json

from app.core.db import one, rows
from app.core.security import fail


def _outline(db, oid, student):
    return rows(
        db,
        """
        SELECT l.id,l.title,l.required,l.skill_ids,c.title chapter,coalesce(p.completed,0) completed
        FROM offering_chapters c JOIN offering_lessons l ON l.chapter_id=c.id
        LEFT JOIN offering_progress p ON p.lesson_id=l.id AND p.student_id=:student
        WHERE c.offering_id=:oid ORDER BY c.position,l.position
    """,
        oid=oid,
        student=student,
    )


def _goals(db, student, cid, skills):
    # Both the direct curriculum path and the older mapping-based planner are in use.
    result = []
    for g in rows(
        db,
        """
        SELECT g.id,g.title,g.status,g.due_date,g.weekly_minutes,p.skill_ids,p.auto_enabled,
               coalesce(b.initial_assessment_id,a.id) AS assessment_id
        FROM goals g
        LEFT JOIN project_goal_contexts p ON p.goal_id=g.id
        LEFT JOIN learning_assessments a ON p.proposal_id='course-assessment:'||a.id
          AND a.student_id=g.student_id AND a.course_id=:cid
        LEFT JOIN course_goal_bindings b ON b.goal_id=g.id AND b.course_id=:cid
        WHERE g.student_id=:student AND (b.goal_id IS NOT NULL OR a.id IS NOT NULL)
        ORDER BY g.created_at DESC
    """,
        student=student,
        cid=cid,
    ):
        g["auto_enabled"] = bool(g["auto_enabled"])
        ids = g.pop("skill_ids")
        scope = (
            json.loads(ids)
            if ids
            else [
                x["skill_id"]
                for x in rows(
                    db,
                    "SELECT DISTINCT skill_id FROM learning_assessment_items WHERE assessment_id=:id",
                    id=g["assessment_id"],
                )
            ]
        )
        g["skill_ids"] = [sid for sid in scope if sid in skills]
        if g["skill_ids"]:
            result.append(g)
    return result


def guide(db, offering, lid, student):
    cid = offering["course_id"]
    outline = _outline(db, offering["id"], student)
    for lesson in outline:
        lesson["skill_ids"] = json.loads(lesson["skill_ids"])
    current = next((l for l in outline if l["id"] == lid), None)
    if not current:
        fail(404, "课时不存在")
    course = one(db, "SELECT assessment_mode FROM curriculum_catalog_courses WHERE id=:c", c=cid)
    project = bool(course and course["assessment_mode"] == "project_rubric")
    names = {
        r["id"]: r["name"]
        for r in rows(
            db,
            """SELECT s.id,s.name FROM curriculum_catalog_skills s
        JOIN curriculum_course_skills cs ON cs.skill_id=s.id WHERE cs.course_id=:c""",
            c=cid,
        )
    }
    ids = set(current["skill_ids"]) & names.keys()
    params = {"c": cid, "s": student}
    scores = {}
    for item in rows(
        db,
        """SELECT e.skill_id,e.correct_count,e.total_count,e.probability,
            a.phase,a.submitted_at,a.id AS assessment_id
        FROM learning_assessments a JOIN learning_skill_evaluations e ON e.assessment_id=a.id
        WHERE a.student_id=:s AND a.course_id=:c AND a.status='submitted'
        ORDER BY a.submitted_at DESC,a.rowid DESC""",
        **params,
    ):
        scores.setdefault(item["skill_id"], item)

    # Only show whole papers whose scope fits this lesson. Mixed-scope papers are resumed in the library.
    attempts = []
    pending = set()
    for a in rows(
        db,
        """SELECT a.id,a.phase,a.status,a.created_at,e.score,
             json_group_array(DISTINCT i.skill_id) AS skill_ids,
             min(CASE WHEN v.status='published' THEN 1 ELSE 0 END) AS valid
        FROM learning_assessments a JOIN learning_assessment_items i ON i.assessment_id=a.id
        LEFT JOIN learning_question_versions v ON v.id=i.question_version_id
        LEFT JOIN learning_evaluations e ON e.assessment_id=a.id
        WHERE a.student_id=:s AND a.course_id=:c GROUP BY a.id ORDER BY a.created_at DESC""",
        **params,
    ):
        a["skill_ids"] = json.loads(a["skill_ids"])
        a["valid"] = bool(a["valid"])
        if a["status"] == "open":
            pending.update(a["skill_ids"])
        if set(a["skill_ids"]) <= ids:
            attempts.append(a)
    materials = {
        r["skill_id"]: r
        for r in rows(
            db,
            """SELECT m.skill_id,count(*) AS local_count,
            sum(r.cloud_allowed) AS cloud_count
        FROM learning_material_links m JOIN resources r ON r.id=m.resource_id
        JOIN resource_versions v ON v.id=m.resource_version_id AND v.id=r.current_version
        WHERE m.course_id=:c AND r.scope='school' AND r.status='published'
        AND v.parse_status='ready' AND v.index_status='indexed' AND length(trim(v.body))>0
        GROUP BY m.skill_id""",
            c=cid,
        )
    }
    skills = [
        {
            "id": sid,
            "name": names[sid],
            "latest": scores.get(sid),
            "pending": sid in pending,
            "local": bool(materials.get(sid, {}).get("local_count")),
            "cloud": bool(materials.get(sid, {}).get("cloud_count")),
        }
        for sid in dict.fromkeys(current["skill_ids"])
        if sid in ids
    ]

    suggestions = []
    for l in outline:
        weak = [
            names[k]
            for k in dict.fromkeys(l["skill_ids"])
            if k in names and k in scores and scores[k]["correct_count"] < scores[k]["total_count"]
        ]
        if weak:
            action = "review"
        elif not l["completed"] and l["required"]:
            action = "study"
        elif l["completed"] and any(k in names and k not in scores for k in l["skill_ids"]):
            action = "verify"
        else:
            continue
        suggestions.append(
            {
                "lesson_id": l["id"],
                "title": l["title"],
                "chapter": l["chapter"],
                "action": action,
                "weak": weak,
                "required": bool(l["required"]),
            }
        )
    suggestions.sort(
        key=lambda x: ({"review": 0, "study": 1, "verify": 2}[x["action"]], not x["required"])
    )
    return {
        "course_id": cid,
        "lesson_id": lid,
        "project_mode": project,
        "skills": skills,
        "history": attempts,
        "suggestions": suggestions,
        "goals": _goals(db, student, cid, ids) if ids and not project else [],
    }


def new_course_evidence(db, ctx, active):
    """Allow the existing opt-in worker to react to fresh in-scope course evidence.

    Compare against the most recent planning request, including manual previews.
    event_key and the worker's idempotency key still guard repeated processing.
    """
    if not ctx["proposal_id"].startswith("course-assessment:"):
        return False
    return bool(
        one(
            db,
            """
        SELECT 1 FROM learning_assessments initial
        JOIN course_offerings o ON o.course_id=initial.course_id AND o.status='published'
        LEFT JOIN classes c ON c.id=o.class_id
        JOIN offering_chapters ch ON ch.offering_id=o.id
        JOIN offering_lessons l ON l.chapter_id=ch.id
        JOIN json_each(l.skill_ids) ls
        JOIN project_evidence_links e ON e.skill_id=ls.value AND e.student_id=:u
        JOIN observations obs ON obs.id=e.observation_id AND obs.student_id=:u
        JOIN attempts t ON t.id=obs.attempt_id AND t.student_id=:u
        JOIN learning_questions q ON q.id=e.question_id AND q.course_id=o.course_id
        WHERE initial.id=:a AND initial.student_id=:u AND e.origin='course_assessment'
          AND e.skill_id IN (SELECT value FROM json_each(:scope))
          AND (o.class_id IS NULL OR (c.status='active' AND EXISTS (
            SELECT 1 FROM memberships m WHERE m.class_id=o.class_id AND m.user_id=:u AND m.status='active')))
          AND (o.mode='class_required' OR EXISTS (
            SELECT 1 FROM offering_enrollments en WHERE en.offering_id=o.id AND en.student_id=:u AND en.active=1))
          AND t.created_at>:since
          AND NOT EXISTS (SELECT 1 FROM agent_runs ar WHERE ar.goal_id=:goal AND ar.kind='replan'
                          AND ar.created_at>=t.created_at)
        LIMIT 1
    """,
            u=ctx["student_id"],
            a=ctx["proposal_id"].removeprefix("course-assessment:"),
            scope=ctx["skill_ids"],
            since=active["created_at"],
            goal=ctx["goal_id"],
        )
    )
