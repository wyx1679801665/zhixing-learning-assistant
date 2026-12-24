import importlib.util
import sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime,timezone,timedelta
import pytest
from app.services.quality_candidate_acceptance import create,accept,finish,expire_due,record_exposure

spec=importlib.util.spec_from_file_location('concurrency_fixture',Path(__file__).with_name('test_quality_candidate_concurrency.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def prepare(path):
    module.prepare(path)
    with sqlite3.connect(path) as db:
        ident=accept(db,create(db,module.loader),module.loader,'request')
        record_exposure(db,ident,'student','retest')
    return ident


def test_sweep_only_expires_due_once_and_keeps_exposure(tmp_path):
    path=tmp_path/'trial.db';ident=prepare(path)
    with sqlite3.connect(path) as db:
        assert expire_due(db)==[]
        later=datetime.now(timezone.utc)+timedelta(hours=1)
        assert expire_due(db,now=later)==[ident]
        assert expire_due(db,now=later)==[]
        assert db.execute('SELECT count(*) FROM pilot_candidate_exposures').fetchone()[0]==1
        assert db.execute('SELECT count(*) FROM pilot_candidate_budget_reservations').fetchone()[0]==0


@pytest.mark.parametrize('competitor',['completed','sweep'])
def test_terminal_race_is_single_and_resources_are_not_duplicated(tmp_path,competitor):
    path=tmp_path/'trial.db';ident=prepare(path);ready=Barrier(2)
    early=datetime.now(timezone.utc);late=early+timedelta(hours=1)
    def worker(which):
        with sqlite3.connect(path,timeout=10) as db:
            ready.wait(timeout=10)
            try:
                if which=='sweep':return expire_due(db,now=late)
                return finish(db,ident,'student','completed',now=early)
            except ValueError:return 'lost_terminal_race'
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(worker,['sweep',competitor]))
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT count(*) FROM pilot_candidate_terminal').fetchone()[0]==1
        assert db.execute('SELECT count(*) FROM pilot_candidate_question_reservations').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM pilot_candidate_budget_reservations').fetchone()[0]==0
        assert db.execute("SELECT count(*) FROM pilot_candidate_exposures WHERE identity='retest'").fetchone()[0]==1
        assert db.execute('SELECT count(*) FROM pilot_candidate_acceptances').fetchone()[0]==1
