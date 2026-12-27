from datetime import date, timedelta

import pytest
from app.core.db import one, run, transaction
from offering_guide_fixture import CID, SID, TEXT, seed_content
from test_course_offerings import draft, publish
from test_platform import P, classroom, resource

BASE = P + "/learning/courses/" + CID
PAPERS = P + "/learning/assessments"


def setup_course(clients):
    seed_content()
    a, t = clients["admin"], clients["teacher"]
    cid, _ = classroom(clients)
    rid = a.post(
        P + "/resources",
        data={
            "description": "变量教学",
            "tags": "变量",
            "source_license": "自编",
            "cloud_allowed": "true",
        },
        files={"files": ("variables.txt", TEXT.encode(), "text/plain")},
    ).json()[0]["id"]
    assert a.post(P + "/resources/" + rid + "/publish").status_code == 200
    assert (
        a.post(
            BASE + "/materials", json={"skill_id": SID, "resource_id": rid, "locator": "开头"}
        ).status_code
        == 201
    )
    body = draft(t, cid, resource(clients, cid))
    body["course_id"] = CID
    body["chapters"][0]["lessons"][0]["skill_ids"] = [SID]
    url, lessons = publish(t, body)
    return url + "/lessons/" + lessons[0]["id"], rid


def paper(s, phase):
    r = s.post(PAPERS, json={"course_id": CID, "skill_ids": [SID], "phase": phase, "per_skill": 1})
    assert r.status_code == 201, r.text
    path = PAPERS + "/" + r.json()["id"]
    q = s.get(path).json()["questions"][0]
    assert "answer" not in q and "explanation" not in q
    return path, q


def test_assess_tutor_and_personal_recommendations(clients):
    path, rid = setup_course(clients)
    s = clients["student"]
    url = path + "/study-guide"
    assert clients["teacher"].get(url).status_code == 403
    assert clients["student2"].get(url).status_code == 404
    data = s.get(url).json()
    assert data["suggestions"][0]["action"] == "study" and data["skills"][0]["cloud"]
    s.put(path + "/progress", json={"revision": 0, "completed": True})
    assert s.get(url).json()["suggestions"][0]["action"] == "verify"
    p, q = paper(s, "practice")
    assert s.get(url).json()["skills"][0]["pending"]
    body = {"skill_id": SID, "question": "如何赋值？", "assessment_item_id": q["id"]}

    def ask(key, **changes):
        return s.post(BASE + "/tutor", json={**body, **changes}, headers={"Idempotency-Key": key})

    assert ask("pending").status_code == 409
    ans = {"answers": {q["id"]: q["options"].index("未定义")}}
    assert s.put(p + "/draft", json=ans).status_code == 200
    assert s.get(p).json()["draft_answers"] == ans["answers"]
    assert s.post(p + "/submit", json=ans).status_code == 200
    data = s.get(url).json()
    assert data["history"][0]["score"] == 0 and data["suggestions"][0]["weak"] == ["变量"]
    assert ask("consent", mode="cloud").status_code == 422
    result = ask("local").json()
    assert not result["model_called"] and result["citations"][0]["quote"] == TEXT
    assert clients["student2"].get(p).status_code == 404
    p, q = paper(s, "retest")
    assert (
        s.post(p + "/submit", json={"answers": {q["id"]: q["options"].index("3")}}).status_code
        == 200
    )
    assert not s.get(url).json()["suggestions"]
    clients["admin"].post(P + "/resources/" + rid + "/withdraw")
    assert not s.get(url).json()["skills"][0]["local"]
    assert ask("withdrawn").status_code == 409


