from app.core.db import run, transaction
from test_platform import P, classroom, resource

ROOT = P + "/course-offerings"


def draft(client, cid, rid, required=True):
    v = client.get(P + "/resources/" + rid).json()["current_version"]
    ref = {"resource_id": rid, "version_id": v}
    return {
        "class_id": cid,
        "mode": ("class_required" if required else "class_optional") if cid else "school_optional",
        "title": "程序设计",
        "chapters": [
            {
                "title": "入门",
                "lessons": [
                    {"title": "第一课", "resources": [ref]},
                    {"title": "拓展", "required": False, "resources": [ref]},
                ],
            }
        ],
    }


def publish(t, body):
    created = t.post(ROOT, json=body)
    assert created.status_code == 201, created.text
    url = ROOT + "/" + created.json()["id"]
    r = t.post(url + "/publish", json={"revision": 1})
    assert r.status_code == 200, r.text
    return url, r.json()["chapters"][0]["lessons"]


def test_required_roster_access_revision_and_archive(clients):
    t, s, s2 = clients["teacher"], clients["student"], clients["student2"]
    cid, inv = classroom(clients)
    body = draft(t, cid, resource(clients, cid))
    url, ls = publish(t, body)
    assert s.get(ROOT + "?view=mine").json()["total"] == 1
    assert s.get(ROOT + "?view=discover").json()["total"] == 0
    assert s.delete(url + "/enrollment").status_code == 403
    assert s2.get(url).status_code == 404
    assert clients["teacher2"].get(url + "/report").status_code == 404
    assert s.get(url + "/report").status_code == 403
    assert t.put(url, json=dict(body, revision=2)).status_code == 409
    assert s2.post(P + "/class-invites/" + inv["code"] + "/join").status_code == 200
    assert s2.get(url).json()["enrolled"]
    progress = url + "/lessons/" + ls[0]["id"] + "/progress"
    assert (
        s.put(progress, json={"revision": 0, "completed": True}).json()["completed_required_count"]
        == 1
    )
    assert s.put(progress, json={"revision": 0}).status_code == 409
    assert s.put(progress, json={"revision": 1}).json()["completed"]
    report = t.get(url + "/report?lesson_id=" + ls[0]["id"]).json()
    assert (report["learner_count"], report["completed_count"], report["not_started_count"]) == (
        2,
        1,
        1,
    )
    assert [x["id"] for x in report["students"]] == ["student2"]
    assert s.post(P + "/classes/" + cid + "/leave").status_code == 200
    assert s.get(url).status_code == 404
    assert t.get(url + "/report").json()["completed_count"] == 0
    assert t.post(url + "/archive", json={"revision": 2}).status_code == 200
    assert s2.get(url).json()["chapters"] == []
    assert s2.put(progress, json={"revision": 0}).status_code == 403


def test_video_range_resume_rejoin_and_withdraw(clients):
    cid, _ = classroom(clients)
    t, s = clients["teacher"], clients["student"]
    data = b"0000ftyp" + bytes(200)
    rid = t.post(
        P + "/resources",
        data={"description": "video", "tags": "demo", "source_license": "own", "class_id": cid},
        files={"files": ("demo.mp4", data, "video/mp4")},
    ).json()[0]["id"]
    assert t.post(P + "/resources/" + rid + "/publish").status_code == 200
    url, ls = publish(t, draft(t, cid, rid, False))
    lesson = url + "/lessons/" + ls[0]["id"]
    asset = lesson + "/assets/" + ls[0]["resources"][0]["version_id"]
    assert s.get(url).json()["chapters"][0]["lessons"][0]["resources"] == []
    assert s.get(asset).status_code == 403
    for _ in range(2):
        assert s.put(url + "/enrollment").json()["enrolled"]
    r = s.get(asset, headers={"Range": "bytes=4-7"})
    assert r.status_code == 206 and r.content == b"ftyp"
    assert (
        s.put(lesson + "/progress", json={"revision": 0, "position_seconds": 32.5}).status_code
        == 200
    )
    assert s.delete(url + "/enrollment").status_code == 200
    assert t.get(url + "/report").json()["learner_count"] == 0
    assert s.put(url + "/enrollment").status_code == 200
    assert s.get(url).json()["last_seconds"] == 32.5
    assert t.post(P + "/resources/" + rid + "/withdraw").status_code == 200
    assert s.get(asset).status_code == 404
    assert s.put(lesson + "/progress", json={"revision": 1, "completed": True}).status_code == 409


