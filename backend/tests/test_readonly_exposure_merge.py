import importlib.util
import sqlite3
from pathlib import Path

spec=importlib.util.spec_from_file_location('exposure_audit',Path(__file__).resolve().parents[2]/'scripts/audit_exposure_history.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def database(path):
    with sqlite3.connect(path) as db:
        db.executescript('''CREATE TABLE diagnoses(student_id TEXT,questions TEXT);
        CREATE TABLE assessment_sessions(student_id TEXT,questions TEXT,attempt_id TEXT);
        CREATE TABLE learning_assessments(id TEXT,student_id TEXT);
        CREATE TABLE learning_assessment_items(assessment_id TEXT,snapshot TEXT);
        CREATE TABLE tasks(id TEXT,questions TEXT);CREATE TABLE assignments(task_id TEXT,student_id TEXT);
        CREATE TABLE path_assessments(attempt_id TEXT,path_id TEXT,item_id TEXT);
        CREATE TABLE attempts(id TEXT,student_id TEXT);
        CREATE TABLE path_question_bank(path_id TEXT,item_id TEXT,questions TEXT);
        CREATE TABLE question_exposures(student_id TEXT,identity TEXT);
        INSERT INTO diagnoses VALUES('one','[{"prompt":"Historical question","question_id":"stable"}]');
        INSERT INTO diagnoses VALUES('two','[{"prompt":"Private other question"}]');
        INSERT INTO question_exposures VALUES('one','already-recorded');''')


def test_merge_is_readonly_and_user_scoped(tmp_path):
    path=tmp_path/'test.db';database(path);before=path.read_bytes()
    r=module.inspect(path,'one',include_identities=True)
    assert set(r['merged_identities'])=={'already-recorded','prompt:historicalquestion','stable'}
    assert r['history_status']=='merged_verified_snapshots_only'
    assert path.read_bytes()==before
    assert 'merged_identities' not in module.inspect(path)


def test_bad_history_blocks_without_importing_another_users_errors(tmp_path):
    path=tmp_path/'test.db';database(path)
    with sqlite3.connect(path) as db:db.execute("INSERT INTO diagnoses VALUES('two','malformed')")
    assert module.inspect(path,'one',include_identities=True)['history_status']!='blocked'
    assert module.inspect(path,'two',include_identities=True)['history_status']=='blocked'


def test_missing_frozen_legacy_question_blocks(tmp_path):
    path=tmp_path/'test.db';database(path)
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO attempts VALUES('attempt','one')")
        db.execute("INSERT INTO path_assessments VALUES('attempt','path','item')")
    assert module.inspect(path,'one',include_identities=True)['history_status']=='blocked'
