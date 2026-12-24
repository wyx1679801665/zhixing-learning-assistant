import hashlib,json,sqlite3
import pytest
from app.services.quality_open_response_rubric import fingerprint
from app.services.quality_open_response_store import initialize,grade


def fixture():
    db=sqlite3.connect(':memory:');initialize(db)
    q={'id':'question','prompt':'Synthetic question'}
    h=hashlib.sha256(q['prompt'].encode()).hexdigest()
    rubric={'question_id':'question','prompt_sha256':h,'version':'synthetic-v1','total':10,'dimensions':{'coverage':10}}
    rh=fingerprint(rubric)
    db.execute('INSERT INTO pilot_open_rubrics VALUES(?,?)',(rh,json.dumps(rubric)))
    db.execute('INSERT INTO pilot_open_submissions VALUES(?,?,?,?,?,?,?)',('submission','student','teacher',json.dumps(q),h,rh,'Synthetic learner response'))
    db.commit();return db


def test_correction_appends_history_and_replaces_only_latest_reference():
    db=fixture()
    try:
        assert db.execute('SELECT count(*) FROM pilot_open_latest').fetchone()[0]==0
        first=grade(db,'submission','teacher',{'coverage':{'score':8,'evidence':'Synthetic feedback'}},0,request_key='first')
        second=grade(db,'submission','teacher',{'coverage':{'score':5,'evidence':'Corrected synthetic feedback'}},1,request_key='second')
        assert second['version']==2
        assert db.execute('SELECT count(*) FROM pilot_open_grades').fetchone()[0]==2
        assert db.execute('SELECT grade_id FROM pilot_open_latest').fetchone()[0]==second['id']
        assert db.execute('SELECT result FROM pilot_open_grades WHERE id=?',(first['id'],)).fetchone()[0].find('"earned": "8"')>=0
        with pytest.raises(sqlite3.IntegrityError):db.execute("UPDATE pilot_open_grades SET result='changed'")
        db.rollback()
    finally:db.close()


@pytest.mark.parametrize('actor,expected',[('student',0),('another_teacher',0),('teacher',1)])
def test_unauthorized_or_stale_grade_does_not_write(actor,expected):
    db=fixture()
    try:
        with pytest.raises(ValueError):grade(db,'submission',actor,{'coverage':{'score':8,'evidence':'Synthetic feedback'}},expected,request_key='request')
        assert db.execute('SELECT count(*) FROM pilot_open_grades').fetchone()[0]==0
        assert not db.in_transaction
    finally:db.close()