def test_draft_validation_scope_and_school(clients):
    cid, _ = classroom(clients)
    t, s, a = clients["teacher"], clients["student"], clients["admin"]
    rid = resource(clients, cid)
    body = draft(t, cid, rid)
    assert s.post(ROOT, json=body).status_code == 403
    assert clients["teacher2"].post(ROOT, json=body).status_code == 403
    other = t.post(P + "/classes", json={"name": "二班"}).json()["id"]
    assert t.post(ROOT, json=dict(body, class_id=other)).status_code == 422
    assert a.post(ROOT, json=dict(body, class_id=None, mode="school_optional")).status_code == 422
    url = ROOT + "/" + t.post(ROOT, json=dict(body, chapters=[])).json()["id"]
    assert s.get(url).status_code == 404
    assert t.post(url + "/publish", json={"revision": 1}).status_code == 422
    assert t.put(url, json=dict(body, revision=1)).json()["revision"] == 2
    assert t.put(url, json=dict(body, revision=1)).status_code == 409
    body["chapters"][0]["id"] = "forged"
    assert t.put(url, json=dict(body, revision=2)).status_code == 422
    assert t.get(url).json()["revision"] == 2
    rid = a.post(
        P + "/resources",
        data={"description": "school", "tags": "demo", "source_license": "own"},
        files={"files": ("read.txt", b"school notes", "text/plain")},
    ).json()[0]["id"]
    assert a.post(P + "/resources/" + rid + "/publish").status_code == 200
    url, ls = publish(a, draft(a, None, rid))
    s2 = clients["student2"]
    assert s2.get(ROOT + "?view=discover&q=程序").json()["total"] == 1
    assert s2.put(url + "/enrollment").status_code == 200
    asset = url + "/lessons/" + ls[0]["id"] + "/assets/" + ls[0]["resources"][0]["version_id"]
    assert s2.get(asset + "?read=true").json()["body"] == "school notes"
    with transaction() as db:
        run(db, "UPDATE resources SET current_version=NULL WHERE id=:r", r=rid)
    assert s2.get(asset).status_code == 404


def test_copy_order_completion_filter_and_foreign_lesson(clients):
    t, s = clients["teacher"], clients["student"]
    cid, _ = classroom(clients)
    body = draft(t, cid, resource(clients, cid))
    url, lessons = publish(t, body)
    body["chapters"][0]["lessons"].reverse()
    second, other = publish(t, body)
    assert other[0]["title"] == "拓展"
    assert s.get(ROOT + "?view=mine&completion=ongoing").json()["total"] == 2
    assert s.get(ROOT + "?view=mine&completion=completed").json()["total"] == 0
    suffix = "/lessons/" + lessons[0]["id"] + "/progress"
    assert s.put(second + suffix, json={"revision": 0}).status_code == 404
    assert s.put(url + suffix, json={"revision": 0, "completed": True}).status_code == 200
    results = s.get(ROOT + "?view=mine&completion=completed").json()
    assert results["total"] == 1 and results["items"][0]["id"] == url.split("/")[-1]
    assert s.get(second).json()["completed_required_count"] == 0
    assert t.get(second + "/report?lesson_id=" + lessons[0]["id"]).status_code == 404
    assert s.get(ROOT + "?view=manage").status_code == 403
    assert t.get(ROOT + "?view=manage&page=2").json()["items"] == []


def test_migration_roundtrip_in_disposable_fixture(tmp_path):
    # Exercise only the 0050 downgrade in a separate DB, even on a newer head.
    import os
    from pathlib import Path
    import subprocess
    import sys

    code = """
from alembic import command
from alembic.config import Config
from app.core.db import transaction, one, run
cfg = Config('alembic.ini')
command.upgrade(cfg, '0050_offerings')
with transaction() as db:
    run(db, "INSERT INTO users(id,name,username,role,password_hash,created_at) VALUES ('teacher','teacher','teacher','teacher','unused','now')")
command.downgrade(cfg, '0049')
with transaction() as db:
    assert not one(db, "SELECT 1 FROM sqlite_master WHERE name='course_offerings'")
    assert one(db, "SELECT name FROM users WHERE id='teacher'")
command.upgrade(cfg, 'head')
with transaction() as db:
    assert one(db, "SELECT 1 FROM sqlite_master WHERE name='course_offerings'")
    assert one(db, "PRAGMA integrity_check")["integrity_check"] == "ok"
    assert not one(db, "PRAGMA foreign_key_check")
"""
    subprocess.run([sys.executable, "-c", code], check=True,
                   cwd=Path(__file__).resolve().parents[1],
                   env={**os.environ, "ZHIXING_DATA": str(tmp_path)})


def test_catalog_skills_and_publish_revalidation(clients):
    t, s = clients["teacher"], clients["student"]
    cid, _ = classroom(clients)
    rid = resource(clients, cid)
    body = draft(t, cid, rid)
    with transaction() as db:
        run(
            db,
            "INSERT INTO curriculum_catalog_courses VALUES ('ref','测试基础课程',1,'test',0,'quiz','draft','test')",
        )
        run(db, "INSERT INTO curriculum_catalog_skills VALUES ('skill','ref','变量','approved')")
    assert any(x["id"] == "ref" for x in t.get(ROOT + "/catalog").json())
    assert t.get(ROOT + "/catalog?course_id=ref").json() == [{"id": "skill", "name": "变量"}]
    assert s.get(ROOT + "/catalog").status_code == 403
    body["course_id"] = "ref"
    lesson = body["chapters"][0]["lessons"][0]
    lesson["skill_ids"] = ["unknown"]
    assert t.post(ROOT, json=body).status_code == 422
    lesson["skill_ids"] = ["skill"]
    url = ROOT + "/" + t.post(ROOT, json=body).json()["id"]
    assert t.post(P + "/resources/" + rid + "/withdraw").status_code == 200
    assert t.post(url + "/publish", json={"revision": 1}).status_code == 422
    assert t.get(url).json()["status"] == "draft"
