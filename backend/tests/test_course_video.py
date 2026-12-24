from test_course_offerings import ROOT, draft, publish
from test_platform import classroom, resource

BV = dict(
    title="算法分析",
    source_license="公开分享",
    source_type="bilibili",
    source_url="https://www.bilibili.com/video/BV1nJ411V7bd/?p=6",
)
DIRECT = dict(
    title="授权视频",
    source_license="测试",
    source_type="direct",
    source_url="https://example.org/test.mp4",
)


def test_video_permissions_coverage_and_report(clients):
    t, s = clients["teacher"], clients["student"]
    cid, _ = classroom(clients)
    body = draft(t, cid, resource(clients, cid))
    body["chapters"][0]["lessons"][0].update(videos=[BV, DIRECT], resources=[])
    url, lessons = publish(t, body)
    path = url + "/lessons/" + lessons[0]["id"]
    tracks = path + "/videos"
    assert clients["student2"].get(tracks).status_code == 404
    assert s.get(url).json()["video_count"] == 2
    assert s.put(path + "/progress", json=dict(revision=0)).status_code == 200
    a, b = s.get(tracks).json()
    assert "page=6&" in a["embed_url"]
    ext = tracks + "/" + a["id"] + "/progress"
    direct = tracks + "/" + b["id"] + "/progress"

    def send(p, action, r, **kw):
        return s.put(p, json=dict(action=action, revision=r, **kw))

    assert send(ext, "play", 0).status_code == 422
    assert send(ext, "finish", 0).status_code == 409
    assert send(ext, "visit", 0).json()["started"]
    assert send(ext, "finish", 1).json()["completion_type"] == "manual"
    assert send(ext, "plan", 2, planned_date="2027-01-15").json()["planned_date"] == "2027-01-15"
    assert (
        send(
            direct, "play", 0, ranges=[[0, 10], [70, 80]], position_seconds=99, duration_seconds=100
        ).json()["watched_seconds"]
        == 20
    )
    assert send(direct, "play", 0).status_code == 409
    assert (
        send(direct, "play", 1, ranges=[[5, 75], [70, 90]], duration_seconds=100).json()[
            "completion_type"
        ]
        == "coverage"
    )
    assert s.get(direct).json()["watched_seconds"] == 90
    assert s.get(url + "/video-report").status_code == 403
    report = t.get(url + "/video-report").json()
    assert report[0]["manual"] == 1 and report[1]["seconds"] == 90
    assert t.put(tracks + "?revision=2", json=[]).status_code == 409


def test_video_draft_preview(clients):
    t = clients["teacher"]
    cid, _ = classroom(clients)
    for url in [
        "javascript:alert(1)",
        "https://www.bilibili.com.evil.org/video/BV1nJ411V7bd/",
        "https://www.bilibili.com/video/BV1nJ411V7bd/?p=-1",
    ]:
        assert t.post(ROOT + "/video-preview", json=dict(BV, source_url=url)).status_code == 422
    obj = t.post(ROOT, json=draft(t, cid, resource(clients, cid))).json()
    path = (
        ROOT
        + "/"
        + obj["id"]
        + "/lessons/"
        + obj["chapters"][0]["lessons"][0]["id"]
        + "/videos?revision=1"
    )
    assert t.put(path, json=[BV, BV]).status_code == 422
    assert t.put(path, json=[BV]).json()["revision"] == 2
    assert t.put(path, json=[]).status_code == 409
