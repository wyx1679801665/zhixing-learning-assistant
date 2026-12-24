import importlib.util
from pathlib import Path
import pytest
from app.services.quality_candidate_acceptance import create,accept,cancel
from app.services.quality_candidate_acceptance import finish,record_exposure
from datetime import datetime,timezone,timedelta

spec=importlib.util.spec_from_file_location('acceptance_fixture',Path(__file__).with_name('test_quality_candidate_acceptance.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_cancel_releases_reservations_but_preserves_history_and_exposure():
    db,values=module.setup()
    try:
        candidate=create(db,values);accepted=accept(db,candidate,values,'first')
        with pytest.raises(ValueError):cancel(db,accepted,'other')
        assert db.execute('SELECT count(*) FROM pilot_candidate_question_reservations').fetchone()[0]==3
        cancel(db,accepted,'student');cancel(db,accepted,'student')
        assert db.execute('SELECT count(*) FROM pilot_candidate_question_reservations').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM pilot_candidate_budget_reservations').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM pilot_candidate_acceptances').fetchone()[0]==1
        values['exposed_identities']=['retest']
        with pytest.raises(ValueError):create(db,values)
        assert values['exposed_identities']==['retest']
    finally:db.close()


def test_cancel_allows_new_unexposed_candidate_without_reactivating_old():
    db,values=module.setup()
    try:
        first=create(db,values);accepted=accept(db,first,values,'first')
        cancel(db,accepted,'student')
        second=create(db,values);new=accept(db,second,values,'second')
        assert new!=accepted
        assert db.execute('SELECT count(*) FROM pilot_candidate_question_reservations').fetchone()[0]==3
        # Retry returns the historical acceptance only, not fresh reservations.
        assert accept(db,first,values,'first')==accepted
        with pytest.raises(ValueError):accept(db,first,values,'new-key')
        assert db.execute('SELECT count(*) FROM pilot_candidate_question_reservations').fetchone()[0]==3
    finally:db.close()


def test_user_reservations_and_cancellation_are_isolated():
    from copy import deepcopy
    db,values=module.setup()
    try:
        one=accept(db,create(db,values),values,'one')
        other=deepcopy(values);other['owner_id']=other['actor_id']='other'
        for prior in other['prerequisites']:prior['student_id']='other'
        two=accept(db,create(db,other),other,'two')
        with pytest.raises(ValueError):cancel(db,two,'student')
        cancel(db,one,'student')
        assert db.execute('SELECT owner_id,count(*) FROM pilot_candidate_question_reservations GROUP BY owner_id').fetchall()==[('other',3)]
    finally:db.close()


@pytest.mark.parametrize('terminal',['completed','expired'])
def test_terminal_release_preserves_recorded_exposure(terminal):
    db,values=module.setup()
    try:
        ident=accept(db,create(db,values),values,'request')
        record_exposure(db,ident,'student','retest')
        with pytest.raises(ValueError):record_exposure(db,ident,'other','practice')
        if terminal=='expired':
            with pytest.raises(ValueError):finish(db,ident,'student','expired')
        instant=datetime.now(timezone.utc)+(timedelta(hours=1) if terminal=='expired' else timedelta())
        finish(db,ident,'student',terminal,now=instant)
        finish(db,ident,'student',terminal,now=instant)
        assert db.execute('SELECT count(*) FROM pilot_candidate_question_reservations').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM pilot_candidate_budget_reservations').fetchone()[0]==0
        assert db.execute("SELECT count(*) FROM pilot_candidate_exposures WHERE identity='retest'").fetchone()[0]==1
        with pytest.raises(ValueError):create(db,values)
        with pytest.raises(ValueError):cancel(db,ident,'student')
    finally:db.close()
