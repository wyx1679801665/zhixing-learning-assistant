"""Deployment settings are local to a data directory, independent of learning records."""
import ctypes
from pathlib import Path
import os
import sqlite3
from contextvars import ContextVar
from contextlib import contextmanager
from datetime import date
from urllib.parse import urlsplit

from app.core.db import DATA
from app.core.security import fail

LOCAL = 'http://127.0.0.1:11434'
PROVIDERS = {
    'dashscope': ('DASHSCOPE_API_KEY', 'https://dashscope.aliyuncs.com/compatible-mode/v1'),
    'deepseek': ('DEEPSEEK_API_KEY', 'https://api.deepseek.com'),
    'openai': ('OPENAI_API_KEY', 'https://api.openai.com/v1'),
    'ollama': ('ZHIXING_LOCAL_OLLAMA', LOCAL),
}
trial = ContextVar('quick_trial',default=None)
actor = ContextVar('ai_request', default=None)


def protect(value, decrypt=False):
    if os.name != 'nt':
        fail(503, '安全保存仅支持 Windows，其他系统请使用服务环境变量')
    from ctypes import wintypes as w
    class Blob(ctypes.Structure):
        _fields_ = [('size', w.DWORD), ('data', ctypes.c_void_p)]
    buffer = ctypes.create_string_buffer(value)
    src = Blob(len(value), ctypes.addressof(buffer))
    dst = Blob()
    api = ctypes.windll.crypt32
    fn = api.CryptUnprotectData if decrypt else api.CryptProtectData
    if not fn(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):
        fail(503, '无法访问本机密钥，请使用原 Windows 账户或重新配置')
    try:
        return ctypes.string_at(dst.data, dst.size)
    finally:
        ctypes.memset(dst.data, 0, dst.size)
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(dst.data))


@contextmanager
def store():
    conn = sqlite3.connect(Path(os.environ.get('ZHIXING_INSTANCE', DATA)) / 'ai-runtime.sqlite', timeout=8)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            conn.execute('CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v BLOB)')
            conn.execute("""CREATE TABLE IF NOT EXISTS calls(
                day TEXT, actor TEXT, role TEXT, provider TEXT, model TEXT,
                tokens INTEGER, cost REAL, state TEXT)""")
            conn.execute('CREATE INDEX IF NOT EXISTS daily ON calls(day,actor)')
            yield conn
    finally:
        conn.close()


def get(k, default=None):
    with store() as db:
        row = db.execute('SELECT v FROM settings WHERE k=?',(k,)).fetchone()
        return row[0] if row else default


def put(k, value):
    with store() as db:
        if value is None:
            db.execute('DELETE FROM settings WHERE k=?',(k,))
        else:
            db.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(k,value))


def secret(name):
    candidate=trial.get()
    if candidate and candidate[0]==name:return candidate[1]
    if name == 'ZHIXING_LOCAL_OLLAMA':
        return 'local'
    if name == 'TAVILY_API_KEY' or name in [p[0] for p in PROVIDERS.values()]:
        saved = get(name)
        if saved:
            return protect(saved, True).decode()
    return os.getenv(name, '')


def ready(name):
    from fastapi import HTTPException
    try:
        return bool(secret(name))
    except HTTPException:
        return False


def provider(config):
    if config['endpoint'] == LOCAL:
        return 'ollama'
    host = urlsplit(config['endpoint']).hostname
    return {'api.openai.com':'openai','api.deepseek.com':'deepseek'}.get(host,'dashscope')


def credential(config):
    name = config['secret_env']
    p = provider(config)
    if p == 'ollama':
        return 'local'
    if name=='TAVILY_API_KEY' or (name in {x[0] for x in PROVIDERS.values()} and name != PROVIDERS[p][0]):
        fail(422, '密钥与服务商不匹配')
    return secret(name)


