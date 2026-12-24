"""Experimental acceptance records only. No production paths or API."""
import hashlib
import json
from datetime import datetime,timezone,timedelta
from uuid import uuid4
from app.services.quality_review_ledger import load_current_reviews
from app.services.quality_candidate_gate import candidate_check


def initialize(db):
    db.executescript('''CREATE TABLE pilot_candidate_snapshots(
      id TEXT PRIMARY KEY,owner_id TEXT NOT NULL,fingerprint TEXT NOT NULL);
      CREATE TABLE pilot_candidate_acceptances(
      id TEXT PRIMARY KEY,candidate_id TEXT NOT NULL UNIQUE,owner_id TEXT NOT NULL,
      request_key TEXT NOT NULL,UNIQUE(owner_id,request_key));
      CREATE TABLE pilot_candidate_request_keys(owner_id TEXT NOT NULL,request_key TEXT NOT NULL,
      acceptance_id TEXT NOT NULL,candidate_id TEXT NOT NULL,PRIMARY KEY(owner_id,request_key));
      CREATE TABLE pilot_candidate_budget_reservations(acceptance_id TEXT PRIMARY KEY,owner_id TEXT NOT NULL,minutes INTEGER NOT NULL);
      CREATE TABLE pilot_candidate_question_reservations(acceptance_id TEXT NOT NULL,owner_id TEXT NOT NULL,
      identity TEXT NOT NULL,PRIMARY KEY(owner_id,identity));
      CREATE TABLE pilot_candidate_cancellations(acceptance_id TEXT PRIMARY KEY,owner_id TEXT NOT NULL);''')
    db.executescript('''CREATE TABLE pilot_candidate_deadlines(acceptance_id TEXT PRIMARY KEY,expires_at TEXT NOT NULL);
      CREATE TABLE pilot_candidate_terminal(acceptance_id TEXT PRIMARY KEY,status TEXT NOT NULL);
      CREATE TABLE pilot_candidate_exposures(owner_id TEXT NOT NULL,identity TEXT NOT NULL,PRIMARY KEY(owner_id,identity));''')


def current(db,values):
    values=dict(values)
    recorded=[r[0] for r in db.execute('SELECT identity FROM pilot_candidate_exposures WHERE owner_id=?',(values['owner_id'],))]
    values['exposed_identities']=sorted(set(values['exposed_identities'])|set(recorded))
    reviews=load_current_reviews(db,values['materials']+values['questions'])
    result=candidate_check(**values,trusted_reviews=reviews)
    if result['status']!='offline_candidate':
        raise ValueError('Candidate prerequisites no longer satisfied')
    payload=json.dumps({'inputs':values,'reviews':reviews},sort_keys=True,ensure_ascii=False,separators=(',',':'))
    return hashlib.sha256(payload.encode()).hexdigest()


def create(db,values):
    if db.in_transaction:raise ValueError('Dedicated transaction required')
    try:
        db.execute('BEGIN IMMEDIATE')
        if callable(values):values=values(db)
        fingerprint=current(db,values)
        ident=uuid4().hex
        db.execute('INSERT INTO pilot_candidate_snapshots VALUES(?,?,?)',(ident,values['owner_id'],fingerprint))
        db.commit()
        return ident
    except Exception:
        db.rollback();raise


