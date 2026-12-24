"""Seed curated offerings into an existing Zhixing instance, without touching existing learners."""

import argparse, json, sqlite3, sys
from pathlib import Path
from datetime import datetime
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.db import DATA, transaction, one, rows, run, insert, now, audit
from app.services import course_offerings as svc
from app.cli import migrate

CLASS = "public-demo-v1-class"
PREFIX = "public-demo-v1-"
CONFIG = json.loads(Path(svc.__file__).with_name("public_courses.json").read_text(encoding="utf8"))
MARK = "【公开课试验 v1】"


def backup():
    target = DATA / "upgrade-backups" / ("public-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    target.mkdir(parents=True)
    with (
        closing(sqlite3.connect(DATA / "zhixing.db")) as src,
        closing(sqlite3.connect(target / "zhixing.db")) as dst,
    ):
        src.backup(dst)
        assert dst.execute("pragma integrity_check").fetchone() == ("ok",)
    print("备份", target)


def outline(db, base, lessons):
    catalog = rows(db, "SELECT id FROM curriculum_catalog_courses WHERE name=:n", n=base)
    if len(catalog) != 1:
        raise ValueError("基础课程缺失或重名 " + base)
    cid = catalog[0]["id"]
    chapters = {}
    for chapter, title, skill, links, *extra in lessons:
        extra = any(extra)
        result = one(
            db,
            """SELECT m.skill_id,m.resource_id,m.resource_version_id version_id
            FROM learning_material_links m JOIN curriculum_catalog_skills s ON s.id=m.skill_id
            JOIN resources r ON r.id=m.resource_id JOIN resource_versions v ON v.id=r.current_version
            WHERE m.course_id=:c AND s.name=:s AND v.id=m.resource_version_id AND r.scope='school'
            AND r.status='published' AND v.parse_status='ready' AND v.index_status='indexed'
            ORDER BY m.resource_id DESC LIMIT 1""",
            c=cid,
            s=skill,
        )
        if not result:
            raise ValueError("缺少讲义 " + skill)
        sid = result.pop("skill_id")
        chapters.setdefault(chapter, []).append(
            dict(
                title=title,
                required=not extra,
                skill_ids=[] if extra else [sid],
                resources=[result],
                extensions=links.split(),
            )
        )
    return cid, [dict(title=c, lessons=l) for c, l in chapters.items()]


def execute(db, action, teacher, admin):
    def account(username, role):
        u = one(
            db,
            "SELECT id,role FROM users WHERE username=:u AND role=:r AND status='active'",
            u=username,
            r=role,
        )
        if not u:
            raise ValueError("请指定有效账号 " + username)
        return u

    t = account(teacher, "teacher")
    a = account(admin, "admin")
    group = one(db, "SELECT * FROM classes WHERE id=:i", i=CLASS)
    if group and (group["owner_id"] != t["id"] or group["description"] != MARK):
        raise ValueError("演示班级已变化，请人工核对")
    if not group and action == "import":
        insert(
            db, "classes", id=CLASS, owner_id=t["id"], name="知行 · 公开课体验班", description=MARK
        )
        audit(db, t["id"], "demo_class_created", CLASS)
    for slug, name, mode, base, lessons in CONFIG["courses"]:
        oid = PREFIX + slug
        owner = a if mode == "school_optional" else t
        old = one(db, "SELECT * FROM course_offerings WHERE id=:o", o=oid)
        if old and (
            old["owner_id"] != owner["id"]
            or old["title"] != name
            or not old["description"].startswith(MARK)
        ):
            raise ValueError("检测到人工变更 " + oid)
        if action == "remove":
            if old:
                if one(db, "SELECT 1 FROM offering_enrollments WHERE offering_id=:o", o=oid) or one(
                    db,
                    "SELECT 1 FROM offering_lessons l JOIN offering_chapters c ON c.id=l.chapter_id WHERE c.offering_id=:o AND (EXISTS(SELECT 1 FROM offering_progress WHERE lesson_id=l.id) OR EXISTS(SELECT 1 FROM extension_visits WHERE lesson_id=l.id) OR EXISTS(SELECT 1 FROM offering_lesson_videos v JOIN offering_video_progress p ON v.id=p.video_id WHERE v.lesson_id=l.id))",
                    o=oid,
                ):
                    raise ValueError("已有学习记录，请通过页面归档，未删除任何课程")
                run(db, "DELETE FROM course_offerings WHERE id=:o", o=oid)
                audit(db, owner["id"], "demo_removed", oid)
            continue
        if not old:
            if action != "import":
                raise ValueError("尚未导入 " + name)
            cid, chapters = outline(db, base, lessons)
            description = {
                "ds": "从复杂度到排序，配合中文图解和公开课。原导学资料标注待审核，仅用于试学。",
                "py": "前两节使用内置函数讲义，后三节为外站选学，站内提供内置函数参考。",
                "review": "复习六个专题，原导学资料标注待审核，仅用于试学。",
                "rag": "从提示词、向量检索到查询重写，结合 Microsoft Learn 自学。",
            }[slug]
            body = svc.Draft(
                title=name,
                course_id=cid,
                class_id=None if owner == a else CLASS,
                mode=mode,
                description=MARK + description,
                chapters=chapters,
            )
            svc.validate(db, owner, body, True)
            insert(
                db,
                "course_offerings",
                id=oid,
                owner_id=owner["id"],
                status="published",
                updated_at=now(),
                **body.model_dump(exclude={"id", "revision", "chapters"}),
            )
            svc.replace_outline(db, oid, body)
            audit(db, owner["id"], "demo_published", oid)
        actual = svc.detail(db, svc.get(db, owner, oid), owner)
        items = [l for ch in actual["chapters"] for l in ch["lessons"]]
        if actual["status"] != "published" or [(l["title"], l["extensions"]) for l in items] != [
            (x[1], x[3].split()) for x in lessons
        ]:
            raise ValueError("课程已变化，不覆盖 " + name)
        svc.validate(db, owner, svc.Draft.model_validate(actual), True)
        print(name, len(items), "课时", sum(len(l["extensions"]) for l in items), "拓展项")
    if action == "remove" and group:
        run(
            db,
            """DELETE FROM classes WHERE id=:i AND NOT EXISTS(SELECT 1 FROM memberships WHERE class_id=:i)
            AND NOT EXISTS(SELECT 1 FROM invites WHERE class_id=:i) AND NOT EXISTS(SELECT 1 FROM course_offerings WHERE class_id=:i)""",
            i=CLASS,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["import", "verify", "remove"])
    parser.add_argument("--teacher", default="teacher")
    parser.add_argument("--admin", default="admin")
    args = parser.parse_args()
    if not (DATA / "zhixing.db").is_file():
        raise SystemExit("找不到数据库")
    with transaction() as db:
        rev = one(db, "SELECT version_num FROM alembic_version")["version_num"]
    if rev not in ("0050_offerings", "0051_public_study", "0052_course_video", "0053_unified", "0054_school"):
        raise SystemExit("请核对迁移版本")
    if args.action != "verify":
        backup()
    if args.action == "import" and rev != "0054_school":
        migrate()
    with transaction() as db:
        execute(db, args.action, args.teacher, args.admin)
    print("完成", args.action)
