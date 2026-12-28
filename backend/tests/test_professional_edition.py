from collections import Counter
from app.services.lesson_companion import index


def test_professional_edition():
    items = list(index().values())
    assert len({x["skill"] for x in items}) == 380
    assert len({x["course"] for x in items}) == 37
    assert Counter(x["editionBatch"] for x in items) == {1:70, 2:72, 3:169, 4:69}
    assert len({x["challenge"] for x in items}) == 380
    for item in items:
        assert all(item[k].strip() for k in (
            "guide", "question", "answer", "challenge", "reason",
            "task", "workshop", "review", "lab", "solution"))
        assert item["question"] != item["challenge"]
        assert item["challenge"] in item["workshop"]
        video = item.get("video")
        if video:
            assert video["url"] == "https://www.bilibili.com/video/{}/?p={}".format(video["b"], video["p"])
            assert video["p"] >= 1
            if video.get("scope"):
                assert video["tip"]
