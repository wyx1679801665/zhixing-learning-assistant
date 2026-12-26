from app.core.db import DATA, transaction, one
from app.services import deploy_backup as bk, deploy_models as models
from test_platform import P
import pytest,json,io,zipfile,hashlib


A=P+'/admin/deployment'


@pytest.fixture(autouse=True)
def isolated(tmp_path,monkeypatch):
    monkeypatch.setattr(bk,'ROOT',tmp_path/'ops')
    monkeypatch.setattr(bk,'BACKUPS',bk.ROOT/'backups')
    monkeypatch.setattr(models,'MODEL_DIR',tmp_path/'models')
    monkeypatch.setattr(bk,'_next_check',float('inf'))


def test_content(clients):
    a=clients['admin']
    for u in ['student','teacher']:
        assert clients[u].get(A).status_code==403
    assert a.get(A,headers={'X-Real-IP':'127.0.0.1'}).status_code==403
    assert a.get(A).status_code==200
    for n in (2,0):
        r=a.post(A+'/samples',json={'ids':['rag','ds']})
        assert r.status_code==200,r.text
        assert len(r.json()['created'])==n
    listed=clients['teacher'].get(P+'/school-courses?status=reusable').json()
    assert listed['total']==2
    oid=listed['items'][0]['id']
    r=a.get(A+'/courses/'+oid)
    assert r.status_code==200,r.text
    doc=r.json()
    assert 'owner_id' not in r.text and 'storage_key' not in r.text
    assert any(l['videos'] for c in doc['course']['chapters'] for l in c['lessons'])
    def upload():return a.post(A+'/courses',files={'file':('course.json',json.dumps(doc))})
    assert upload().status_code==409
    doc['course']['title']='重新导入的课程'
    assert upload().status_code==200
    assert clients['teacher'].get(P+'/school-courses').json()['total']==2
    assert a.post(A+'/foundations').json()['created_questions']==36
    assert a.post(A+'/foundations').json()['already_imported']


def test_restore_and_rotation(clients):
    a=clients['admin']
    assert a.put(A+'/schedule',json=dict(keep=1,hour=0,enabled=True)).is_success
    ident=a.post(A+'/backups').json()['id']
    path=A+'/backups/'+ident
    assert a.post(path+'/verify').is_success
    assert a.post(path+'/restore').json()['restart']
    assert a.get(A).json()['pending']
    assert a.delete(A+'/pending').is_success
    assert not a.get(A).json()['pending']
    manifest=bk.BACKUPS/ident/'manifest.json'
    m=json.loads(manifest.read_text(encoding='utf8'))
    m['database_sha256']='0'*64
    manifest.write_text(json.dumps(m),encoding='utf8')
    assert a.post(path+'/restore').status_code==422
    assert not (bk.ROOT/'next.json').exists()
    old=bk.create('daily')
    (bk.BACKUPS/old).rename(bk.BACKUPS/'daily-20000101-020000-abcdef00')
    bk.periodic(True)
    bk.periodic(True)
    assert len([x for x in bk.entries() if x['kind']=='daily'])==1
    assert (bk.BACKUPS/ident).exists()


def test_models(clients,monkeypatch):
    a=clients['admin']
    path=A+'/models/whisper-tiny'
    monkeypatch.setitem(models.PACKS,'whisper-tiny',{'file.bin':dict(size=3,sha256=hashlib.sha256(b'abc').hexdigest())})
    def send(key,data):
        files=io.BytesIO()
        with zipfile.ZipFile(files,'w') as z:z.writestr(key,data)
        return a.post(path+'/import',files={'file':('offline.zip',files.getvalue())})
    assert send('../secret',b'abc').status_code==422
    assert send('file.bin',b'abc').is_success
    assert send('file.bin',b'bad').status_code==422
    assert a.get(path+'/export').is_success
    assert a.delete(path).is_success
    assert not models.status('whisper-tiny')['ready']
    assert not (models.MODEL_DIR/'secret').exists()