def reserve(p, model, probe=False):
    ctx = actor.get()
    who, role = (ctx or {}).get('identity', ('system','system'))
    today = date.today().isoformat()
    with store() as db:
        db.execute('BEGIN IMMEDIATE')
        if p != 'ollama':
            if db.execute("SELECT 1 FROM settings WHERE k='paused' AND v=1").fetchone():
                fail(409,'云端服务已暂停，请联系管理员','AI_PAUSED')
            settings = dict(db.execute("SELECT k,v FROM settings WHERE k IN ('student','teacher','mode','global')"))
            if not probe and settings.get('mode') == 'local':
                fail(409,'当前仅允许本地推理，请启用本地模型','LOCAL_ONLY')
            for name in (role,'global'):
                limit = settings.get(name,0)
                if not limit:
                    continue
                n = db.execute("""SELECT count(*) FROM calls WHERE day=? AND provider!='ollama'
                                  AND (actor=? OR ?='global')""",(today,who,name)).fetchone()[0]
                if n >= limit:
                    fail(429,'今日云端调用次数已达上限，请使用本地学习功能','AI_DAILY_LIMIT')
        return db.execute("INSERT INTO calls VALUES(?,?,?,?,?,0,NULL,'pending')",
                          (today,who,role,p,model)).lastrowid


# Request-local counters include provider retries without reading other users' calls.
meter = ContextVar('ai_setup_usage', default=None)


def finish(ticket, usage=None, ok=False):
    usage = usage or {}
    tokens = usage.get('total_tokens',0) or (usage.get('prompt_tokens',0)+usage.get('completion_tokens',0))
    with store() as db:
        counts = meter.get()
        if counts is not None:
            counts['requests'] += 1
            counts['tokens'] += tokens
            if not tokens:
                counts['complete'] = False
        row = db.execute('SELECT provider,model FROM calls WHERE rowid=?',(ticket,)).fetchone()
        price = get('rate:'+row[0]+':'+row[1])
        cost = tokens * price / 1000000 if price is not None and tokens else None
        db.execute('UPDATE calls SET state=?,tokens=?,cost=? WHERE rowid=?',
                   ('ok' if ok else 'failed',tokens,cost,ticket))


def daily():
    with store() as db:
        return [dict(x) for x in db.execute("""SELECT provider,model,count(*) requests,
            sum(tokens) tokens,sum(state='failed') failures,sum(cost) cost,count(cost) priced
            FROM calls WHERE day=? GROUP BY provider,model""",(date.today().isoformat(),))]


def local_tutor(db, default):
    if get('mode') != 'mixed':
        return default
    from app.core.db import one
    from app.services.quality_policy import activation_state
    candidate = one(db, """SELECT * FROM model_configs WHERE id=:id AND endpoint=:ep
        AND status IN ('approved','active')""",id=get('tutor'),ep=LOCAL)
    if not candidate or not activation_state(db,candidate)['allowed']:
        fail(409,'混合模式下的本地答疑模型未通过审核，请联系管理员')
    return candidate


def backup_model(db,ident):
    from app.core.db import one
    from app.services.quality_policy import activation_state
    c=one(db,"SELECT * FROM model_configs WHERE id=:i AND endpoint=:e AND status IN ('approved','active')",
          i=ident,e=LOCAL)
    if not c or not activation_state(db,c)['approved']:
        fail(409,'请选择已通过质量复核的本地模型','BACKUP_NOT_READY')
    return c


def tutor_request(config,prompt,call):
    from fastapi import HTTPException
    from app.core.db import transaction
    fallback=get('fallback')
    if config['endpoint']==LOCAL or not fallback:
        return call(config,prompt),config
    if not get('held'):
        try:
            return call(config,prompt),config
        except HTTPException as exc:
            code=exc.detail.get('code') if isinstance(exc.detail,dict) else ''
            if code not in ('AI_PAUSED','AI_DAILY_LIMIT','MODEL_TIMEOUT','MODEL_NETWORK_ERROR',
                            'MODEL_PROVIDER_UNAVAILABLE','MODEL_QUOTA_EXHAUSTED','MODEL_RATE_LIMIT','MODEL_AUTH_ERROR'):
                raise
            put('incident',code)
            if not get('resume',1) and code!='AI_DAILY_LIMIT':put('held',1)
    with transaction() as db:
        other=backup_model(db,fallback)
    return call(other,prompt),other
