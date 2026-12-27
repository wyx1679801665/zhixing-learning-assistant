"""Class courses and student self-enrolment."""

from typing import Literal
from app.services import course_video as video

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app.core.db import DATA, audit, insert, now, one, rows, run, transaction, uid
from app.core.security import current_user, fail, role
from app.services import course_offerings as svc

authenticated = Depends(current_user)
router = APIRouter(prefix="/course-offerings", tags=["课程学习"])


@router.get("/public/catalog")
def public_catalog(user=authenticated):
    role(user, "admin", "teacher")
    return svc.PUBLIC


@router.get("/catalog")
def catalog(course_id: str | None = None, user=authenticated):
    role(user, "teacher", "admin")
    with transaction() as db:
        if course_id:
            return rows(
                db,
                """SELECT s.id,s.name FROM curriculum_course_skills cs
                JOIN curriculum_catalog_skills s ON s.id=cs.skill_id
                WHERE cs.course_id=:c ORDER BY s.name""",
                c=course_id,
            )
        return rows(db, "SELECT id,name,status FROM curriculum_catalog_courses ORDER BY name")


@router.get("")
def listing(
    view: Literal["mine", "discover", "manage"],
    subject: str = "",
    q: str = "",
    class_id: str = "",
    mode: Literal["", "school_optional", "class_required", "class_optional"] = "",
    completion: Literal["", "ongoing", "completed"] = "",
    page: int = Query(1, ge=1),
    user=authenticated,
):
    if view == "manage":
        role(user, "teacher", "admin")
    else:
        role(user, "student")
    where = svc.visible(user)
    if class_id:
        where += " AND o.class_id=:c"
    if mode:
        where += " AND o.mode=:m"
    if view == "discover":
        where += " AND o.status='published' AND o.mode!='class_required' AND NOT EXISTS(SELECT 1 FROM school_versions WHERE oid=o.id AND selectable=0)"
    if view == "mine":
        where += """ AND (o.mode='class_required' OR EXISTS(SELECT 1 FROM offering_enrollments e
            WHERE e.offering_id=o.id AND e.student_id=:u AND e.active=1))"""
        if completion:
            missing = """EXISTS(SELECT 1 FROM offering_chapters ch
                JOIN offering_lessons l ON l.chapter_id=ch.id
                LEFT JOIN offering_progress p ON p.lesson_id=l.id AND p.student_id=:u
                WHERE ch.offering_id=o.id AND l.required=1 AND coalesce(p.completed,0)=0)"""
            where += (" AND NOT " if completion == "completed" else " AND ") + missing
    with transaction() as db:
        query = svc.BASE + " WHERE " + where + " AND instr(lower(o.title),lower(:q))>0"
        args = {"u": user["id"], "c": class_id, "q": q.strip(), "m": mode}
        if subject:
            query += " AND EXISTS (SELECT 1 FROM school_versions v WHERE v.oid=o.id AND v.subject=:subject)"
            args['subject'] = subject
        total = one(db, "SELECT count(*) n FROM (" + query + ")", **args)["n"]
        order = "o.updated_at DESC,o.id"
        if view == "mine":
            order = (
                """(o.status='published') DESC,(SELECT max(p.updated_at) FROM offering_progress p
                JOIN offering_lessons l ON l.id=p.lesson_id JOIN offering_chapters ch ON ch.id=l.chapter_id
                WHERE ch.offering_id=o.id AND p.student_id=:u) DESC,"""
                + order
            )
        items = rows(
            db,
            query + " ORDER BY " + order + " LIMIT 20 OFFSET :offset",
            offset=(page - 1) * 20,
            **args,
        )
        return {"items": [svc.summary(db, o, user) for o in items], "total": total, "page": page}


def check(obj, revision, status):
    if obj["revision"] != revision or obj["status"] != status:
        fail(409, "课程状态或版本已变更，请重新打开")


def save(body, user, oid=None):
    with transaction() as db:
        if oid is not None:
            check(svc.get(db, user, oid, True), body.revision, "draft")
        svc.validate(db, user, body)
        values = body.model_dump(exclude={"id", "revision", "chapters"})
        if oid is None:
            oid = uid()
            insert(db, "course_offerings", id=oid, owner_id=user["id"], updated_at=now(), **values)
        else:
            run(
                db,
                """UPDATE course_offerings SET title=:title,description=:description,
                prerequisites=:prerequisites,course_id=:course_id,class_id=:class_id,mode=:mode,
                revision=revision+1,updated_at=:t WHERE id=:o""",
                o=oid,
                t=now(),
                **values,
            )
        svc.replace_outline(db, oid, body)
        audit(db, user["id"], "offering_saved", oid)
        return svc.detail(db, svc.get(db, user, oid), user)


