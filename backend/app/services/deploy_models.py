"""Exact-file import/download for the two resource models. Never install executable code."""
from pathlib import Path
from contextlib import closing
import hashlib, json, shutil, threading, uuid, zipfile, io
import httpx
from app.core.security import fail
from app.services.vector_index import MODEL_DIR

PACKS=json.loads(Path(__file__).with_name('model_files.json').read_text(encoding='utf8'))
LABELS={'embeddings':'中文语义检索','whisper-tiny':'语音转写'}
LOCK=threading.Lock()
JOB={'state':'idle','percent':0}


def directory(name):
    if name not in PACKS:fail(404,'未知模型')
    MODEL_DIR.mkdir(parents=True,exist_ok=True)
    dest=MODEL_DIR.resolve()/name
    if dest.is_symlink() or dest.resolve()!=dest:
        fail(409,'不能使用重定向目录')
    return dest


def intact(folder,key,info,full):
    f=folder/key
    if not f.is_file() or f.resolve()!=f or f.stat().st_size!=info['size']:
        return False
    if not full:return True
    with f.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()==info['sha256']


def status(name,full=False):
    d=directory(name)
    files=PACKS[name]
    return dict(id=name,label=LABELS[name],size=sum(i['size'] for i in files.values()),
                ready=all(intact(d,k,v,full) for k,v in files.items()),exists=d.exists())


def source(name,key,info):
    if not info['url']:
        yield b'46fbe35fd4374a00fee7de77dfddaeb6dd6a2c59'
        return
    with httpx.stream('GET',info['url'],timeout=60,follow_redirects=True,trust_env=False) as r:
        r.raise_for_status()
        yield from r.iter_bytes(262144)


def install(name,archive=None):
    dest=directory(name)
    total=status(name)['size']
    if shutil.disk_usage(dest.parent).free<total+32*1024*1024:fail(409,'磁盘可用空间不足')
    files=PACKS[name]
    if archive and (len(archive.namelist())!=len(files) or set(archive.namelist())!=set(files)):
        fail(422,'请使用本平台导出的模型 ZIP')
    tmp=dest.parent/('.stage-'+uuid.uuid4().hex)
    tmp.mkdir()
    done=0
    try:
        for key,info in files.items():
            f=tmp/key
            f.parent.mkdir(parents=True,exist_ok=True)
            if archive and archive.getinfo(key).file_size!=info['size']:fail(422,'模型文件大小异常')
            with f.open('wb') as output:
                def copy(chunks):
                    nonlocal done
                    for chunk in chunks:
                        if output.tell()+len(chunk)>info['size']:fail(422,'模型大小超出清单')
                        output.write(chunk)
                        done+=len(chunk)
                        JOB['percent']=min(99,int(done*100/total))
                if archive:
                    with archive.open(key) as inp:copy(iter(lambda:inp.read(262144),b''))
                else:copy(source(name,key,info))
            if not intact(tmp,key,info,True):fail(422,'校验未通过，原模型保持不变')
        for key in files:
            target=dest/key
            if target.resolve()!=target:fail(409,'模型路径异常')
        # Keep existing versions, user files and downloads outside the pinned list untouched.
        for key in files:
            target=dest/key
            target.parent.mkdir(parents=True,exist_ok=True)
            (tmp/key).replace(target)
        JOB.update(state='done',percent=100)
    finally:
        if tmp.resolve().parent==dest.parent and tmp.name.startswith('.stage-'):
            shutil.rmtree(tmp,ignore_errors=True)


def download(name):
    directory(name)
    if not LOCK.acquire(False):fail(409,'请等待当前模型操作结束')
    JOB.update(state='running',name=name,percent=0)
    def work():
        try:install(name)
        except Exception:JOB.update(state='failed')
        finally:LOCK.release()
    threading.Thread(target=work,daemon=True).start()


def offline(name,stream):
    directory(name)
    if not LOCK.acquire(False):fail(409,'已有模型操作进行中')
    JOB.update(state='running',name=name,percent=0)
    try:
        with zipfile.ZipFile(stream) as archive:install(name,archive)
    except (OSError,RuntimeError,zipfile.BadZipFile,ValueError):
        fail(422,'模型包不可读或写入失败，请检查文件与磁盘')
    finally:
        if JOB['state']=='running':JOB.update(state='failed')
        LOCK.release()


def remove(name):
    with LOCK:
        dest=directory(name)
        if not status(name,True)['ready']:fail(409,'文件不完整或版本不同，请先校验或重新导入')
        for key in PACKS[name]:
            (dest/key).unlink()
        JOB.update(state='idle',percent=0)


def export(name,stream):
    with LOCK:
        if not status(name,True)['ready']:fail(409,'请先安装完整模型')
        with zipfile.ZipFile(stream,'w') as archive:
            for key in PACKS[name]:archive.write(directory(name)/key,key)
        stream.seek(0)
