"""School governance is separate from the owner-only editing and reporting API."""

import json
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, StrictBool
from app.core.db import audit, dump, insert, now, one, rows, run, transaction, uid
from app.core.security import current_user, fail, role, class_access
from app.services import course_offerings as svc

router = APIRouter(prefix="/school-courses", tags=["全校课程库"])
auth = Depends(current_user)
BASE = (
    svc.BASE.replace(
        "SELECT o.*", "SELECT o.*,v.series,v.number,v.subject,v.selectable,v.reusable"
    )
    + " JOIN school_versions v ON v.oid=o.id"
)


class Settings(svc.Revision):
    selectable: StrictBool
    reusable: StrictBool
    subject: str = Field(default="", max_length=60)


class Transfer(svc.Revision):
    reason: str = Field(min_length=1, max_length=500)


class Submission(svc.Revision):
    offering_id: str
    note: str = Field(default="", max_length=1000)


class Decision(svc.Revision):
    decision: Literal["approve", "return", "withdraw"]
    comment: str = Field(default="", max_length=1000)


class Adopt(svc.Revision):
    class_id: str
    mode: Literal["class_required", "class_optional"]


class Check(svc.Revision):
    state: Literal["broken", "verified"]
    note: str = Field(default="", max_length=500)


def version(db, oid, user, revision=None, owner=False, *, preview_only=False):
    role(user, "teacher", "admin")
    obj = one(db, BASE + " WHERE o.id=:o", o=oid)
    if not obj or (
        user["role"] == "teacher"
        and not ((preview_only or obj["reusable"]) and obj["status"] == "published")
    ):
        fail(404, "课程未开放")
    if owner and obj["owner_id"] != user["id"]:
        fail(403, "请先接管课程")
    if revision is not None and obj["revision"] != revision:
        fail(409, "版本已变化，请刷新")
    return obj


def change(db, obj, user, action, detail=""):
    run(
        db,
        "UPDATE course_offerings SET revision=revision+1,updated_at=:t WHERE id=:o",
        t=now(),
        o=obj["id"],
    )
    audit(db, user["id"], "school_" + action, obj["id"], detail)
    return {"revision": obj["revision"] + 1}


def supersede(db, obj, user):
    v = version(db, obj["id"], user, owner=True)
    for old in rows(
        db,
        BASE + " WHERE v.series=:s AND v.number<:n AND (v.selectable OR v.reusable)",
        s=v["series"],
        n=v["number"],
    ):
        if old["owner_id"] != user["id"]:
            fail(409, "请先接管旧版")
        run(
            db,
            "UPDATE school_versions SET selectable=0,reusable=0 WHERE oid=:o",
            o=old["id"],
        )
        change(db, old, user, "supersede", obj["id"])


def outline(db, obj, user, *, source=None):
    # Whitelist draft fields only. Never retain learner data or source node IDs.
    data = svc.Draft.model_validate(source if source is not None else svc.detail(db, dict(obj), user))
    data.id = data.revision = data.class_id = None
    data.mode = "school_optional"
    for chapter in data.chapters:
        chapter.id = None
        for lesson in chapter.lessons:
            lesson.id = None
    return data


def clone(db, user, body, action, source):
    svc.validate(db, user, body, action != "version")
    oid = uid()
    insert(
        db,
        "course_offerings",
        id=oid,
        owner_id=user["id"],
        updated_at=now(),
        **body.model_dump(exclude={"id", "revision", "chapters"}),
    )
    svc.replace_outline(db, oid, body)
    audit(db, user["id"], "school_" + action, oid, source)
    return oid


