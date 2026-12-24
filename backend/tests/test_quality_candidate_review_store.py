import sqlite3
from app.services.quality_candidate_review_store import load_reviews


def test_experimental_store_only_loads_current_active_teacher_records():
    with sqlite3.connect(':memory:') as db:
        db.executescript('''CREATE TABLE pilot_candidate_reviewers(id TEXT,role TEXT,active INTEGER);
          CREATE TABLE pilot_candidate_reviews(version_id TEXT,content_sha256 TEXT,reviewer_id TEXT,
          approved INTEGER,current INTEGER,reviewed_at TEXT);
          INSERT INTO pilot_candidate_reviewers VALUES('teacher','teacher',1),('student','student',1),('disabled','teacher',0);
          INSERT INTO pilot_candidate_reviews VALUES
          ('ok','hash','teacher',1,1,'date'),('student','hash','student',1,1,'date'),
          ('disabled','hash','disabled',1,1,'date'),('stale','hash','teacher',1,0,'date'),
          ('undated','hash','teacher',1,1,NULL),('pending','hash','teacher',0,1,'date'),
          ('duplicate','hash','teacher',1,1,'date'),('duplicate','other','teacher',1,1,'date');''')
        before=db.total_changes
        assert set(load_reviews(db))=={'ok'}
        assert db.total_changes==before
