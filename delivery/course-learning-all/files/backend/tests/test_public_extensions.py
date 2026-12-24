from test_course_offerings import ROOT, draft, publish
from test_platform import classroom, resource


def test_extensions(clients):
    t, s = clients["teacher"], clients["student"]
    cid, _ = classroom(clients)
    body = draft(t, cid, resource(clients, cid))
    lesson = body["chapters"][0]["lessons"][0]
    lesson["extensions"] = ["https://example.org"]
    assert t.post(ROOT, json=body).status_code == 422
    assert "h0" in t.get(ROOT + "/public/catalog").json()
    lesson["extensions"] = ["h0"]
    url, lessons = publish(t, body)
    path = url + "/lessons/" + lessons[0]["id"] + "/extensions/h0?state="
    assert clients["student2"].put(path + "visited").status_code == 404
    assert t.put(path + "visited").status_code == 403
    assert s.put(path + "finished").status_code == 409
    assert s.put(path + "visited").json()["visited_at"]
    result = s.put(path + "finished").json()
    assert result["finished_at"]
    assert s.put(path + "visited").json() == result
    assert s.get(url).json()["completed_required_count"] == 0