def accept(db,candidate_id,values,request_key):
    if not isinstance(request_key,str) or not 1<=len(request_key)<=128:
        raise ValueError('Idempotency key required')
    if db.in_transaction:raise ValueError('Dedicated transaction required')
    try:
        db.execute('BEGIN IMMEDIATE')
        if callable(values):values=values(db)
        owner=values['actor_id']
        row=db.execute('SELECT owner_id,fingerprint FROM pilot_candidate_snapshots WHERE id=?',(candidate_id,)).fetchone()
        if not row or row[0]!=owner or values['owner_id']!=owner:raise ValueError('Candidate not owned')
        prior=db.execute('SELECT acceptance_id,candidate_id FROM pilot_candidate_request_keys WHERE owner_id=? AND request_key=?',(owner,request_key)).fetchone()
        if prior:
            if prior[1]!=candidate_id:raise ValueError('Idempotency key conflict')
            db.commit();return prior[0]
        cancelled=db.execute('''SELECT 1 FROM pilot_candidate_cancellations c
            JOIN pilot_candidate_acceptances a ON a.id=c.acceptance_id WHERE a.candidate_id=?''',(candidate_id,)).fetchone()
        if cancelled:raise ValueError('Cancelled candidate cannot be accepted again')
        terminal=db.execute('''SELECT 1 FROM pilot_candidate_terminal t JOIN pilot_candidate_acceptances a
            ON a.id=t.acceptance_id WHERE a.candidate_id=?''',(candidate_id,)).fetchone()
        if terminal:raise ValueError('Closed candidate cannot be accepted again')
        if current(db,values)!=row[1]:raise ValueError('Candidate snapshot changed')
        prior=db.execute('SELECT id FROM pilot_candidate_acceptances WHERE candidate_id=?',(candidate_id,)).fetchone()
        if prior:
            db.execute('INSERT INTO pilot_candidate_request_keys VALUES(?,?,?,?)',(owner,request_key,prior[0],candidate_id))
            db.commit();return prior[0]
        reserved=db.execute('SELECT COALESCE(SUM(minutes),0) FROM pilot_candidate_budget_reservations WHERE owner_id=?',(owner,)).fetchone()[0]
        if reserved+values['required_minutes']>values['budget_minutes']:
            raise ValueError('Budget already reserved')
        reviews=load_current_reviews(db,values['materials']+values['questions'])
        plan=candidate_check(**values,trusted_reviews=reviews)['candidate']
        by_version={q['version_id']:q['identity'] for q in values['questions']}
        identities=[by_version[q['version_id']] for q in plan['question_versions']]
        for identity in identities:
            if db.execute('SELECT 1 FROM pilot_candidate_question_reservations WHERE owner_id=? AND identity=?',(owner,identity)).fetchone():
                raise ValueError('Question already reserved')
        ident=uuid4().hex
        db.execute('INSERT INTO pilot_candidate_acceptances VALUES(?,?,?,?)',(ident,candidate_id,owner,request_key))
        db.execute('INSERT INTO pilot_candidate_request_keys VALUES(?,?,?,?)',(owner,request_key,ident,candidate_id))
        db.execute('INSERT INTO pilot_candidate_budget_reservations VALUES(?,?,?)',(ident,owner,values['required_minutes']))
        db.executemany('INSERT INTO pilot_candidate_question_reservations VALUES(?,?,?)',[(ident,owner,i) for i in identities])
        db.execute('INSERT INTO pilot_candidate_deadlines VALUES(?,?)',(ident,(datetime.now(timezone.utc)+timedelta(minutes=30)).isoformat()))
        db.commit();return ident
    except Exception:
        db.rollback();raise


def cancel(db,acceptance_id,actor_id):
    """Cancel only experimental reservations, preserving acceptance history."""
    if db.in_transaction:raise ValueError('Dedicated transaction required')
    try:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT owner_id FROM pilot_candidate_acceptances WHERE id=?',(acceptance_id,)).fetchone()
        if not row or row[0]!=actor_id:raise ValueError('Acceptance not owned')
        if db.execute('SELECT 1 FROM pilot_candidate_terminal WHERE acceptance_id=?',(acceptance_id,)).fetchone():
            raise ValueError('Already completed or expired')
        db.execute('INSERT OR IGNORE INTO pilot_candidate_cancellations VALUES(?,?)',(acceptance_id,actor_id))
        db.execute('DELETE FROM pilot_candidate_budget_reservations WHERE acceptance_id=?',(acceptance_id,))
        db.execute('DELETE FROM pilot_candidate_question_reservations WHERE acceptance_id=?',(acceptance_id,))
        db.commit()
        return {'status':'cancelled','formal_path_eligible':False}
    except Exception:
        db.rollback();raise


