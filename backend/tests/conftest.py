import os,tempfile
from pathlib import Path
test_root=Path(__file__).resolve().parents[1]/'data'/'tests'
test_root.mkdir(parents=True,exist_ok=True)
os.environ['ZHIXING_DATA']=tempfile.mkdtemp(prefix='run-',dir=test_root)
import pytest
from fastapi.testclient import TestClient
from app.cli import migrate
from app.main import app
from app.core.db import DATA,engine,transaction,insert,run,uid,now
from app.core.security import password

@pytest.fixture(autouse=True)
def clean():
    # Append-only curriculum history is protected by triggers, so recreate the
    # isolated test database instead of deleting rows between tests.
    engine.dispose()
    database=DATA/'zhixing.db'
    for suffix in ('','-wal','-shm'):
        database.with_name(database.name+suffix).unlink(missing_ok=True)
    migrate()
    with transaction() as db:
        for name,role in [('admin','admin'),('teacher','teacher'),('teacher2','teacher'),('student','student'),('student2','student')]:
            insert(db,'users',id=name,username=name,name=name,role=role,password_hash=password('TestPassword123!'),must_change=0,created_at=now())
            if role=='student': insert(db,'budgets',user_id=name)
    yield

@pytest.fixture
def clients():
    clients={}
    for name in ('admin','teacher','teacher2','student','student2'):
        client=TestClient(app)
        r=client.post('/api/v1/auth/login',json={'username':name,'password':'TestPassword123!'})
        assert r.status_code==200,r.text
        clients[name]=client
    yield clients
    for c in clients.values(): c.close()

