"""Private preparation checkpoints, never an approved shared question bank."""
import json
from contextvars import ContextVar
from contextlib import contextmanager
from fastapi import HTTPException
from app.core.db import transaction,rows,run,dump,now

CONTRACT='diagnostic-candidate-v1'
_scope=ContextVar('diagnostic_candidate_scope',default=None)

@contextmanager
def scope(goal,user,graph_version):
    token=_scope.set({'goal':goal,'user':user,'graph_version':graph_version})
    try:yield
    finally:_scope.reset(token)

def save(question):
    state=_scope.get()
    if not state:return
    goal=state['goal']
    with transaction() as db:
        run(db,'''INSERT OR REPLACE INTO diagnostic_candidates
            (goal_id,student_id,goal_version,graph_version,skill_id,contract,question,updated_at)
            VALUES(:g,:u,:v,:graph,:skill,:contract,:q,:t)''',g=goal['id'],u=state['user']['id'],
            v=goal['version'],graph=state['graph_version'],skill=question['skill'],contract=CONTRACT,q=dump(question),t=now())

def load(nodes):
    state=_scope.get()
    if not state:return []
    goal=state['goal']
    with transaction() as db:
        records=rows(db,'''SELECT question FROM diagnostic_candidates WHERE goal_id=:g AND student_id=:u
            AND goal_version=:v AND graph_version=:graph AND contract=:c''',g=goal['id'],u=state['user']['id'],
            v=goal['version'],graph=state['graph_version'],c=CONTRACT)
    by_id={node['id']:node for node in nodes};accepted=[]
    from app.services.diagnostic_alignment import review
    from app.services.diagnostic_materials import validate
    from app.services.web_evidence import fetch_page
    from app.services.diagnostic_run import event
    import http.client,httpx
    for record in records:
        question=json.loads(record['question']);topic=by_id.get(question['skill'])
        if not topic:continue
        source=question.get('_authorized_evidence') or question.get('_evidence')
        if not source:continue
        try:
            if question.get('_authorized_evidence'):
                with transaction() as db:validate(db,state['user'],source)
            else:
                body=fetch_page(source['url'])['body']
                if not all(line.strip() in body for line in source['excerpt'].splitlines() if line.strip()):continue
            valid,code=review(topic,source,question)
            event('candidate_revalidation',code,topic['id'])
            if valid:accepted.append(question)
        except (HTTPException,ValueError,OSError,httpx.HTTPError,http.client.HTTPException,LookupError):
            event('candidate_revalidation','SOURCE_CHANGED_OR_UNAVAILABLE',topic['id'])
    return accepted