def finish(db,acceptance_id,actor_id,status,*,now=None):
    """Experiment only: completion here does not score work or update mastery."""
    if status not in ('completed','expired'):raise ValueError('Invalid terminal status')
    if db.in_transaction:raise ValueError('Dedicated transaction required')
    if now is not None and now.tzinfo is None:raise ValueError('Timezone required')
    try:
        db.execute('BEGIN IMMEDIATE')
        instant=now or datetime.now(timezone.utc)
        row=db.execute('SELECT owner_id FROM pilot_candidate_acceptances WHERE id=?',(acceptance_id,)).fetchone()
        if not row or row[0]!=actor_id:raise ValueError('Acceptance not owned')
        prior=db.execute('SELECT status FROM pilot_candidate_terminal WHERE acceptance_id=?',(acceptance_id,)).fetchone()
        if prior:
            if prior[0]!=status:raise ValueError('Terminal transition conflict')
            db.commit();return status
        if db.execute('SELECT 1 FROM pilot_candidate_cancellations WHERE acceptance_id=?',(acceptance_id,)).fetchone():
            raise ValueError('Already cancelled')
        deadline=datetime.fromisoformat(db.execute('SELECT expires_at FROM pilot_candidate_deadlines WHERE acceptance_id=?',(acceptance_id,)).fetchone()[0])
        if (status=='expired' and instant<deadline) or (status=='completed' and instant>=deadline):
            raise ValueError('Deadline does not permit transition')
        if status=='completed':
            db.execute('''INSERT OR IGNORE INTO pilot_candidate_exposures SELECT owner_id,identity
                FROM pilot_candidate_question_reservations WHERE acceptance_id=?''',(acceptance_id,))
        db.execute('INSERT INTO pilot_candidate_terminal VALUES(?,?)',(acceptance_id,status))
        db.execute('DELETE FROM pilot_candidate_budget_reservations WHERE acceptance_id=?',(acceptance_id,))
        db.execute('DELETE FROM pilot_candidate_question_reservations WHERE acceptance_id=?',(acceptance_id,))
        db.commit();return status
    except Exception:
        db.rollback();raise


def record_exposure(db,acceptance_id,actor_id,identity):
    if db.in_transaction:raise ValueError('Dedicated transaction required')
    try:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('''SELECT 1 FROM pilot_candidate_question_reservations
          WHERE acceptance_id=? AND owner_id=? AND identity=?''',(acceptance_id,actor_id,identity)).fetchone()
        if not row:raise ValueError('Question not reserved by this user')
        db.execute('INSERT OR IGNORE INTO pilot_candidate_exposures VALUES(?,?)',(actor_id,identity))
        db.commit()
    except Exception:
        db.rollback();raise


def expire_due(db,*,now=None,limit=100):
    """Explicit experimental sweep, not registered as a production worker."""
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError('Invalid sweep limit')
    if db.in_transaction:raise ValueError('Dedicated transaction required')
    instant=now or datetime.now(timezone.utc)
    if instant.tzinfo is None:raise ValueError('Timezone required')
    candidates=db.execute('''SELECT a.id,a.owner_id,d.expires_at FROM pilot_candidate_acceptances a
       JOIN pilot_candidate_deadlines d ON d.acceptance_id=a.id
       WHERE NOT EXISTS(SELECT 1 FROM pilot_candidate_terminal t WHERE t.acceptance_id=a.id)
       AND NOT EXISTS(SELECT 1 FROM pilot_candidate_cancellations c WHERE c.acceptance_id=a.id)
       ORDER BY d.expires_at,a.id''').fetchall()
    expired=[]
    for ident,owner,deadline in candidates:
        if datetime.fromisoformat(deadline)>instant:continue
        if len(expired)>=limit:break
        try:
            finish(db,ident,owner,'expired',now=instant)
        except ValueError:
            # A concurrent completion/cancellation may have won. Other errors
            # must not silently disappear.
            closed=db.execute('''SELECT 1 FROM pilot_candidate_terminal WHERE acceptance_id=?
               UNION ALL SELECT 1 FROM pilot_candidate_cancellations WHERE acceptance_id=?''',(ident,ident)).fetchone()
            if not closed:raise
            continue
        expired.append(ident)
    return expired