@router.post("", status_code=201)
def create(body: svc.Draft, user=authenticated):
    return save(body, user)


@router.put("/{oid}")
def update(oid: str, body: svc.Draft, user=authenticated):
    return save(body, user, oid)


@router.get("/{oid}")
def detail(oid: str, user=authenticated):
    with transaction() as db:
        return svc.detail(db, svc.get(db, user, oid), user)


def transition(oid, user, revision, publish):
    with transaction() as db:
        obj = svc.get(db, user, oid, True)
        check(obj, revision, "draft" if publish else "published")
        if publish:
            svc.validate(db, user, svc.Draft.model_validate(svc.detail(db, obj, user)), True)
        if publish and not obj["class_id"]:
            from app.api.school import supersede
            supersede(db, obj, user)
        status = "published" if publish else "archived"
        run(
            db,
            "UPDATE course_offerings SET status=:s,revision=revision+1,updated_at=:t WHERE id=:o",
            s=status,
            t=now(),
            o=oid,
        )
        audit(db, user["id"], "offering_" + status, oid)
        return svc.detail(db, svc.get(db, user, oid), user)


@router.post("/{oid}/publish")
def publish(oid: str, body: svc.Revision, user=authenticated):
    return transition(oid, user, body.revision, True)


@router.post("/{oid}/archive")
def archive(oid: str, body: svc.Revision, user=authenticated):
    return transition(oid, user, body.revision, False)


def enroll(oid, user, active):
    role(user, "student")
    with transaction() as db:
        obj = svc.get(db, user, oid)
        if active and one(db, "SELECT 1 FROM school_versions WHERE oid=:o AND selectable=0", o=oid):
            fail(409, "该课程已停招")
        if obj["mode"] == "class_required":
            fail(403, "班级必修由班级名单管理")
        if obj["status"] != "published":
            fail(409, "已归档")
        run(
            db,
            """INSERT INTO offering_enrollments VALUES(:o,:s,:a)
            ON CONFLICT(offering_id,student_id) DO UPDATE SET active=excluded.active""",
            o=oid,
            s=user["id"],
            a=active,
        )
        return {"enrolled": active}


@router.put("/{oid}/enrollment")
def join(oid: str, user=authenticated):
    return enroll(oid, user, True)


@router.delete("/{oid}/enrollment")
def leave(oid: str, user=authenticated):
    return enroll(oid, user, False)


def lesson_access(db, user, oid, lid):
    obj = svc.get(db, user, oid)
    if user["role"] == "student" and (
        obj["status"] != "published" or not svc.enrolled(db, obj, user["id"])
    ):
        fail(403, "请先加入在开课程")
    if not one(db, "SELECT l.id" + svc.LESSONS + " AND l.id=:l", o=oid, l=lid):
        fail(404, "课程中没有此课时")
    return obj


@router.get("/{oid}/lessons/{lid}/assets/{vid}")
def asset(oid: str, lid: str, vid: str, read: bool = False, user=authenticated):
    with transaction() as db:
        obj = lesson_access(db, user, oid, lid)
        ref = one(
            db,
            "SELECT resource_id FROM offering_lesson_resources WHERE lesson_id=:l AND version_id=:v",
            l=lid,
            v=vid,
        )
        r = ref and svc.material(db, obj, ref["resource_id"], vid)
        if not r:
            fail(404, "资料已不可用")
        if read:
            if r["kind"] != "text":
                fail(422, "仅讲义支持正文阅读")
            return one(db, "SELECT body FROM resource_versions WHERE id=:v", v=vid)
        if r["filename"].lower().endswith(".vtt"):
            r["mime"] = "text/vtt"
        inline = r["mime"] in (
            "video/mp4",
            "video/webm",
            "video/quicktime",
            "application/pdf",
            "text/vtt",
        )
        return FileResponse(
            DATA / "files" / r["storage_key"],
            media_type=r["mime"],
            filename=r["filename"],
            content_disposition_type="inline" if inline else "attachment",
        )


