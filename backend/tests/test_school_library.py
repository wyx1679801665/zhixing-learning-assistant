from test_course_offerings import ROOT, draft
from test_course_video import BV
from test_platform import P, classroom, resource
from app.core.db import transaction, one, run

S = P + "/school-courses"


def ok(response):
    assert response.status_code in (200, 201), response.text
    return response.json()


def create(client, cid=None):
    return ok(
        client.post(
            ROOT,
            json=dict(
                title="算法",
                class_id=cid,
                mode="class_optional" if cid else "school_optional",
                chapters=[
                    dict(title="第一章", lessons=[dict(title="排序", videos=[BV])])
                ],
            ),
        )
    )


def test_review_and_adopt(clients):
    t, a, s = clients["teacher"], clients["admin"], clients["student"]
    cid, _ = classroom(clients)
    src = create(t, cid)
    body = dict(offering_id=src["id"], revision=1)
    request = ok(t.post(S + "/submissions", json=body))
    assert ok(t.post(S + "/submissions", json=body)) == request
    path = S + "/submissions/" + request["id"]
    assert clients["teacher2"].get(path).status_code == 404
    assert s.get(S).status_code == 403
    src["title"] = "修改后"
    ok(t.put(ROOT + "/" + src["id"], json=src))
    assert ok(a.get(path))["snapshot"]["title"] == "算法"
    decision = dict(decision="approve", revision=1)
    assert t.post(path + "/review", json=decision).status_code == 403
    oid = ok(a.post(path + "/review", json=decision))["id"]
    assert a.post(path + "/review", json=decision).status_code == 409
    target = S + "/" + oid
    ok(
        a.put(
            target + "/availability",
            json=dict(selectable=False, reusable=True, revision=1),
        )
    )
    ok(a.post(ROOT + "/" + oid + "/publish", json=dict(revision=2)))
    assert s.get(ROOT + "/" + oid).status_code == 404
    assert s.put(ROOT + "/" + oid + "/enrollment").status_code == 404
    assert not ok(s.get(ROOT + "?view=discover"))["total"]
    assert ok(t.get(S))["total"] == 1
    ad = dict(revision=3, class_id=cid, mode="class_required")
    url = target + "/versions/1/adopt"
    assert clients["teacher2"].post(url, json=ad).status_code == 403
    result = ok(t.post(url, json=ad))
    assert ok(t.post(url, json=ad)) == result
    copy = ok(t.get(ROOT + "/" + result["id"]))
    assert copy["title"] == "算法" and copy["status"] == "draft"
    assert copy["chapters"][0]["id"] != src["chapters"][0]["id"]
    assert ok(a.get(target + "/statistics"))["adoptions"] == 1
    assert t.get(target + "/statistics").status_code == 403


def test_scope_and_return(clients):
    t, a = clients["teacher"], clients["admin"]
    cid, _ = classroom(clients)
    obj = ok(t.post(ROOT, json=draft(t, cid, resource(clients, cid))))
    assert (
        t.post(
            S + "/submissions", json=dict(offering_id=obj["id"], revision=1)
        ).status_code
        == 422
    )
    obj = create(t, cid)
    for action in ["return", "withdraw"]:
        sid = ok(
            t.post(S + "/submissions", json=dict(offering_id=obj["id"], revision=1))
        )["id"]
        url = S + "/submissions/" + sid + "/review"
        ok(
            (a if action == "return" else t).post(
                url, json=dict(decision=action, revision=1, comment="调整")
            )
        )


def test_pause_version_and_counts(clients):
    a, s = clients["admin"], clients["student"]
    obj = create(a)
    oid = obj["id"]
    url = S + "/" + oid
    original = ROOT + "/" + oid
    ok(a.post(original + "/publish", json=dict(revision=1)))
    ok(s.put(original + "/enrollment"))
    lid = obj["chapters"][0]["lessons"][0]["id"]
    ok(
        s.put(
            original + "/lessons/" + lid + "/progress",
            json=dict(revision=0, completed=True),
        )
    )
    assert not ok(a.get(original + "/report"))["students"]
    stats = ok(a.get(url + "/statistics"))
    assert stats == dict(
        started=1,
        completed=1,
        enrolled=1,
        rate=100,
        adoptions=0,
        visits=0,
        self_reports=0,
        manual=0,
        coverage=0,
    )
    assert ok(a.post(url + "/export"))["summary"] == stats
    assert s.post(url + "/export").status_code == 403
    assert ok(a.get(url + "/statistics?end=2000-01-01"))["started"] == 0
    ok(a.put(url + "/checks/" + lid, json=dict(revision=2, state="broken")))
    assert "链接待修复" in ok(a.get(S))["items"][0]["checks"][0]["issues"]
    assert a.post(url + "/versions", json=dict(revision=2)).status_code == 409
    new = ok(a.post(url + "/versions", json=dict(revision=3)))["id"]
    assert ok(a.get(S + "/" + new + "/preview"))["previous"] == 1
    ok(a.post(ROOT + "/" + new + "/publish", json=dict(revision=1)))
    assert ok(s.get(original))["enrolled"]
    assert clients["student2"].get(original).status_code == 404
    assert ok(s.get(ROOT + "?view=discover"))["total"] == 1
    assert ok(s.get(ROOT + "?view=mine"))["items"][0]["completed_required_count"] == 1


def test_teacher_preview_without_reuse(clients):
    a, t = clients["admin"], clients["teacher"]
    obj = create(a)
    path = S + "/" + obj["id"]
    assert t.get(path + "/preview").status_code == 404
    assert not ok(t.get(S))["total"]
    ok(a.post(ROOT + "/" + obj["id"] + "/publish", json=dict(revision=1)))
    row = ok(t.get(S))["items"][0]
    assert not row["reusable"]
    assert ok(t.get(path + "/preview"))["snapshot"]["title"] == "算法"
    assert not ok(t.get(S + "?status=reusable"))["total"]
    body = dict(revision=2, class_id="demo", mode="class_required")
    assert t.post(path + "/versions/1/adopt", json=body).status_code == 404
    ok(a.put(path + "/availability", json=dict(revision=2, selectable=False, reusable=True)))
    assert ok(t.get(S + "?status=reusable"))["total"] == 1
    ok(a.post(ROOT + "/" + obj["id"] + "/archive", json=dict(revision=3)))
    assert not ok(t.get(S))["total"]
    assert t.get(path + "/preview").status_code == 404


def test_transfer(clients):
    a = clients["admin"]
    obj = create(a)
    with transaction() as db:
        run(db, "UPDATE users SET role='admin' WHERE id='teacher2'")
    b = clients["teacher2"]
    url = S + "/" + obj["id"]
    assert not ok(b.get(S))["items"][0]["mine"]
    assert b.get(ROOT + "/" + obj["id"]).status_code == 404
    assert (
        b.put(
            url + "/availability",
            json=dict(revision=1, selectable=False, reusable=True),
        ).status_code
        == 403
    )
    ok(b.post(url + "/transfer", json=dict(revision=1, reason="交接")))
    assert a.get(ROOT + "/" + obj["id"]).status_code == 404
    assert ok(b.get(ROOT + "/" + obj["id"]))["revision"] == 2
    with transaction() as db:
        assert one(db, "SELECT 1 FROM audit_logs WHERE action='school_transfer'")
