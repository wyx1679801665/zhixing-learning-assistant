"""Windows service data selection. Switch only after the restored instance starts."""
from pathlib import Path
from contextlib import closing
import json,os,re,sqlite3,shutil,sys


def select_instance(check):
    base=Path(os.environ['ZHIXING_DATA']).resolve()
    os.environ['ZHIXING_INSTANCE']=str(base)
    base.mkdir(exist_ok=True,parents=True)
    operations=base.parent/(base.name+'-operations')
    lock=(base/'.service.lock').open('a+b')
    try:
        if os.name=='nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError:raise SystemExit('数据目录已有运行实例，请先退出原来的知行服务')
    pending=operations/'next.json'
    active=operations/'active.json'
    marker=pending if pending.exists() and not check else active
    if marker.exists():
        generation=json.loads(marker.read_text(encoding='utf8'))
        if not re.fullmatch('[a-f0-9]{32}',generation):raise SystemExit('恢复目录标识无效')
        dest=operations/'restored'/generation
        db=dest/'zhixing.db'
        if db.resolve()!=db or not db.is_file():raise SystemExit('恢复文件缺失，原库仍然保留')
        with closing(sqlite3.connect(db)) as c:
            if c.execute('PRAGMA quick_check').fetchone()[0]!='ok' or c.execute('PRAGMA foreign_key_check').fetchone():
                raise SystemExit('恢复文件检查失败')
        os.environ['ZHIXING_DATA']=str(dest)
    return lock, (pending if marker==pending else None)


def initialize_models(root,folder):
    """Seed an independent model directory once per selected installation component."""
    src=root/'models'
    if not src.exists():return
    for name in ('embeddings','whisper-tiny'):
        target=folder/name
        if not (src/name).exists() or (folder/('.seeded-'+name)).exists():continue
        folder.mkdir(exist_ok=True,parents=True)
        if not target.exists():
            import tempfile
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                shutil.copytree(src/name,Path(tmp)/name)
                (Path(tmp)/name).rename(target)
        (folder/('.seeded-'+name)).touch()