def risks(db, obj, user):
    result = []
    checks = {
        r["lid"]: r
        for r in rows(db, "SELECT * FROM school_checks WHERE oid=:o", o=obj["id"])
    }
    for ch in svc.detail(db, dict(obj), user)["chapters"]:
        for lesson in ch["lessons"]:
            check = checks.get(lesson["id"], {})
            problems = [r["title"] for r in lesson["resources"] if r.get("unavailable")]
            if not lesson["skill_ids"]:
                problems.append("未关联知识点")
            if check.get("state") == "broken":
                problems.append("链接待修复")
            links = [v["source_url"] for v in lesson["videos"] if v.get("source_url")]
            links.extend(r["url"] for r in lesson["public_links"])
            result.append(
                dict(
                    id=lesson["id"],
                    title=lesson["title"],
                    chapter=ch["title"],
                    materials=[v["title"] for v in lesson["videos"]] + [
                        r["title"] for r in lesson["resources"]
                        if not r.get("unavailable") and r.get("kind") != "video"
                    ] + [r["title"] for r in lesson["public_links"]],
                    has_extensions=bool(lesson["extensions"]),
                    missing_duration=any(not v.get("duration_seconds") for v in lesson["videos"]),
                    has_video=bool(lesson["videos"] or lesson.get("companion", {}).get("video")),
                    pending_video=bool((lesson.get("companion", {}).get("video") or {}).get("pending")),
                    issues=problems,
                    links=links,
                    state=check.get("state"),
                    note=check.get("note", ""),
                )
            )
    return result


@router.get("")
def library(
    q: str = "",
    subject: str = "",
    status: str = "",
    page: int = Query(1, ge=1),
    user=auth,
):
    role(user, "teacher", "admin")
    with transaction() as db:
        admin = user["role"] == "admin"
        where = " WHERE instr(lower(o.title),lower(:q)) AND instr(lower(v.subject),lower(:s))"
        if not admin:
            where += " AND o.status='published'"
        if status == "reusable":
            where += " AND o.status='published' AND v.reusable=1"
        elif status == "paused":
            where += " AND o.status='published' AND NOT v.selectable"
        elif status == "open":
            where += " AND o.status='published' AND v.selectable"
        elif status:
            where += " AND o.status=:status"
        args = dict(q=q.strip(), s=subject.strip(), status=status)
        total = one(db, "SELECT count(*) n FROM (" + BASE + where + ")", **args)["n"]
        order = "o.updated_at DESC,o.id" if admin else "v.reusable DESC,o.updated_at DESC,o.id"
        items = rows(
            db,
            BASE + where + " ORDER BY " + order + " LIMIT 30 OFFSET :offset",
            offset=(page - 1) * 30,
            **args,
        )
        for obj in items:
            obj["mine"] = obj["owner_id"] == user["id"]
            if admin:
                obj["checks"] = risks(db, obj, user)
                obj["enrolled_count"] = one(
                    db,
                    "SELECT count(*) n FROM offering_enrollments WHERE offering_id=:o AND active=1",
                    o=obj["id"],
                )["n"]
            else:
                obj["adoptions"] = rows(
                    db,
                    """SELECT a.class_id,v.number FROM school_adoptions a
                    JOIN school_versions v ON a.source=v.oid WHERE v.series=:s AND a.actor=:u""",
                    s=obj["series"],
                    u=user["id"],
                )
        counts = (
            one(
                db,
                """SELECT
              count(CASE WHEN v.selectable THEN 1 END) opened,
              count(CASE WHEN NOT v.selectable THEN 1 END) paused,
              count(CASE WHEN EXISTS(SELECT 1 FROM school_checks sc WHERE sc.oid=o.id AND sc.state='broken')
                OR EXISTS(SELECT 1 FROM offering_chapters ch JOIN offering_lessons l ON l.chapter_id=ch.id
                    JOIN offering_lesson_resources x ON x.lesson_id=l.id JOIN resources r ON r.id=x.resource_id
                    WHERE ch.offering_id=o.id AND (r.status!='published' OR r.current_version!=x.version_id OR r.scope!='school'))
                THEN 1 END) flagged
              FROM school_versions v JOIN course_offerings o ON v.oid=o.id
              WHERE o.status='published'""",
            )
            if admin
            else None
        )
        return dict(items=items, total=total, counts=counts)