@router.put("/{oid}/lessons/{lid}/progress")
def progress(oid: str, lid: str, body: svc.Progress, user=authenticated):
    role(user, "student")
    with transaction() as db:
        obj = lesson_access(db, user, oid, lid)
        refs = rows(
            db,
            """SELECT x.* FROM offering_lesson_resources x JOIN resources r ON x.resource_id=r.id
            WHERE x.lesson_id=:l AND (x.position=0 OR r.kind in ('video','text')) ORDER BY x.position""",
            l=lid,
        )
        live = any(svc.material(db, obj, r["resource_id"], r["version_id"]) for r in refs)
        if not live and not any(v["source_type"] != "local" for v in video.items(db, lid)):
            fail(409, "主资料不可用，请联系教师")
        s = user["id"]
        old = (
            one(
                db,
                "SELECT * FROM offering_progress WHERE lesson_id=:l AND student_id=:s",
                l=lid,
                s=s,
            )
            or {}
        )
        if old.get("revision", 0) != body.revision:
            fail(409, "进度已在其他页面更新，请重新进入课程")
        values = {
            "lesson_id": lid,
            "student_id": s,
            "revision": body.revision + 1,
            "updated_at": now(),
            "completed": body.completed or bool(old.get("completed")),
            "position_seconds": old.get("position_seconds", 0)
            if body.position_seconds is None
            else body.position_seconds,
        }
        run(
            db,
            """INSERT INTO offering_progress VALUES(:lesson_id,:student_id,:position_seconds,:completed,:updated_at,:revision)
            ON CONFLICT(lesson_id,student_id) DO UPDATE SET position_seconds=:position_seconds,
            completed=:completed,updated_at=:updated_at,revision=:revision""",
            **values,
        )
        summary = svc.summary(db, obj, user)
        return dict(
            **values,
            required_count=summary["required_count"],
            completed_required_count=summary["completed_required_count"],
        )


@router.get("/{oid}/report")
def report(oid: str, lesson_id: str = "", page: int = Query(1, ge=1), user=authenticated,
           q: str = "", state: Literal["", "done", "learning", "idle", "pending"] = "",
           sort: Literal["", "asc", "desc"] = "", student_id: str = ""):
    role(user, "teacher", "admin")
    with transaction() as db:
        obj = svc.get(db, user, oid)
        return learning_report(db, obj, user, lesson_id, page, q, state, sort, student_id)


def learning_report(db, obj, user, lesson_id="", page=1, q="", state="", sort="", student_id=""):
    oid = obj["id"]
    if obj["status"] == "draft":
        fail(409, "草稿暂无学情")
    if student_id:
        role(user, "teacher")
    roster = """SELECT u.id,u.name,u.username FROM users u WHERE u.role='student' AND u.status='active'"""
    if obj["class_id"]:
        roster += " AND EXISTS(SELECT 1 FROM memberships m WHERE m.class_id=:c AND m.user_id=u.id AND m.status='active')"
    if obj["mode"] != "class_required":
        roster += " AND EXISTS(SELECT 1 FROM offering_enrollments e WHERE e.offering_id=:o AND e.student_id=u.id AND e.active=1)"
    args = {"o": oid, "c": obj["class_id"]}
    students = rows(db, roster + " ORDER BY u.name,u.id", **args)
    lessons = rows(
        db,
        "SELECT l.id,l.title,l.required,c.title chapter"
        + svc.LESSONS
        + " ORDER BY c.position,l.position",
        o=oid,
    )
    if lesson_id and not any(l["id"] == lesson_id for l in lessons):
        fail(404, "课时不存在")
    done = {s["id"]: set() for s in students}
    started = set()
    for p in rows(
        db,
        """SELECT p.* FROM offering_progress p JOIN offering_lessons l ON l.id=p.lesson_id
            JOIN offering_chapters c ON c.id=l.chapter_id WHERE c.offering_id=:o""",
        o=oid,
    ):
        if p["student_id"] in done:
            started.add(p["student_id"])
            if p["completed"]:
                done[p["student_id"]].add(p["lesson_id"])
    required = {l["id"] for l in lessons if l["required"]}
    for l in lessons:
        l["required"] = bool(l["required"])
        l["completed_count"] = sum(l["id"] in ids for ids in done.values())
    for s in students:
        s.update(
            started=s["id"] in started, completed_required_count=len(required & done[s["id"]])
        )
    filtered = []
    if user["role"] == "teacher":
        term = q.strip().casefold()
        for student in students:
            sid = student["id"]
            if student_id:
                if sid == student_id:
                    return {"student": student, "completed": sorted(done[sid])}
                continue
            status = ("done" if required <= done[sid] else
                      "learning" if student["started"] else "idle")
            if lesson_id in done[sid] or (state and status != state and
                    not (state == "pending" and status != "done")):
                continue
            if term in student["name"].casefold() or term in student["username"].casefold():
                filtered.append(student)
        if student_id:
            fail(404, "学生不在当前课程名单中")
        if sort:
            filtered.sort(key=lambda s: s["completed_required_count"], reverse=sort == "desc")
    return {
        "report_version": 2,
        "videos": video.stats(db, args, roster),
        "learner_count": len(students),
        "not_started_count": len(students) - len(started),
        "required_count": len(required),
        "completed_count": sum(required <= ids for ids in done.values()),
        "lessons": lessons,
        "students": filtered[(page - 1) * 20 : page * 20],
        "total": len(filtered),
        "page": page,
    }


