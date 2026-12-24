"""Experimental grading ledger. Not a production task or mastery service."""
import json
from uuid import uuid4
from datetime import datetime,timezone
from app.services.quality_open_response_rubric import evaluate,fingerprint


def initialize(db):
    db.executescript('''CREATE TABLE pilot_open_rubrics(hash TEXT PRIMARY KEY,payload TEXT NOT NULL);
      CREATE TABLE pilot_open_submissions(id TEXT PRIMARY KEY,student_id TEXT NOT NULL,teacher_id TEXT NOT NULL,
      question TEXT NOT NULL,prompt_hash TEXT NOT NULL,rubric_hash TEXT NOT NULL,response TEXT NOT NULL);
      CREATE TABLE pilot_open_grades(id TEXT PRIMARY KEY,submission_id TEXT NOT NULL,version INTEGER NOT NULL,
      result TEXT NOT NULL,UNIQUE(submission_id,version));
      CREATE TABLE pilot_open_latest(submission_id TEXT PRIMARY KEY,grade_id TEXT NOT NULL);
      CREATE TABLE pilot_open_grade_requests(actor_id TEXT NOT NULL,request_key TEXT NOT NULL,
      payload_hash TEXT NOT NULL,grade_id TEXT NOT NULL,version INTEGER NOT NULL,PRIMARY KEY(actor_id,request_key));''')
    for table in ('pilot_open_rubrics','pilot_open_submissions','pilot_open_grades'):
        for operation in ('UPDATE','DELETE'):
            db.execute(f'''CREATE TRIGGER {table}_{operation.lower()} BEFORE {operation} ON {table}
                BEGIN SELECT RAISE(ABORT,'Immutable experimental record'); END''')


def grade(db,submission_id,actor_id,marks,expected_version,*,request_key):
    if not isinstance(request_key,str) or not 1<=len(request_key)<=128:raise ValueError('Request key required')
    if db.in_transaction:raise ValueError('Dedicated transaction required')
    try:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('''SELECT teacher_id,question,prompt_hash,rubric_hash FROM pilot_open_submissions
          WHERE id=?''',(submission_id,)).fetchone()
        if not row or row[0]!=actor_id:raise ValueError('Submission not assigned to reviewer')
        request_hash=fingerprint({'submission':submission_id,'marks':marks,'expected_version':expected_version})
        prior=db.execute('SELECT payload_hash,grade_id,version FROM pilot_open_grade_requests WHERE actor_id=? AND request_key=?',(actor_id,request_key)).fetchone()
        if prior:
            if prior[0]!=request_hash:raise ValueError('Request key conflict')
            db.commit();return {'id':prior[1],'version':prior[2],'formal_grade_eligible':False}
        rubric_row=db.execute('SELECT payload FROM pilot_open_rubrics WHERE hash=?',(row[3],)).fetchone()
        if not rubric_row:raise ValueError('Rubric missing')
        version=db.execute('SELECT COALESCE(MAX(version),0) FROM pilot_open_grades WHERE submission_id=?',(submission_id,)).fetchone()[0]
        if type(expected_version) is not int or expected_version!=version:raise ValueError('Grade version changed')
        result=evaluate(question=json.loads(row[1]),prompt_sha256=row[2],rubric=json.loads(rubric_row[0]),
                        rubric_sha256=row[3],marks=marks,reviewer_id=actor_id,reviewer_role='teacher')
        result['reviewed_at']=datetime.now(timezone.utc).isoformat()
        ident=uuid4().hex
        db.execute('INSERT INTO pilot_open_grades VALUES(?,?,?,?)',(ident,submission_id,version+1,json.dumps(result,ensure_ascii=False)))
        db.execute('''INSERT INTO pilot_open_latest VALUES(?,?) ON CONFLICT(submission_id)
            DO UPDATE SET grade_id=excluded.grade_id''',(submission_id,ident))
        db.execute('INSERT INTO pilot_open_grade_requests VALUES(?,?,?,?,?)',(actor_id,request_key,request_hash,ident,version+1))
        db.commit()
        return {'id':ident,'version':version+1,'formal_grade_eligible':False}
    except Exception:
        db.rollback();raise
