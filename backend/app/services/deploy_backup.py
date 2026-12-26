"""Instance-scoped operations. Never replace the live database or reuse its sessions."""
from contextlib import closing
from datetime import datetime,date
from pathlib import Path
import json,os,re,shutil,sqlite3,threading,uuid,time

from app.core.db import DATA,transaction,one,audit
from app.core.security import fail
from app.cli import backup,restore

BASE=Path(os.environ.get('ZHIXING_INSTANCE',DATA)).resolve()
ROOT=BASE.parent/(BASE.name+'-operations')
BACKUPS=ROOT/'backups'
LOCK=threading.RLock()
NAME=re.compile(r'(manual|daily|upgrade|before-restore)-[0-9]{8}-[0-9]{6}-[a-f0-9]{8}')
_next_check=0


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name('.'+uuid.uuid4().hex)
    temp.write_text(json.dumps(value,ensure_ascii=False),encoding='utf8')
    temp.replace(path)


def policy():
    p=ROOT/'schedule.json'
    return json.loads(p.read_text(encoding='utf8')) if p.exists() else dict(enabled=False,keep=7,hour=2)


def stamp():
    return datetime.now().strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:8]


def valid_dir(p):
    if not p.is_dir() or p.is_symlink() or p.resolve()!=p.absolute():
        raise ValueError('无效目录')
    return p


def inspect(p):
    valid_dir(p)
    if {x.name for x in p.iterdir()}!={'manifest.json','zhixing.db','files'}:
        raise ValueError('备份结构不完整')
    valid_dir(p/'files')
    for item in [p/'manifest.json',p/'zhixing.db',*(p/'files').iterdir()]:
        if item.is_symlink() or not item.is_file() or item.resolve()!=item.absolute():
            raise ValueError('备份含无效文件')
    manifest=json.loads((p/'manifest.json').read_text(encoding='utf8'))
    if manifest.get('format_version')!=2 or not manifest.get('database_sha256'):
        raise ValueError('缺少校验清单')
    if any(not re.fullmatch(r'[A-Za-z0-9_.-]+',n) or n in ('.','..') for n in manifest['files']):
        raise ValueError('附件名称异常')
    return manifest


def entries():
    if not BACKUPS.exists():return []
    result=[]
    for folder in valid_dir(BACKUPS).iterdir():
        if not NAME.fullmatch(folder.name):continue
        try:
            info=inspect(folder)
            result.append(dict(id=folder.name,kind=folder.name.split('-20')[0],
                created=info['created_at'],files=len(info['files']),schema=info['schema_revision']))
        except (OSError,ValueError,KeyError,TypeError):
            result.append(dict(id=folder.name,kind='invalid',created='',files=0))
    return sorted(result,key=lambda x:x['created'],reverse=True)


def create(kind='manual',user=None):
    with LOCK:
        BACKUPS.mkdir(parents=True,exist_ok=True)
        valid_dir(BACKUPS)
        target=BACKUPS/(kind+'-'+stamp())
        stage=BACKUPS/('.building-'+uuid.uuid4().hex)
        backup(stage)
        inspect(stage)
        stage.rename(target)
        with transaction() as db:
            audit(db,user,'deployment_backup',target.name)
        return target.name


def periodic(force=False):
    global _next_check
    if not force and time.monotonic()<_next_check:return
    _next_check=time.monotonic()+60
    settings=policy()
    if not settings['enabled'] or datetime.now().hour<settings['hour']:return
    with LOCK:
        prefix='daily-'+date.today().strftime('%Y%m%d')+'-'
        if any(x['id'].startswith(prefix) and x['kind']=='daily' for x in entries()):return
        with transaction() as db:
            if not one(db,"SELECT 1 FROM users WHERE role='admin'"):return
        create('daily')
        for item in [x for x in entries() if x['kind']=='daily'][settings['keep']:]:
            target=BACKUPS/item['id']
            inspect(target)
            if target.resolve().parent==BACKUPS.resolve() and NAME.fullmatch(target.name):
                shutil.rmtree(target)


def prepare(name,user,activate=False):
    if not NAME.fullmatch(name):fail(422,'请选择备份列表中的项目')
    with LOCK:
        src=BACKUPS/name
        try:
            manifest=inspect(src)
            with transaction() as db:
                if one(db,'SELECT version_num FROM alembic_version')['version_num']!=manifest['schema_revision']:
                    fail(409,'数据库版本不同，请用离线迁移流程恢复')
            generation=uuid.uuid4().hex
            target=ROOT/'restored'/generation
            target.parent.mkdir(parents=True,exist_ok=True)
            valid_dir(target.parent)
            restore(src,target)
        except (SystemExit,OSError,ValueError,KeyError,TypeError,sqlite3.Error):
            fail(422,'备份校验未通过，请检查数据库、清单和附件')
        if not activate:
            valid_dir(target)
            if target.resolve().parent==(ROOT/'restored').resolve() and target.name==generation:
                shutil.rmtree(target)
            return {'verified':True}
        with closing(sqlite3.connect(target/'zhixing.db')) as db:
            if not db.execute("SELECT 1 FROM users WHERE role='admin' AND status='active'").fetchone():
                fail(409,'备份缺少正常管理员账号')
            db.execute('DELETE FROM sessions')
            db.commit()
        create('before-restore',user)
        write(ROOT/'next.json',generation)
        with transaction() as db:
            audit(db,user,'deployment_restore_staged',name)
        return {'verified':True,'restart':True}


def startup_backup():
    """One snapshot per application build before opening an existing same-schema data set."""
    from app.runtime_version import runtime_info
    flag=ROOT/'build.json'
    ident=runtime_info()['loaded_build_id']
    if flag.exists() and json.loads(flag.read_text())==ident:return
    with transaction() as db:
        existing=one(db,"SELECT 1 FROM users WHERE role='admin'")
    if existing:create('upgrade')
    write(flag,ident)
