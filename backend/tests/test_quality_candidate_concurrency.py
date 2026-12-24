import importlib.util
import json
import sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest
from app.services.quality_candidate_acceptance import create,accept

spec=importlib.util.spec_from_file_location('acceptance_fixture',Path(__file__).with_name('test_quality_candidate_acceptance.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def prepare(path):
    original,values=module.setup()
    with sqlite3.connect(path) as db:
        original.backup(db)
        db.execute('CREATE TABLE trusted_candidate_state(owner_id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
        db.execute('INSERT INTO trusted_candidate_state VALUES(?,?)',('student',json.dumps(values)))
    original.close()


def loader(db):
    assert db.in_transaction
    row=db.execute('SELECT payload FROM trusted_candidate_state WHERE owner_id=?',('student',)).fetchone()
    if not row:raise ValueError('Trusted goal state missing')
    return json.loads(row[0])


@pytest.mark.parametrize('keys',[('same','same'),('first','second')])
def test_two_connections_accept_only_once(tmp_path,keys):
    path=tmp_path/'experiment.db';prepare(path)
    with sqlite3.connect(path) as db:ident=create(db,loader)
    ready=Barrier(2)
    def worker(key):
        with sqlite3.connect(path,timeout=10) as db:
            ready.wait(timeout=10)
            return accept(db,ident,loader,key)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(worker,keys))
    assert results[0]==results[1]
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT count(*) FROM pilot_candidate_acceptances').fetchone()[0]==1
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'


def test_state_is_reloaded_inside_accept_transaction(tmp_path):
    path=tmp_path/'experiment.db';prepare(path)
    with sqlite3.connect(path) as db:ident=create(db,loader)
    with sqlite3.connect(path) as writer:
        data=json.loads(writer.execute('SELECT payload FROM trusted_candidate_state').fetchone()[0])
        data['exposed_identities']=['retest']
        writer.execute('UPDATE trusted_candidate_state SET payload=?',(json.dumps(data),))
    with sqlite3.connect(path) as db:
        with pytest.raises(ValueError):accept(db,ident,loader,'request')
        assert db.execute('SELECT count(*) FROM pilot_candidate_acceptances').fetchone()[0]==0


@pytest.mark.parametrize('budget',[30,100])
def test_distinct_candidates_cannot_double_reserve_budget_or_questions(tmp_path,budget):
    path=tmp_path/'experiment.db';prepare(path)
    with sqlite3.connect(path) as db:
        payload=json.loads(db.execute('SELECT payload FROM trusted_candidate_state').fetchone()[0])
        payload['budget_minutes']=budget
        db.execute('UPDATE trusted_candidate_state SET payload=?',(json.dumps(payload),))
    with sqlite3.connect(path) as db:
        candidates=[create(db,loader),create(db,loader)]
    ready=Barrier(2)
    def worker(pair):
        ident,key=pair
        with sqlite3.connect(path,timeout=10) as db:
            ready.wait(timeout=10)
            try:return accept(db,ident,loader,key)
            except ValueError:return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(worker,zip(candidates,('first','second'))))
    assert sum(r is not None for r in results)==1
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT count(*) FROM pilot_candidate_acceptances').fetchone()[0]==1
        assert db.execute('SELECT SUM(minutes) FROM pilot_candidate_budget_reservations').fetchone()[0]==20
        assert db.execute('SELECT count(*) FROM pilot_candidate_question_reservations').fetchone()[0]==3
        assert db.execute('SELECT count(*) FROM pilot_candidate_request_keys').fetchone()[0]==1
