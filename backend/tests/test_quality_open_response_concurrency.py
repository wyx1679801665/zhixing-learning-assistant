import importlib.util,json,sqlite3
from pathlib import Path
from threading import Barrier
from concurrent.futures import ThreadPoolExecutor
import pytest
from app.services.quality_open_response_store import grade

spec=importlib.util.spec_from_file_location('grading_fixture',Path(__file__).with_name('test_quality_open_response_store.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


@pytest.mark.parametrize('same_key',[True,False])
def test_concurrent_scoring_uses_one_expected_version(tmp_path,same_key):
    path=tmp_path/'grading.db';source=module.fixture()
    with sqlite3.connect(path) as db:source.backup(db)
    source.close();ready=Barrier(2)
    def worker(key):
        with sqlite3.connect(path,timeout=10) as db:
            ready.wait(timeout=10)
            try:return grade(db,'submission','teacher',{'coverage':{'score':8,'evidence':'Synthetic feedback'}},0,request_key=key)
            except ValueError:return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(worker,('same','same' if same_key else 'other')))
    if same_key:assert results[0]==results[1]
    else:assert sum(r is not None for r in results)==1
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT count(*) FROM pilot_open_grades').fetchone()[0]==1
        assert db.execute('SELECT count(*) FROM pilot_open_grade_requests').fetchone()[0]==1
        result=json.loads(db.execute('SELECT result FROM pilot_open_grades').fetchone()[0])
        assert result['reviewed_at'].endswith('+00:00')


def test_reused_key_with_changed_score_is_rejected():
    db=module.fixture()
    try:
        grade(db,'submission','teacher',{'coverage':{'score':8,'evidence':'Synthetic feedback'}},0,request_key='key')
        with pytest.raises(ValueError):grade(db,'submission','teacher',{'coverage':{'score':7,'evidence':'Changed feedback'}},0,request_key='key')
        assert db.execute('SELECT count(*) FROM pilot_open_grades').fetchone()[0]==1
    finally:db.close()
