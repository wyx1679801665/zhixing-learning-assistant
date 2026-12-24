"""Exercise both histories in a new interpreter, never alter an operator database."""
import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.parametrize("history", ["main", "local"])
def test_unified_upgrade(tmp_path, history):
    code = """
import sys
from alembic import command
from alembic.config import Config
from app.core.db import engine
cfg=Config('alembic.ini')
command.upgrade(cfg,'0031')
with engine.begin() as db:
    db.exec_driver_sql("INSERT INTO users(id,name,username,role,password_hash,created_at) VALUES ('test','test','test','student','unused','now')")
    db.exec_driver_sql("INSERT INTO discovery_drafts VALUES ('d','test','req','test','now','draft',1,'{}')")
if sys.argv[1]=='local':
    command.upgrade(cfg,'0031_unify')
    with engine.begin() as db:
        # Reconstruct the other 0031 schema on this disposable fixture only.
        for tab in ('discovery_drafts','project_reviews','project_submissions','course_reviewers'):
            db.exec_driver_sql('DROP TABLE '+tab)
        db.exec_driver_sql("UPDATE alembic_version SET version_num='0031'")
    command.upgrade(cfg,'0049')
    command.upgrade(cfg,'0052_course_video')
command.upgrade(cfg,'head')
command.upgrade(cfg,'head')
with engine.connect() as db:
    q=db.exec_driver_sql
    assert q('SELECT version_num FROM alembic_version').scalar()=='0053_unified'
    assert q("SELECT username FROM users WHERE id='test'").scalar()=='test'
    if sys.argv[1]=='main':
        assert q("SELECT request_key FROM discovery_drafts WHERE id='d'").scalar()=='req'
    tables=set(q("SELECT name FROM sqlite_master WHERE type='table'").scalars())
    assert {'course_reviewers','discovery_drafts','project_reviews','project_submissions',
            'curriculum_dependency_items','tutor_runs','project_deliveries','course_offerings',
            'lesson_extensions','offering_video_progress'} <= tables
    assert q("pragma integrity_check").scalar()=='ok'
    assert not q("pragma foreign_key_check").all()
"""
    subprocess.run(
        [sys.executable, "-c", code, history],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "ZHIXING_DATA": str(tmp_path)},
        check=True,
    )
