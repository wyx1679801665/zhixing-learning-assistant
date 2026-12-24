from app.core.db import transaction, run
from backend.tests.test_platform import classroom

P = '/api/v1'


def test_pending_review_cannot_be_published_through_api(clients):
    course, _ = classroom(clients)
    teacher = clients['teacher']
    uploaded = teacher.post(P + '/resources',
        data={'description': '测试正文', 'tags': '测试', 'source_license': '自编', 'class_id': course},
        files=[('files', ('lesson.txt', '可供课程使用的完整正文'.encode(), 'text/plain'))])
    assert uploaded.status_code == 201, uploaded.text
    resource_id = uploaded.json()[0]['id']
    with transaction() as db:
        run(db, "UPDATE resource_versions SET review_status='pending' WHERE resource_id=:r", r=resource_id)
    readiness = teacher.get(P + f'/resources/{resource_id}/publish-readiness')
    assert readiness.status_code == 200
    assert readiness.json()['ready'] is False
    assert teacher.post(P + f'/resources/{resource_id}/publish').status_code == 409
    detail = teacher.get(P + f'/resources/{resource_id}').json()
    reviewed = teacher.post(P + f'/resources/{resource_id}/review-extraction',
        json={'version': detail['version'], 'body': detail['body']})
    assert reviewed.status_code == 200, reviewed.text
    assert teacher.get(P + f'/resources/{resource_id}/publish-readiness').json()['ready'] is True
    assert teacher.post(P + f'/resources/{resource_id}/publish').status_code == 200