@router.get("/{oid}/preview")
def preview(oid: str, user=auth):
    with transaction() as db:
        obj = version(db, oid, user, preview_only=True)
        source = svc.detail(db, dict(obj), user)
        data = outline(db, obj, user, source=source)
        changes = []
        if user["role"] == "admin":
            old = one(
                db,
                BASE
                + " WHERE v.series=:s AND v.number<:n ORDER BY v.number DESC LIMIT 1",
                s=obj["series"],
                n=obj["number"],
            )
        else:
            old = one(
                db,
                BASE
                + """ JOIN school_adoptions a ON a.source=o.id
                WHERE v.series=:s AND v.number<:n AND a.actor=:u ORDER BY v.number DESC LIMIT 1""",
                s=obj["series"],
                n=obj["number"],
                u=user["id"],
            )
        if old:
            before = outline(db, old, user)
            changes = [
                k
                for k in ("title", "description", "prerequisites", "course_id")
                if getattr(before, k) != getattr(data, k)
            ]
            for i in range(max(len(before.chapters), len(data.chapters))):
                if before.chapters[i : i + 1] != data.chapters[i : i + 1]:
                    changes.append(f"第 {i + 1} 章")
        result = dict(snapshot=data, changes=changes, previous=old and old["number"])
        if user["role"] == "admin":
            snapshot = data.model_dump()
            # Only expose supplements attached to authorized, unchanged guides.
            for ch, original in zip(snapshot["chapters"], source["chapters"], strict=True):
                for lesson, ref in zip(ch["lessons"], original["lessons"], strict=True):
                    if ref.get("companion"):
                        lesson["companion"] = ref["companion"]
            result["snapshot"] = snapshot
        return result


@router.post("/{oid}/transfer")
def transfer(oid: str, body: Transfer, user=auth):
    role(user, "admin")
    if not body.reason.strip():
        fail(422, "请填写原因")
    with transaction() as db:
        obj = version(db, oid, user, body.revision)
        run(
            db,
            "UPDATE course_offerings SET owner_id=:u WHERE id=:o",
            u=user["id"],
            o=oid,
        )
        return change(
            db, obj, user, "transfer", dump([obj["owner_id"], user["id"], body.reason])
        )


@router.put("/{oid}/availability")
def settings(oid: str, body: Settings, user=auth):
    role(user, "admin")
    with transaction() as db:
        obj = version(db, oid, user, body.revision, True)
        if obj["status"] == "archived":
            fail(409, "归档版本只读")
        if (body.selectable or body.reusable) and one(
            db,
            BASE + " WHERE v.series=:s AND v.number>:n AND o.status!='draft'",
            s=obj["series"],
            n=obj["number"],
        ):
            fail(409, "请使用最新发布版本")
        run(
            db,
            "UPDATE school_versions SET selectable=:selectable,reusable=:reusable,subject=:subject WHERE oid=:o",
            o=oid,
            **body.model_dump(),
        )
        return change(db, obj, user, "availability", body.model_dump_json())


@router.post("/{oid}/versions")
def fork(oid: str, body: svc.Revision, user=auth):
    role(user, "admin")
    with transaction() as db:
        obj = version(db, oid, user, body.revision, True)
        if obj["status"] == "draft" or one(
            db,
            "SELECT 1 FROM school_versions WHERE series=:s AND number>:n",
            s=obj["series"],
            n=obj["number"],
        ):
            fail(409, "请使用最新版本，已有草稿时请直接编辑")
        data = outline(db, obj, user)
        # Withdrawn attachments must not prevent creating a repair draft.
        for ch in data.chapters:
            for lesson in ch.lessons:
                lesson.resources = [
                    r
                    for r in lesson.resources
                    if svc.material(db, obj, r.resource_id, r.version_id)
                ]
                valid = {r.version_id for r in lesson.resources}
                lesson.videos = [
                    v
                    for v in lesson.videos
                    if v.source_type != "local" or v.version_id in valid
                ]
                for v in lesson.videos:
                    if v.caption_id not in valid:
                        v.caption_id = ""
        target = clone(db, user, data, "version", oid)
        run(
            db,
            "UPDATE school_versions SET series=:series,number=:num,subject=:subject,selectable=:selectable,reusable=:reusable WHERE oid=:target",
            target=target,
            num=obj["number"] + 1,
            **obj,
        )
        return {"id": target}


