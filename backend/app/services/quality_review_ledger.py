"""Experimental SQLite review ledger; not production authentication or API."""
import json
import re
from datetime import datetime, timezone
from uuid import uuid4

CHECKS = {'correctness','coverage','no_answer_leak','alignment','teaching_support'}


def initialize(db):
    db.executescript('''
      CREATE TABLE pilot_review_actors(id TEXT PRIMARY KEY,role TEXT NOT NULL,active INTEGER NOT NULL);
      CREATE TABLE pilot_review_ledger(
        sequence INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT NOT NULL UNIQUE,
        version_id TEXT NOT NULL,content_sha256 TEXT NOT NULL,
        actor_id TEXT NOT NULL REFERENCES pilot_review_actors(id),
        checks_json TEXT NOT NULL,evidence TEXT NOT NULL,created_at TEXT NOT NULL);
      CREATE TRIGGER pilot_review_no_update BEFORE UPDATE ON pilot_review_ledger
      BEGIN SELECT RAISE(ABORT,'Review records are append-only'); END;
      CREATE TRIGGER pilot_review_no_delete BEFORE DELETE ON pilot_review_ledger
      BEGIN SELECT RAISE(ABORT,'Review records are append-only'); END;
    ''')


def append_review(db, *, actor_id, version_id, content_sha256, checks, evidence):
    actor=db.execute('SELECT role,active FROM pilot_review_actors WHERE id=?',(actor_id,)).fetchone()
    if not actor or actor[0] not in ('teacher','admin') or actor[1]!=1:
        raise ValueError('Active teacher or administrator required')
    if not isinstance(version_id,str) or not version_id.strip():
        raise ValueError('Version required')
    if not isinstance(content_sha256,str) or not re.fullmatch('[0-9a-f]{64}',content_sha256):
        raise ValueError('SHA-256 required')
    if not isinstance(checks,dict) or set(checks)!=CHECKS or any(type(v) is not bool for v in checks.values()):
        raise ValueError('All five explicit review checks required')
    if not isinstance(evidence,str) or not 10<=len(evidence.strip())<=4000:
        raise ValueError('Review evidence required')
    ident=uuid4().hex
    db.execute('''INSERT INTO pilot_review_ledger(id,version_id,content_sha256,actor_id,checks_json,evidence,created_at)
        VALUES(?,?,?,?,?,?,?)''',(ident,version_id,content_sha256,actor_id,json.dumps(checks,sort_keys=True),
                                 evidence.strip(),datetime.now(timezone.utc).isoformat()))
    return ident


def latest_review(db,version_id,content_sha256):
    row=db.execute('''SELECT r.id,r.content_sha256,r.checks_json,r.actor_id,u.role,u.active
      FROM pilot_review_ledger r JOIN pilot_review_actors u ON u.id=r.actor_id
      WHERE r.version_id=? ORDER BY r.sequence DESC LIMIT 1''',(version_id,)).fetchone()
    if not row or row[1]!=content_sha256 or row[4] not in ('teacher','admin') or row[5]!=1:
        return None
    checks=json.loads(row[2])
    return {'id':row[0],'content_sha256':row[1],'reviewer_id':row[3],
            'approved':set(checks)==CHECKS and all(v is True for v in checks.values()),
            'formal_path_eligible':False}


def load_current_reviews(db,items):
    """Resolve current ledger evidence for exact item bytes; no cached approvals."""
    from hashlib import sha256
    result={}
    versions=set()
    for item in items:
        version=item['version_id']
        if version in versions:
            raise ValueError('Duplicate version identity')
        versions.add(version)
        digest=sha256(item['content'].encode('utf-8')).hexdigest()
        review=latest_review(db,version,digest)
        if review is not None:
            result[version]=review
    return result