@router.get("/{oid}/lessons/{lid}/study-guide")
def study_guide(oid: str, lid: str, user=authenticated):
    from app.services.offering_guide import guide

    role(user, "student")
    with transaction() as db:
        offering = lesson_access(db, user, oid, lid)
        return guide(db, offering, lid, user["id"])


@router.put("/{oid}/lessons/{lid}/extensions/{key}")
def visit(oid: str, lid: str, key: str, state: Literal["visited", "finished"], user=authenticated):
    role(user, "student")
    with transaction() as db:
        lesson_access(db, user, oid, lid)
        if key not in svc.PUBLIC or not one(
            db, "SELECT 1 FROM lesson_extensions WHERE lesson_id=:l AND link_key=:k", l=lid, k=key
        ):
            fail(404, "拓展资料不存在")
        args = {"l": lid, "k": key, "s": user["id"]}
        if state == "visited":
            run(
                db,
                """INSERT INTO extension_visits(lesson_id,link_key,student_id,visited_at)
                VALUES(:l,:k,:s,:t) ON CONFLICT DO NOTHING""",
                **args,
                t=now(),
            )
        else:
            if not run(
                db,
                """UPDATE extension_visits SET finished_at=coalesce(finished_at,:t)
                WHERE lesson_id=:l AND link_key=:k AND student_id=:s""",
                **args,
                t=now(),
            ).rowcount:
                fail(409, "请先访问公开课程")
        return one(
            db,
            "SELECT visited_at,finished_at FROM extension_visits WHERE lesson_id=:l AND link_key=:k AND student_id=:s",
            **args,
        )


@router.post("/video-preview")
def video_preview(body: video.Video, user=authenticated):
    role(user, "teacher", "admin")
    return video.preview(body)


tracks = "/{oid}/lessons/{lid}/videos"


@router.get(tracks)
def videos(oid: str, lid: str, user=authenticated):
    with transaction() as db:
        lesson_access(db, user, oid, lid)
        return video.items(db, lid, user["id"] if user["role"] == "student" else None)


@router.put(tracks)
def configure(oid: str, lid: str, revision: int, body: list[video.Video], user=authenticated):
    with transaction() as db:
        obj = svc.get(db, user, oid, True)
        check(obj, revision, "draft")
        draft = svc.Draft.model_validate(svc.detail(db, obj, user))
        lesson = next((l for c in draft.chapters for l in c.lessons if l.id == lid), None)
        if not lesson:
            fail(404, "找不到课时")
        lesson.videos = body
        svc.validate(db, user, draft)
        run(db, "DELETE FROM offering_lesson_videos WHERE lesson_id=:l", l=lid)
        video.store(db, lid, lesson.videos)
        run(
            db,
            "UPDATE course_offerings SET revision=revision+1,updated_at=:t WHERE id=:o",
            t=now(),
            o=oid,
        )
        audit(db, user["id"], "course_video_updated", lid)
        return {"revision": revision + 1, "videos": video.items(db, lid)}


@router.get(tracks + "/{vid}/progress")
def read_checkpoint(oid: str, lid: str, vid: str, user=authenticated):
    role(user, "student")
    with transaction() as db:
        lesson_access(db, user, oid, lid)
        if not one(
            db, "SELECT 1 FROM offering_lesson_videos WHERE id=:v AND lesson_id=:l", v=vid, l=lid
        ):
            fail(404, "找不到视频")
        return video.progress(db, vid, user["id"])


@router.put(tracks + "/{vid}/progress")
def update_checkpoint(oid: str, lid: str, vid: str, body: video.Checkpoint, user=authenticated):
    role(user, "student")
    with transaction() as db:
        obj = lesson_access(db, user, oid, lid)
        item = next((v for v in video.items(db, lid) if v["id"] == vid), None)
        if not item:
            fail(404, "找不到视频")
        if item["source_type"] == "local":
            ref = one(
                db,
                "SELECT resource_id FROM offering_lesson_resources WHERE lesson_id=:l AND version_id=:v",
                l=lid,
                v=item["version_id"],
            )
            if not ref or not svc.material(db, obj, ref["resource_id"], item["version_id"]):
                fail(404, "视频已撤回")
        return video.checkpoint(db, vid, user["id"], item, body)


@router.get("/{oid}/video-report")
def video_report(oid: str, user=authenticated):
    return report(oid, "", 1, user)["videos"]