@router.put("/{oid}/checks/{lid}")
def check_link(oid: str, lid: str, body: Check, user=auth):
    role(user, "admin")
    with transaction() as db:
        obj = version(db, oid, user, body.revision, True)
        if not one(db, "SELECT 1" + svc.LESSONS + " AND l.id=:l", o=oid, l=lid):
            fail(404, "课时不存在")
        run(
            db,
            "INSERT OR REPLACE INTO school_checks VALUES(:o,:l,:state,:note)",
            o=oid,
            l=lid,
            **body.model_dump(),
        )
        return change(db, obj, user, "check", dump([lid, body.state, body.note]))


@router.post("/submissions")
def submit(body: Submission, user=auth):
    role(user, "teacher")
    with transaction() as db:
        obj = svc.get(db, user, body.offering_id, True)
        if obj["revision"] != body.revision or obj["status"] == "archived":
            fail(409, "请刷新课程")
        current = one(
            db,
            "SELECT id FROM school_submissions WHERE source=:o AND state='pending'",
            o=obj["id"],
        )
        if current:
            return current
        data = outline(db, obj, user)
        svc.validate(db, {"role": "admin"}, data, True)
        sid = uid()
        insert(
            db,
            "school_submissions",
            id=sid,
            source=obj["id"],
            author=user["id"],
            snapshot=data.model_dump_json(),
            note=body.note,
            created=now(),
        )
        audit(db, user["id"], "school_submit", sid, obj["id"])
        return {"id": sid}


@router.get("/submissions")
def submissions(user=auth):
    role(user, "teacher", "admin")
    with transaction() as db:
        return rows(
            db,
            """SELECT s.id,s.source,s.created,s.note,s.state,s.revision,s.comment,s.result,
            json_extract(s.snapshot,'$.title') title,u.name author,c.name class_name
            FROM school_submissions s JOIN users u ON u.id=s.author
            JOIN course_offerings o ON s.source=o.id LEFT JOIN classes c ON c.id=o.class_id
            WHERE :admin OR s.author=:u ORDER BY (s.state='pending') DESC,s.created DESC""",
            admin=user["role"] == "admin",
            u=user["id"],
        )


def request_row(db, sid, user):
    role(user, "teacher", "admin")
    item = one(db, "SELECT * FROM school_submissions WHERE id=:i", i=sid)
    if not item or user["role"] == "teacher" and item["author"] != user["id"]:
        fail(404, "无此申请")
    return item


@router.get("/submissions/{sid}")
def inspect_submission(sid: str, user=auth):
    with transaction() as db:
        item = request_row(db, sid, user)
        item["snapshot"] = json.loads(item["snapshot"])
        return item


@router.post("/submissions/{sid}/review")
def review(sid: str, body: Decision, user=auth):
    with transaction() as db:
        item = request_row(db, sid, user)
        role(user, "teacher" if body.decision == "withdraw" else "admin")
        if item["state"] != "pending" or item["revision"] != body.revision:
            fail(409, "申请已处理")
        if body.decision == "return" and not body.comment.strip():
            fail(422, "请填写退回意见")
        target = None
        if body.decision == "approve":
            target = clone(
                db,
                user,
                svc.Draft.model_validate_json(item["snapshot"]),
                "approve",
                sid,
            )
            run(db, "UPDATE school_versions SET selectable=0 WHERE oid=:o", o=target)
        run(
            db,
            """UPDATE school_submissions SET state=:decision,revision=revision+1,
            reviewer=:u,comment=:comment,reviewed=:t,result=:target WHERE id=:i""",
            u=user["id"],
            t=now(),
            target=target,
            i=sid,
            **body.model_dump(),
        )
        audit(db, user["id"], "school_" + body.decision, sid, body.comment)
        return {"id": target, "state": body.decision}


