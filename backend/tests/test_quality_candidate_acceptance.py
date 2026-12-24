import importlib.util
from pathlib import Path
import pytest
from app.services.quality_candidate_acceptance import initialize,create,accept

# Reuse the isolated ledger fixture; it contains only synthetic test records.
spec=importlib.util.spec_from_file_location('candidate_fixture',Path(__file__).with_name('test_quality_candidate_ledger_integration.py'))
fixture_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture_module)


def setup():
    db,values=fixture_module.fixture();db.commit();initialize(db)
    return db,values


def test_acceptance_is_idempotent_and_key_cannot_target_another_candidate():
    db,values=setup()
    try:
        one=create(db,values);two=create(db,values)
        accepted=accept(db,one,values,'request-one')
        assert accept(db,one,values,'request-one')==accepted
        assert accept(db,one,values,'request-two')==accepted
        with pytest.raises(ValueError):accept(db,two,values,'request-one')
        with pytest.raises(ValueError):accept(db,two,values,'request-two')
        assert db.execute('SELECT count(*) FROM pilot_candidate_acceptances').fetchone()[0]==1
    finally:db.close()


@pytest.mark.parametrize('change',['budget','owner','exposure','content','evidence'])
def test_changed_snapshot_rolls_back_acceptance(change):
    db,values=setup()
    try:
        ident=create(db,values)
        if change=='budget':values['budget_minutes']=29
        elif change=='owner':values['actor_id']='other'
        elif change=='exposure':values['exposed_identities']=['retest']
        elif change=='content':values['materials'][0]['content']+='changed'
        else:values['diagnosis_complete']=False
        with pytest.raises(ValueError):accept(db,ident,values,'request')
        assert db.execute('SELECT count(*) FROM pilot_candidate_acceptances').fetchone()[0]==0
        assert not db.in_transaction
    finally:db.close()