@pytest.mark.parametrize("automatic", [False, True])
def test_goal_from_diagnostic_and_automatic_evidence(clients, automatic):
    from app.services.engineering_goals import auto_replan_once

    path, _ = setup_course(clients)
    s = clients["student"]
    p, q = paper(s, "diagnostic")
    assert (
        s.post(p + "/submit", json={"answers": {q["id"]: q["options"].index("未定义")}}).status_code
        == 200
    )
    payload = {
        "assessment_id": p.split("/")[-1],
        "title": "强化变量",
        "weekly_minutes": 180,
        "due_date": str(date.today() + timedelta(days=28)),
    }
    r = s.post(BASE + "/goals", json=payload)
    assert r.status_code == 201, r.text
    gid = r.json()["id"]
    assert s.post(BASE + "/goals", json=payload).json()["id"] == gid
    assert s.get(path + "/study-guide").json()["goals"][0]["id"] == gid
    goal = P + "/goals/" + gid
    assert s.get(goal + "/learning-plans").json()["diagnosed"]
    job = s.post(goal + "/planning-runs?engine=local", headers={"Idempotency-Key": "initial"})
    assert job.status_code == 202, job.text
    result = s.get(P + "/runs/" + job.json()["run_id"]).json()
    assert result["status"] == "succeeded", result.get("error")
    pid = result["result_id"]
    assert s.post(P + "/paths/" + pid + "/accept").status_code == 200
    if automatic:
        assert (
            s.put(goal + "/replan-settings", json={"enabled": True, "engine": "local"}).status_code
            == 200
        )
        assert s.get(path + "/study-guide").json()["goals"][0]["auto_enabled"]
        assert auto_replan_once() is None
    p, q = paper(s, "practice")
    ans = {"answers": {q["id"]: q["options"].index("未定义")}}
    for _ in range(2):
        assert s.post(p + "/submit", json=ans).status_code == 200
    with transaction() as db:
        assert (
            one(db, "SELECT COUNT(*) n FROM project_evidence_links WHERE student_id='student'")["n"]
            == 2
        )
    if automatic:
        # New evidence only triggers automatic previews for current participants.
        with transaction() as db:
            run(db, "UPDATE course_offerings SET status='archived'")
        assert auto_replan_once() is None
        with transaction() as db:
            run(db, "UPDATE course_offerings SET status='published'")
        rid = auto_replan_once()
        assert rid and auto_replan_once() is None
    else:
        assert auto_replan_once() is None
        job = s.post(
            goal + "/replan-previews?engine=local", headers={"Idempotency-Key": "after-practice"}
        )
        assert job.status_code == 202, job.text
        rid = job.json()["run_id"]
    result = s.get(P + "/runs/" + rid).json()
    assert result["status"] == "succeeded", result.get("error")
    paths = s.get(goal + "/learning-plans").json()["paths"]
    assert any(x["id"] == pid and x["status"] == "active" for x in paths)
    assert any(
        x["id"] == result["result_id"] and x["status"] == "pending_acceptance" for x in paths
    )


def test_cloud_consent_context_and_citation_guard(clients, monkeypatch):
    import json

    from app.core.db import insert, now

    setup_course(clients)
    s = clients["student"]
    p, q = paper(s, "practice")
    assert (
        s.post(p + "/submit", json={"answers": {q["id"]: q["options"].index("未定义")}}).status_code
        == 200
    )
    with transaction() as db:
        insert(
            db,
            "model_configs",
            id="guide-model",
            model="synthetic",
            endpoint="https://example.invalid",
            secret_env="TEST_GUIDE_KEY",
            status="active",
            created_at=now(),
        )
    monkeypatch.setenv("TEST_GUIDE_KEY", "test-only")
    monkeypatch.setattr(
        "app.services.quality_policy.activation_state",
        lambda db, c: {"allowed": True, "override": False},
    )
    calls = []

    def fake(config, payload):
        ctx = json.loads(payload)
        calls.append(ctx)
        return {
            "explanation": "阅读赋值语句",
            "hints": ["看等号右侧"],
            "citations": [
                {
                    "source_id": ctx["sources"][0]["id"],
                    "quote": TEXT if len(calls) == 1 else "虚构引文",
                }
            ],
        }

    monkeypatch.setattr("app.api.models.call_model", fake)

    def ask(key, consent):
        return s.post(
            BASE + "/tutor",
            json={
                "skill_id": SID,
                "question": "为什么错了",
                "assessment_item_id": q["id"],
                "mode": "cloud",
                "cloud_consent": consent,
            },
            headers={"Idempotency-Key": key},
        )

    assert ask("deny", False).status_code == 422 and not calls
    assert ask("yes", True).json()["model_called"]
    assert calls[0]["submitted_question"]["correct"] is False
    assert calls[0]["sources"][0]["excerpt"] == TEXT
    assert ask("bad", True).json()["code"] == "TUTOR_CITATION_INVALID"