@router.post("/{oid}/versions/{number}/adopt")
def adopt(oid: str, number: int, body: Adopt, user=auth):
    role(user, "teacher")
    with transaction() as db:
        obj = version(db, oid, user, body.revision)
        if number != obj["number"]:
            fail(409, "版本不一致")
        class_access(db, user, body.class_id, True)
        existing = one(
            db,
            "SELECT target id FROM school_adoptions WHERE source=:o AND class_id=:c",
            o=oid,
            c=body.class_id,
        )
        if existing:
            return existing
        data = outline(db, obj, user)
        svc.validate(db, {"role": "admin"}, data, True)
        data.mode = body.mode
        data.class_id = body.class_id
        target = clone(db, user, data, "adopt", oid)
        insert(
            db,
            "school_adoptions",
            target=target,
            source=oid,
            class_id=body.class_id,
            actor=user["id"],
            created=now(),
        )
        return {"id": target}


@router.get("/{oid}/statistics")
def statistics(oid: str, start: date | None = None, end: date | None = None, user=auth):
    role(user, "admin")
    if start and end and start > end:
        fail(422, "日期顺序有误")
    with transaction() as db:
        version(db, oid, user)
        args = dict(o=oid, a=str(start or date.min), b=str(end or date.max))
        counts = one(
            db,
            """WITH lessons AS (SELECT l.id,l.required FROM offering_lessons l
            JOIN offering_chapters c ON c.id=l.chapter_id WHERE c.offering_id=:o),
            activity AS (SELECT p.student_id FROM offering_progress p JOIN lessons l ON l.id=p.lesson_id
            WHERE substr(p.updated_at,1,10) BETWEEN :a AND :b UNION
            SELECT p.student_id FROM offering_video_progress p JOIN offering_lesson_videos v ON v.id=p.video_id
            JOIN lessons l ON l.id=v.lesson_id WHERE p.started AND substr(p.updated_at,1,10) BETWEEN :a AND :b)
            SELECT count(*) enrolled,count(a.student_id) started,
            count(CASE WHEN EXISTS(SELECT 1 FROM lessons WHERE required) AND NOT EXISTS(
                SELECT 1 FROM lessons l WHERE l.required AND NOT EXISTS(
                SELECT 1 FROM offering_progress p WHERE p.lesson_id=l.id AND p.student_id=e.student_id AND p.completed))
                THEN 1 END) completed
            FROM offering_enrollments e LEFT JOIN activity a ON a.student_id=e.student_id
            WHERE e.offering_id=:o AND e.active""",
            **args,
        )
        counts["adoptions"] = one(
            db,
            "SELECT count(*) n FROM school_adoptions WHERE source=:o AND substr(created,1,10) BETWEEN :a AND :b",
            **args,
        )["n"]
        counts["rate"] = (
            round(100 * counts["completed"] / counts["enrolled"], 1)
            if counts["enrolled"]
            else 0
        )
        counts.update(
            one(
                db,
                """WITH lessons AS (
            SELECT l.id FROM offering_lessons l JOIN offering_chapters c ON c.id=l.chapter_id
            WHERE c.offering_id=:o), roster AS (
            SELECT student_id FROM offering_enrollments WHERE offering_id=:o AND active=1)
            SELECT count(*) visits,count(finished_at) self_reports FROM extension_visits
            WHERE lesson_id IN (SELECT id FROM lessons) AND student_id IN (SELECT student_id FROM roster)""",
                o=oid,
            )
        )
        counts.update(
            one(
                db,
                """SELECT
            count(CASE WHEN p.completion_type='manual' THEN 1 END) manual,
            count(CASE WHEN p.completion_type='coverage' THEN 1 END) coverage
            FROM offering_video_progress p JOIN offering_lesson_videos v ON p.video_id=v.id
            JOIN offering_lessons l ON v.lesson_id=l.id JOIN offering_chapters c ON c.id=l.chapter_id
            JOIN offering_enrollments e ON e.offering_id=c.offering_id AND e.student_id=p.student_id
            WHERE c.offering_id=:o AND e.active""",
                o=oid,
            )
        )
        return counts


@router.post("/{oid}/export")
def export_summary(
    oid: str, start: date | None = None, end: date | None = None, user=auth
):
    result = statistics(oid, start, end, user)
    with transaction() as db:
        audit(db, user["id"], "school_export", oid, dump([str(start), str(end)]))
    return {"offering_id": oid, "start": start, "end": end, "summary": result}


