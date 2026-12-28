"""Access, ordered outline persistence and reporting for teaching instances."""

import json
from app.services import course_video as video
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool

from app.core.db import DATA, dump, insert, one, rows, run, uid
from app.core.security import class_access, fail, role


PUBLIC = json.loads(Path(__file__).with_name("public_courses.json").read_text(encoding="utf8"))[
    "links"
]


class Revision(BaseModel):
    revision: int = Field(ge=1)


class Progress(BaseModel):
    revision: int = Field(ge=0)
    position_seconds: float | None = Field(default=None, ge=0, le=604800)
    completed: StrictBool = False


class Ref(BaseModel):
    resource_id: str
    version_id: str


class Node(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    id: str | None = None
    title: str = Field(min_length=1, max_length=150)


class Lesson(Node):
    videos: list[video.Video] = Field(default_factory=list, max_length=20)
    extensions: list[str] = Field(default_factory=list, max_length=10)
    required: StrictBool = True
    skill_ids: list[str] = Field(default_factory=list, max_length=50)
    resources: list[Ref] = Field(default_factory=list, max_length=20)


class Chapter(Node):
    lessons: list[Lesson] = Field(default_factory=list, max_length=100)


class Draft(Node):
    revision: int | None = None
    course_id: str | None = None
    class_id: str | None = None
    mode: Literal["class_required", "class_optional", "school_optional"]
    description: str = Field(default="", max_length=3000)
    prerequisites: str = Field(default="", max_length=500)
    chapters: list[Chapter] = Field(default_factory=list, max_length=50)


BASE = """SELECT o.*,u.name teacher_name,c.name class_name,c.status class_status,
          b.name course_name FROM course_offerings o JOIN users u ON u.id=o.owner_id
          LEFT JOIN curriculum_catalog_courses b ON b.id=o.course_id
          LEFT JOIN classes c ON c.id=o.class_id"""
LESSONS = """ FROM offering_chapters c JOIN offering_lessons l ON l.chapter_id=c.id
              WHERE c.offering_id=:o"""


def visible(user):
    if user["role"] == "student":
        return """o.status!='draft' AND ((o.class_id IS NULL AND (EXISTS(SELECT 1 FROM school_versions sv WHERE sv.oid=o.id AND sv.selectable=1)
            OR EXISTS(SELECT 1 FROM offering_enrollments se WHERE se.offering_id=o.id AND se.student_id=:u AND se.active=1))) OR (c.status='active' AND EXISTS
            (SELECT 1 FROM memberships m WHERE m.class_id=c.id AND m.user_id=:u AND m.status='active')))"""
    role(user, "teacher", "admin")
    return "o.owner_id=:u AND " + (
        "c.owner_id=:u" if user["role"] == "teacher" else "o.class_id IS NULL"
    )


def get(db, user, oid, write=False):
    obj = one(db, BASE + " WHERE o.id=:o AND " + visible(user), o=oid, u=user["id"])
    if not obj:
        fail(404, "课程不存在或不可见")
    if write:
        role(user, "teacher", "admin")
        if obj["class_id"]:
            class_access(db, user, obj["class_id"], True)
    return obj


def enrolled(db, obj, student):
    return obj["mode"] == "class_required" or bool(
        one(
            db,
            "SELECT 1 FROM offering_enrollments WHERE offering_id=:o AND student_id=:s AND active=1",
            o=obj["id"],
            s=student,
        )
    )


def summary(db, obj, user):
    student = user["role"] == "student"
    obj["enrolled"] = student and enrolled(db, obj, user["id"])
    obj.update(
        one(
            db,
            """SELECT count(*) lesson_count,coalesce(sum(l.required),0) required_count,
        coalesce(sum(l.required*p.completed),0) completed_required_count,max(p.updated_at) last_at
        FROM offering_chapters c JOIN offering_lessons l ON l.chapter_id=c.id
        LEFT JOIN offering_progress p ON p.lesson_id=l.id AND p.student_id=:s
        WHERE c.offering_id=:o""",
            o=obj["id"],
            s=user["id"],
        )
    )
    obj.update(
        one(
            db,
            """SELECT count(*) video_count,coalesce(sum(json_extract(v.config,'$.duration_seconds')),0) video_seconds,
    count(nullif(json_extract(v.config,'$.duration_seconds'),0)) timed_count,
    sum(case when json_extract(v.config,'$.source_type')='external' then 1 else 0 end) external_count
    FROM offering_lesson_videos v JOIN offering_lessons l ON v.lesson_id=l.id
    JOIN offering_chapters c ON c.id=l.chapter_id WHERE c.offering_id=:o""",
            o=obj["id"],
        )
    )
    obj["last_lesson_id"] = None
    if obj["last_at"]:
        last = one(
            db,
            "SELECT l.id,l.title,p.position_seconds FROM offering_progress p JOIN offering_lessons l ON l.id=p.lesson_id JOIN offering_chapters c ON c.id=l.chapter_id WHERE c.offering_id=:o AND p.student_id=:s ORDER BY p.updated_at DESC LIMIT 1",
            o=obj["id"],
            s=user["id"],
        )
        obj.update(
            last_lesson_id=last["id"],
            last_title=last["title"],
            last_seconds=last["position_seconds"],
        )
    return obj


def material(db, obj, rid, vid):
    r = one(
        db,
        """SELECT r.title,r.kind,v.filename,v.mime,v.storage_key,v.parse_status
        FROM resources r JOIN resource_versions v ON v.id=r.current_version AND v.resource_id=r.id
        WHERE r.id=:r AND v.id=:v AND r.status='published'
        AND (r.scope='school' OR (r.scope='class' AND r.class_id=:c))""",
        r=rid,
        v=vid,
        c=obj["class_id"],
    )
    if not r or not r["storage_key"] or not (DATA / "files" / r["storage_key"]).is_file():
        return None
    return r


def detail(db, obj, user):
    summary(db, obj, user)
    student = user["role"] == "student"
    obj["chapters"] = []
    if student and obj["status"] == "archived":
        return obj
    for ch in rows(
        db,
        "SELECT id,title FROM offering_chapters WHERE offering_id=:o ORDER BY position",
        o=obj["id"],
    ):
        obj["chapters"].append(ch)
        ch["lessons"] = rows(
            db,
            "SELECT id,title,required,skill_ids FROM offering_lessons WHERE chapter_id=:c ORDER BY position",
            c=ch["id"],
        )
        for lesson in ch["lessons"]:
            lesson["required"] = bool(lesson["required"])
            lesson["skill_ids"] = json.loads(lesson["skill_ids"])
            lesson["resources"] = []
            if student and not obj["enrolled"]:
                continue
            lid = lesson["id"]
            lesson["videos"] = video.items(db, lid, user["id"] if student else None)
            refs = rows(
                db,
                """SELECT x.link_key,v.visited_at,v.finished_at
                FROM lesson_extensions x LEFT JOIN extension_visits v
                ON v.lesson_id=x.lesson_id AND v.link_key=x.link_key AND v.student_id=:s
                WHERE x.lesson_id=:l ORDER BY x.position""",
                l=lid,
                s=user["id"],
            )
            lesson["extensions"] = [r["link_key"] for r in refs]
            lesson["public_links"] = [
                {**PUBLIC[r["link_key"]], **r} for r in refs if r["link_key"] in PUBLIC
            ]
            if student:
                lesson["progress"] = one(
                    db,
                    "SELECT revision,position_seconds,completed FROM offering_progress WHERE student_id=:s AND lesson_id=:l",
                    s=user["id"],
                    l=lid,
                )
                if lesson["progress"]:
                    lesson["progress"]["completed"] = bool(lesson["progress"]["completed"])
            for ref in rows(
                db,
                "SELECT resource_id,version_id FROM offering_lesson_resources WHERE lesson_id=:l ORDER BY position",
                l=lid,
            ):
                r = material(db, obj, ref["resource_id"], ref["version_id"])
                if r:
                    ref.update(title=r["title"], kind=r["kind"], mime=r["mime"])
                else:
                    ref.update(title="资料已撤回、换版或不可用", unavailable=True)
                lesson["resources"].append(ref)
    from app.services.lesson_companion import attach
    attach(db,obj)
    return obj


def validate(db, user, body, publishing=False):
    if body.mode == "school_optional":
        role(user, "admin")
        if body.class_id is not None:
            fail(422, "校级课不能绑定班级")
    else:
        role(user, "teacher")
        if not body.class_id:
            fail(422, "请选择班级")
        class_access(db, user, body.class_id, True)
    if body.course_id is not None and not one(
        db, "SELECT 1 FROM curriculum_catalog_courses WHERE id=:c", c=body.course_id
    ):
        fail(422, "基础课程不存在")
    if sum(len(c.lessons) for c in body.chapters) > 300:
        fail(422, "单门课最多 300 课时")
    if publishing and not any(l.required for c in body.chapters for l in c.lessons):
        fail(422, "至少需要一个必学课时")
    for ch in body.chapters:
        if publishing and not ch.lessons:
            fail(422, ch.title + " 缺少课时")
        for lesson in ch.lessons:
            if (
                len(set(lesson.extensions)) != len(lesson.extensions)
                or not set(lesson.extensions) <= PUBLIC.keys()
            ):
                fail(422, "请使用不重复的公开课程目录项")
            if publishing and not lesson.resources and not lesson.videos:
                fail(422, lesson.title + " 缺少主资料")
            if len({r.resource_id for r in lesson.resources}) != len(lesson.resources):
                fail(422, "同一课时不能重复绑定资料")
            for sid in lesson.skill_ids:
                if not one(
                    db,
                    "SELECT 1 FROM curriculum_course_skills WHERE course_id=:c AND skill_id=:s",
                    c=body.course_id,
                    s=sid,
                ):
                    fail(422, "知识点不属于当前基础课程")
            local = {}
            captions = set()
            for i, ref in enumerate(lesson.resources):
                r = material(db, {"class_id": body.class_id}, ref.resource_id, ref.version_id)
                if not r:
                    fail(422, lesson.title + " 的资料不可用，请检查班级、发布状态和版本")
                if r["filename"].lower().endswith(".vtt"):
                    captions.add(ref.version_id)
                if r["kind"] == "video":
                    local[ref.version_id] = r["title"]
                if i == 0 and not (
                    r["kind"] == "video" or (r["kind"] == "text" and r["parse_status"] == "ready")
                ):
                    fail(422, "主资料须为视频或已解析的讲义")
            video.validate(lesson, local, captions)


def replace_outline(db, oid, body):
    chapters = {
        x["id"] for x in rows(db, "SELECT id FROM offering_chapters WHERE offering_id=:o", o=oid)
    }
    lessons = {x["id"] for x in rows(db, "SELECT l.id" + LESSONS, o=oid)}

    def node_id(node, allowed):
        if node.id is None:
            return uid()
        if node.id not in allowed:
            fail(422, "章节或课时重复，或不属于此课程")
        allowed.remove(node.id)
        return node.id

    # Only drafts are replaced. Published outlines are immutable.
    run(db, "DELETE FROM offering_chapters WHERE offering_id=:o", o=oid)
    for i, ch in enumerate(body.chapters):
        cid = node_id(ch, chapters)
        insert(db, "offering_chapters", id=cid, offering_id=oid, title=ch.title, position=i)
        for j, l in enumerate(ch.lessons):
            lid = node_id(l, lessons)
            insert(
                db,
                "offering_lessons",
                id=lid,
                chapter_id=cid,
                title=l.title,
                position=j,
                required=l.required,
                skill_ids=dump(l.skill_ids),
            )
            video.store(db, lid, l.videos)
            for k, key in enumerate(l.extensions):
                insert(db, "lesson_extensions", lesson_id=lid, link_key=key, position=k)
            for k, r in enumerate(l.resources):
                insert(db, "offering_lesson_resources", lesson_id=lid, position=k, **r.model_dump())
