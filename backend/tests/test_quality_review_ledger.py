import sqlite3
import pytest
from app.services.quality_review_ledger import initialize,append_review,latest_review,CHECKS


def setup():
    db=sqlite3.connect(':memory:');initialize(db)
    db.execute("INSERT INTO pilot_review_actors VALUES('teacher','teacher',1)")
    db.execute("INSERT INTO pilot_review_actors VALUES('student','student',1)")
    return db


def record(db,**changes):
    values=dict(actor_id='teacher',version_id='v1',content_sha256='a'*64,
                checks={k:True for k in CHECKS},evidence='Synthetic test evidence only, not an official approval.')
    values.update(changes);return append_review(db,**values)


def test_append_only_and_latest_rejection_supersedes_pass():
    with setup() as db:
        ident=record(db)
        assert latest_review(db,'v1','a'*64)['approved']
        for sql in ('UPDATE pilot_review_ledger SET evidence=\'changed\'', 'DELETE FROM pilot_review_ledger'):
            with pytest.raises(sqlite3.IntegrityError):db.execute(sql)
        record(db,checks={k:False for k in CHECKS})
        assert latest_review(db,'v1','a'*64)['approved'] is False
        assert db.execute('SELECT count(*) FROM pilot_review_ledger').fetchone()[0]==2
        assert latest_review(db,'v1','b'*64) is None


@pytest.mark.parametrize('changes',[{'actor_id':'student'},{'content_sha256':'bad'},{'checks':{}},{'evidence':'short'}])
def test_invalid_review_is_not_written(changes):
    with setup() as db:
        with pytest.raises(ValueError):record(db,**changes)
        assert db.execute('SELECT count(*) FROM pilot_review_ledger').fetchone()[0]==0


def test_changed_hash_and_disabled_reviewer_do_not_fall_back():
    with setup() as db:
        record(db);record(db,content_sha256='b'*64)
        assert latest_review(db,'v1','a'*64) is None
        db.execute("UPDATE pilot_review_actors SET active=0 WHERE id='teacher'")
        assert latest_review(db,'v1','b'*64) is None
