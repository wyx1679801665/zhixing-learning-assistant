from test_platform import P,classroom,resource,goal,planning


def test_older_candidate_is_named_and_blocked_after_accepting_newer_path(clients):
    student=clients['student']
    class_id,_=classroom(clients)
    resource(clients,class_id)
    goal_id=goal(clients,class_id)
    older_id=planning(student,goal_id)
    newer_id=planning(student,goal_id)
    before=student.get(P+f'/goals/{goal_id}/learning-plans').json()['paths']
    assert {p['id']:p['sequence_number'] for p in before}=={older_id:1,newer_id:2}
    assert all(p['can_accept'] for p in before)
    assert student.post(P+f'/paths/{newer_id}/accept').status_code==200
    listed=student.get(P+f'/goals/{goal_id}/learning-plans').json()['paths']
    active=next(p for p in listed if p['id']==newer_id)
    older=next(p for p in listed if p['id']==older_id)
    assert active['status']=='active' and active['sequence_number']==2
    assert older['status']=='pending_acceptance' and older['sequence_number']==1
    assert older['historical_candidate'] is True and older['can_accept'] is False
    assert '当前学习路径已变化' in older['accept_block_reason']
    detail=student.get(P+f'/paths/{older_id}').json()
    assert detail['sequence_number']==1 and detail['can_accept'] is False
    assert student.post(P+f'/paths/{older_id}/accept').status_code==409
