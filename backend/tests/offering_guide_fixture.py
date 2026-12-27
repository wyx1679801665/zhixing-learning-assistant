"""Synthetic, offline content for the disposable course integration tests."""

from app.core.db import dump, insert, now, transaction

CID = "study-demo"
SID = "study-demo-variable"
TEXT = "变量用于保存数据。赋值语句将右侧表达式的值绑定到左侧变量名。"


def seed_content(course_id=CID):
    with transaction() as db:
        insert(
            db,
            "curriculum_catalog_courses",
            id=course_id,
            name="编程基础",
            category="test",
            elective=0,
            assessment_mode="single_choice",
            source_basis="合成示例",
            status="published",
        )
        insert(
            db, "curriculum_catalog_skills", id=SID, name="变量", course_id=course_id, status="approved"
        )

        for n, phase in enumerate(["diagnostic", "practice", "retest", "practice", "retest"]):
            qid = "guide-question-" + str(n)
            insert(
                db,
                "learning_questions",
                id=qid,
                course_id=course_id,
                owner_id="teacher",
                created_at=now(),
            )
            insert(
                db,
                "learning_question_versions",
                id=qid,
                question_id=qid,
                course_id=course_id,
                skill_id=SID,
                version=1,
                phase=phase,
                kind="choice",
                prompt=f"执行 x = {n + 1} 后，变量 x 的值是多少？",
                options=dump([str(n + 1), str(n + 2), "未定义"]),
                answer=0,
                explanation="等号右侧的值被赋给变量 x。",
                source="测试原创",
                status="published",
                created_at=now(),
            )
