from test_platform import P,classroom,resource,goal


def test_planning_numbers_stay_fixed_after_deletion_and_idempotent_retry(clients):
    student=clients['student']
    class_id,_=classroom(clients)
    resource(clients,class_id)
    goal_id=goal(clients,class_id)
    ids=[]
    for number in (1,2):
        response=student.post(P+f'/goals/{goal_id}/planning-runs',headers={'Idempotency-Key':f'name-{number}'})
        assert response.status_code==202,response.text
        run_id=response.json()['run_id'];ids.append(run_id)
        detail=student.get(P+'/runs/'+run_id).json()
        assert detail['sequence_number']==number
    repeated=student.post(P+f'/goals/{goal_id}/planning-runs',headers={'Idempotency-Key':'name-2'})
    assert repeated.json()['run_id']==ids[1]
    assert student.delete(P+'/planning-runs/'+ids[0]).status_code==200
    response=student.post(P+f'/goals/{goal_id}/planning-runs',headers={'Idempotency-Key':'name-3'})
    assert response.status_code==202,response.text
    third_id=response.json()['run_id']
    assert student.get(P+'/runs/'+third_id).json()['sequence_number']==3
    overview=student.get(P+f'/goals/{goal_id}/learning-plans').json()
    assert {run['id']:run['sequence_number'] for run in overview['runs']}=={ids[1]:2,third_id:3}
