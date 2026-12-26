from app.core.db import insert, transaction
from test_platform import classroom, resource
from test_course_offerings import ROOT, draft, publish
from test_school_library import S, create, ok


def test_roster_filters_and_detail(clients):
    t, s = clients["teacher"], clients["student"]
    cid, _ = classroom(clients)
    url, lessons = publish(t, draft(t, cid, resource(clients, cid)))
    with transaction() as db:
        for i in range(22):
            key = f"user{i:02d}"
            insert(db, "users", id=key, username=key, name=f"学生{i}", role="student",
                   password_hash="unused", must_change=0, created_at="2026-01-01")
            insert(db, "memberships", class_id=cid, user_id=key)
    report = url + "/report"
    assert ok(t.get(report + "?page=2"))["total"] == 23
    assert len(ok(t.get(report + "?page=2"))["students"]) == 3
    assert ok(t.get(report + "?q=USER21"))["students"][0]["id"] == "user21"
    for i in (1, 0):
        ok(s.put(url + "/lessons/" + lessons[i]["id"] + "/progress",
                 json=dict(revision=0, completed=True)))
        state = "learning" if i else "done"
        assert ok(t.get(report + "?state=" + state))["total"] == 1
    assert ok(t.get(report + "?state=pending"))["total"] == 22
    assert ok(t.get(report + "?state=idle&lesson_id=" + lessons[0]["id"]))["total"] == 22
    assert ok(t.get(report + "?sort=desc"))["students"][0]["id"] == "student"
    assert ok(t.get(report + "?sort=asc&page=2"))["students"][-1]["id"] == "student"
    path = report + "?student_id=student"
    assert set(ok(t.get(path))["completed"]) == {l["id"] for l in lessons}
    assert t.get(path+"2").status_code == 404
    assert clients["teacher2"].get(path).status_code == 404
    assert s.get(path).status_code == 403
    assert clients["admin"].get(path).status_code == 404


def test_overview_and_privacy(clients):
    a, s = clients["admin"], clients["student"]
    index = S + "/reports/overview"
    obj = create(a)
    oid = obj["id"]
    url = ROOT + "/" + oid
    path = S + "/" + oid + "/learning-report"
    assert a.get(path).status_code == 409
    assert ok(a.get(index))["total"] == 0
    ok(a.post(url + "/publish", json={"revision": 1}))
    assert ok(a.get(index))["items"][0]["rate"] is None
    ok(s.put(url + "/enrollment"))
    lid = obj["chapters"][0]["lessons"][0]["id"]
    ok(s.put(url + "/lessons/" + lid + "/progress", json=dict(revision=0, completed=True)))
    for suffix in ("", "?end=2000-01-01"):
        row = ok(a.get(index + suffix))["items"][0]
        stats = ok(a.get(S + "/" + oid + "/statistics" + suffix))
        assert all(row[k] == stats[k] for k in ("enrolled","adoptions","started","completed","rate"))
    assert ok(a.get(index + "?status=paused"))["total"] == 0
    assert a.get(index + "?start=2026-02-01&end=2025-01-01").status_code == 422
    assert ok(a.get(path))["students"] == []
    assert a.get(url+"/report?student_id=student").status_code == 403
    for role in ("teacher", "student"):
        assert clients[role].get(path).status_code == 403
        assert clients[role].get(index).status_code == 403
    for i in range(21):
        item = create(a)
        ok(a.post(ROOT + "/" + item["id"] + "/publish", json={"revision": 1}))
    result = ok(a.get(index+"?sort=rate&page=2"))
    assert result["total"] == 22 and len(result["items"]) == 2
    assert result["totals"]["completed"] == 1
    assert ok(a.get(index+"?sort=rate"))["items"][0]["id"] == oid
