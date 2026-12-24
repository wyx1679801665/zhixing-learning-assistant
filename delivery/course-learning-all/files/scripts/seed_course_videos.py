"""Attach only reviewed player URLs to the four published demo offerings."""

from demo_courses import CONFIG, PREFIX, MARK, transaction, rows, one, run, audit, backup, now
from app.services import course_video as video
from pathlib import Path
import argparse, json


def seed(db, action):
    data = json.loads(Path(__file__).with_name("course_videos.json").read_text(encoding="utf8"))
    for slug, title, mode, base, lessons in CONFIG["courses"]:
        oid = PREFIX + slug
        obj = one(db, "SELECT * FROM course_offerings WHERE id=:o", o=oid)
        if (
            not obj
            or obj["title"] != title
            or not obj["description"].startswith(MARK)
            or obj["status"] != "published"
            or obj["mode"] != mode
        ):
            raise ValueError("请先导入原始体验课程并核对状态 " + title)
        actual = rows(
            db,
            """SELECT l.id,l.title FROM offering_lessons l JOIN offering_chapters c ON c.id=l.chapter_id
               WHERE c.offering_id=:o ORDER BY c.position,l.position""",
            o=oid,
        )
        if [r["title"] for r in actual] != [x[1] for x in lessons] or len(actual) != len(
            data[slug]
        ):
            raise ValueError("体验课目录变化 " + title)
        changed = False
        for l, entries in zip(actual, data[slug]):
            lid = l["id"]
            wanted = [video.Video(**x) for x in entries]
            existing = video.items(db, lid)
            if existing and [video.Video(**x) for x in existing] != wanted:
                raise ValueError("已有其他视频，取消 " + l["title"])
            for v in wanted:
                video.preview(v)
            if action == "remove":
                if one(
                    db,
                    "SELECT 1 FROM offering_video_progress p JOIN offering_lesson_videos v ON p.video_id=v.id WHERE v.lesson_id=:l",
                    l=lid,
                ):
                    raise ValueError("存在学习或计划记录，请保留课程")
                if existing:
                    run(db, "DELETE FROM offering_lesson_videos WHERE lesson_id=:l", l=lid)
                    changed = True
            elif not existing:
                if action == "verify":
                    raise ValueError("缺视频 " + l["title"])
                video.store(db, lid, wanted)
                changed = True
        if changed:
            run(
                db,
                "UPDATE course_offerings SET revision=revision+1,updated_at=:t WHERE id=:o",
                o=oid,
                t=now(),
            )
            audit(db, obj["owner_id"], "demo_videos_" + action, oid)
        print(title, len(actual), sum(map(len, data[slug])), action, changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["import", "verify", "remove"])
    args = parser.parse_args()
    with transaction() as db:
        if one(db, "SELECT version_num FROM alembic_version")["version_num"] != "0052_course_video":
            raise SystemExit("请先升级到 0052_course_video")
    if args.action != "verify":
        backup()
    with transaction() as db:
        seed(db, args.action)
