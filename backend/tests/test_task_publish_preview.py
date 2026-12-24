from datetime import datetime, timedelta, timezone

from app.services.learning import QUESTIONS

P = '/api/v1'


def test_publish_preview_rechecks_membership(clients):
    teacher = clients['teacher']
    student = clients['student']
    classroom = teacher.post(P + '/classes', json={'name': '发布核对班'}).json()['id']
    invite = teacher.post(P + f'/classes/{classroom}/invites', json={'max_uses': 2}).json()['code']
    assert student.post(P + '/class-invites/' + invite + '/join').status_code == 200
    due = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    created = teacher.post(P + '/teacher/tasks', json={
        'class_id': classroom, 'title': '核对任务', 'description': '测试预览',
        'due_at': due, 'minutes': 20, 'questions': [QUESTIONS[2]],
    })
    assert created.status_code == 201, created.text
    path = P + '/teacher/tasks/' + created.json()['id']
    preview = teacher.get(path + '/publish-preview')
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assert data['recipient_ids'] == ['student']
    assert data['question_count'] == 1
    confirmation = {key: data[key] for key in (
        'task_version', 'recipient_ids', 'resource_version_id', 'budget_conflicts')}

    second = clients['student2']
    assert second.post(P + '/class-invites/' + invite + '/join').status_code == 200
    stale = teacher.post(path + '/publish', json=confirmation)
    assert stale.status_code == 409, stale.text
    refreshed = teacher.get(path + '/publish-preview').json()
    assert refreshed['recipient_ids'] == ['student', 'student2']
    confirmation = {key: refreshed[key] for key in confirmation}
    published = teacher.post(path + '/publish', json=confirmation)
    assert published.status_code == 200, published.text
    assert len(teacher.get(P + '/teacher/tasks').json()[0]['submissions']) == 2
