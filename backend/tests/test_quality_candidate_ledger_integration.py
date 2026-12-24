import sqlite3
from hashlib import sha256
import pytest
from app.services.quality_review_ledger import initialize,append_review,load_current_reviews,CHECKS
from app.services.quality_candidate_gate import candidate_check


def fixture():
    db=sqlite3.connect(':memory:');initialize(db)
    db.execute("INSERT INTO pilot_review_actors VALUES('teacher','teacher',1)")
    common={'course_id':'course','skill_id':'skill','status':'published'}
    materials=[{**common,'version_id':'lesson','content':'Synthetic lesson'}]
    questions=[{**common,'version_id':p,'phase':p,'identity':p,'content':p+' synthetic question'}
               for p in ('diagnostic','practice','retest')]
    for item in materials+questions:
        append_review(db,actor_id='teacher',version_id=item['version_id'],
                      content_sha256=sha256(item['content'].encode()).hexdigest(),
                      checks={k:True for k in CHECKS},evidence='Synthetic fixture only; not actual material approval.')
    values=dict(actor_id='student',owner_id='student',mapping={'course_id':'course','skill_id':'skill'},
                budget_minutes=30,required_minutes=20,diagnosis_complete=True,prerequisites=[],
                materials=materials,questions=questions,exposed_identities=[])
    return db,values


def recheck(db,values):
    with db:
        reviews=load_current_reviews(db,values['materials']+values['questions'])
        return candidate_check(**values,trusted_reviews=reviews)


@pytest.mark.parametrize('change',['reject','content','disabled','exposure','unreviewed_version'])
def test_previously_eligible_candidate_cannot_reuse_old_review(change):
    db,values=fixture()
    try:
        initial=recheck(db,values)
        assert initial['status']=='offline_candidate'
        if change=='reject':
            append_review(db,actor_id='teacher',version_id='retest',
                          content_sha256=sha256(values['questions'][2]['content'].encode()).hexdigest(),
                          checks={k:False for k in CHECKS},evidence='Synthetic revised review rejects this version.')
        elif change=='content':values['materials'][0]['content']+=' changed'
        elif change=='disabled':db.execute("UPDATE pilot_review_actors SET active=0 WHERE id='teacher'")
        elif change=='exposure':values['exposed_identities']=['retest']
        else:values['questions'][2]['version_id']='retest-new'
        result=recheck(db,values)
        assert result['status']=='blocked' and result['candidate'] is None
        # Previous snapshots are not mutated or treated as live authorization.
        assert initial['candidate']['formal_path_eligible'] is False
    finally:db.close()


def test_duplicate_version_cannot_shadow_different_content():
    db,values=fixture()
    try:
        values['questions'][2]['version_id']='lesson'
        with pytest.raises(ValueError):recheck(db,values)
    finally:db.close()