def test_no_binding_project_and_revoked_enrollment(clients):
    s, t = clients["student"], clients["teacher"]
    cid, _ = classroom(clients)
    body = draft(t, cid, resource(clients, cid), False)
    url, ls = publish(t, body)
    path = url + "/lessons/" + ls[0]["id"] + "/study-guide"
    assert s.get(path).status_code == 403
    s.put(url + "/enrollment")
    data = s.get(path).json()
    assert data["course_id"] is None and not data["skills"] and data["suggestions"]
    s.delete(url + "/enrollment")
    assert s.get(path).status_code == 403
    seed_content()
    with transaction() as db:
        run(
            db,
            "UPDATE curriculum_catalog_courses SET assessment_mode='project_rubric' WHERE id=:c",
            c=CID,
        )
    body.update(course_id=CID, mode="class_required")
    body["chapters"][0]["lessons"][0]["skill_ids"] = [SID]
    url, ls = publish(t, body)
    data = s.get(url + "/lessons/" + ls[0]["id"] + "/study-guide").json()
    assert data["project_mode"] and data["goals"] == []
    assert (
        s.post(
            PAPERS,
            json={"course_id": CID, "skill_ids": [SID], "phase": "diagnostic", "per_skill": 1},
        ).status_code
        == 409
    )


def test_cross_lesson_paper_locks_tutoring_without_exposing_other_items(clients):
    from app.core.db import dump, insert, now

    path, _ = setup_course(clients)
    s = clients["student"]
    with transaction() as db:
        insert(
            db,
            "curriculum_catalog_skills",
            id="extra",
            name="其他内容",
            course_id=CID,
            status="approved",
        )
        insert(
            db,
            "learning_questions",
            id="extra-q",
            course_id=CID,
            owner_id="teacher",
            created_at=now(),
        )
        insert(
            db,
            "learning_question_versions",
            id="extra-q",
            question_id="extra-q",
            course_id=CID,
            skill_id="extra",
            version=1,
            phase="practice",
            kind="fill",
            prompt="写出加法符号",
            options=dump(["+"]),
            answer=0,
            explanation="加法使用加号。",
            source="测试",
            status="published",
            created_at=now(),
        )
    r = s.post(
        PAPERS,
        json={"course_id": CID, "skill_ids": [SID, "extra"], "phase": "practice", "per_skill": 1},
    )
    assert r.status_code == 201, r.text
    url = PAPERS + "/" + r.json()["id"]
    info = s.get(path + "/study-guide").json()
    assert info["skills"][0]["pending"] and info["history"] == []
    qs = s.get(url).json()["questions"]
    answers = {q["id"]: "+" if q["kind"] == "fill" else q["options"].index("未定义") for q in qs}
    assert s.post(url + "/submit", json={"answers": answers}).status_code == 200
    info = s.get(path + "/study-guide").json()
    assert info["history"] == [] and info["skills"][0]["latest"]["correct_count"] == 0
    assert not info["skills"][0]["pending"]
    assert "写出加法符号" not in str(info)


def test_tutor_precision_by_topic_and_level():
    from app.api.tutor import TutorRequest,tutor_prompt
    import json
    def instruction(skill,question,level):
        body=TutorRequest(skill_id='synthetic',question=question,level=level)
        return json.loads(tutor_prompt('编程练习',skill,body,None,[]))['instruction']
    for name,q in [('调用栈','谁先返回？'),('函数','解释栈帧的顺序')]:
        assert '新建的是被调用函数的帧' in instruction(name,q,3)
    hint=instruction('递归','先检查哪里？',1)
    assert '具体边界值' in hint and '被调用函数的帧' not in hint
    assert '被调用函数的帧' not in instruction('二分查找','复杂度？',2)
