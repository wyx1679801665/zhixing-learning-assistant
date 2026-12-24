import pytest
from fastapi import HTTPException
from app.services.prerequisite_status import status,require

@pytest.mark.parametrize('evidence,state',[
 ({},'unmeasured'),({'probability':.99,'evidence_count':0},'unmeasured'),
 ({'probability':float('nan'),'evidence_count':2},'unmeasured'),
 ({'probability':.74,'evidence_count':2},'not_passed'),
 ({'probability':.75,'evidence_count':2},'passed')])
def test_evidence_policy(evidence,state):
    result=status(['foundation','foundation'],{'foundation':evidence})
    assert len(result['items'])==1 and result['items'][0]['status']==state
    assert result['locked']==(state!='passed')
    if state!='passed':
        with pytest.raises(HTTPException):require(['foundation'],{'foundation':evidence})
    else:assert not require(['foundation'],{'foundation':evidence})['locked']

def test_no_prerequisite_does_not_lock():
    assert status([],{})['locked'] is False

@pytest.mark.parametrize('method',['time-planning-v1','cloud-four-agent-v1'])
@pytest.mark.parametrize('probability,count,locked',[(.99,0,True),(.74,2,True),(.75,2,False)])
def test_all_http_gates_share_evidence_policy(clients,monkeypatch,method,probability,count,locked):
    import json
    import app.api.goals as goals
    from app.core.db import transaction,one,run
    from test_stage2 import setup_item
    from test_platform import P
    _,pid,item=setup_item(clients)
    with transaction() as db:
        saved=one(db,'SELECT tasks,validation FROM paths WHERE id=:p',p=pid)
        tasks=json.loads(saved['tasks']);meta=json.loads(saved['validation'])
        next(t for t in tasks if t['id']==item['id'])['prerequisites']=['foundation']
        meta['method']=method
        run(db,'UPDATE paths SET tasks=:t,validation=:v WHERE id=:p',t=json.dumps(tasks),v=json.dumps(meta),p=pid)
    monkeypatch.setattr(goals,'mastery',lambda *args,**kwargs:{'foundation':{'probability':probability,'evidence_count':count}})
    student=clients['student']
    result=student.get(P+'/paths/'+pid)
    assert result.status_code==200,result.text
    task=next(t for t in result.json()['tasks'] if t['id']==item['id'])
    assert task['locked'] is locked
    assessment=student.get(P+f'/paths/{pid}/items/{item["id"]}/assessment')
    checkin=student.post(P+'/check-ins',json={'path_id':pid,'item_id':item['id'],'minutes':1,'proportion':.1})
    assert assessment.status_code==(409 if locked else 200),assessment.text
    assert checkin.status_code==(409 if locked else 200),checkin.text