@router.get("/{oid}/learning-report")
def school_report(oid: str, user=auth):
    """School governance can read aggregates across owners, never student rows."""
    from app.api.course_offerings import learning_report

    role(user, "admin")
    with transaction() as db:
        obj = version(db, oid, user)
        data = learning_report(db, obj, user)
        data["school"] = {k: obj[k] for k in ("subject", "number", "selectable", "reusable")}
        return data


@router.get("/reports/overview")
def overview(q: str = "", subject: str = "",
             status: Literal["", "open", "paused", "archived"] = "",
             sort: Literal["enrolled", "rate", "adoptions", "started"] = "enrolled",
             direction: Literal["asc", "desc"] = "desc", page: int = Query(1, ge=1),
             start: date | None = None, end: date | None = None, user=auth):
    role(user, "admin")
    if start and end and start > end:
        fail(422, "开始日期不能晚于结束日期")
    with transaction() as db:
        # One row per version. Group each student's required completions before joining.
        items = rows(db, """
        WITH courses AS (
          SELECT o.id,o.title,v.subject,v.number,v.selectable,v.reusable,o.status
          FROM course_offerings o JOIN school_versions v ON v.oid=o.id
          WHERE o.status=CASE WHEN :status='archived' THEN 'archived' ELSE 'published' END
          AND instr(lower(o.title),lower(:q)) AND instr(lower(v.subject),lower(:subject))
          AND (:status!='open' OR v.selectable) AND (:status!='paused' OR NOT v.selectable)
        ), lessons AS (
          SELECT l.id,l.required,c.offering_id oid FROM offering_lessons l
          JOIN offering_chapters c ON c.id=l.chapter_id JOIN courses o ON o.id=c.offering_id
        ), required AS (
          SELECT oid,count(*) n FROM lessons WHERE required GROUP BY oid
        ), progress AS (
          SELECT l.oid,p.student_id,sum(l.required*p.completed) n,
            max(substr(p.updated_at,1,10) BETWEEN :a AND :b) active
          FROM lessons l JOIN offering_progress p ON p.lesson_id=l.id GROUP BY l.oid,p.student_id
        ), watching AS (
          SELECT DISTINCT l.oid,p.student_id FROM lessons l
          JOIN offering_lesson_videos v ON v.lesson_id=l.id
          JOIN offering_video_progress p ON p.video_id=v.id
          WHERE p.started AND substr(p.updated_at,1,10) BETWEEN :a AND :b
        ), uses AS (
          SELECT source,count(*) n FROM school_adoptions
          WHERE substr(created,1,10) BETWEEN :a AND :b GROUP BY source
        )
        SELECT o.*,count(e.student_id) enrolled,coalesce(u.n,0) adoptions,
          count(CASE WHEN p.active OR w.student_id IS NOT NULL THEN 1 END) started,
          count(CASE WHEN r.n=p.n THEN 1 END) completed
        FROM courses o LEFT JOIN offering_enrollments e ON e.offering_id=o.id AND e.active
        LEFT JOIN required r ON r.oid=o.id LEFT JOIN uses u ON u.source=o.id
        LEFT JOIN progress p ON p.oid=o.id AND p.student_id=e.student_id
        LEFT JOIN watching w ON w.oid=o.id AND w.student_id=e.student_id
        GROUP BY o.id ORDER BY o.title,o.id
        """, q=q.strip(), subject=subject.strip(), status=status,
                     a=str(start or date.min), b=str(end or date.max))
    for item in items:
        item["rate"] = round(100 * item["completed"] / item["enrolled"], 1) if item["enrolled"] else None
    items.sort(key=lambda r: r[sort] if r[sort] is not None else (-1 if direction == "desc" else 101),
               reverse=direction == "desc")
    totals = {k: sum(row[k] for row in items) for k in ("enrolled", "completed", "adoptions")}
    return dict(items=items[(page-1)*20:page*20], total=len(items), totals=totals)
