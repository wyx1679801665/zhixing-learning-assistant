"""One-time setup, authorized by a per-launch desktop secret."""
import os
import secrets
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from app.core.db import transaction, one, run, insert, uid, now, audit
from app.core.security import password

router = APIRouter()


def authorize(request):
    from urllib.parse import urlsplit
    if request.client and request.client.host not in ('127.0.0.1', '::1', 'testclient'):
        raise HTTPException(403, '仅允许本机初始化')
    origin = request.headers.get('origin')
    if origin and origin != str(request.base_url).rstrip('/'):
        raise HTTPException(403, '初始化来源无效')
    expected = os.getenv('ZHIXING_DESKTOP_SETUP_TOKEN', '')
    if not expected or not secrets.compare_digest(request.headers.get('X-Desktop-Setup', ''), expected):
        raise HTTPException(403, '初始化授权无效')


class Setup(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r'^[A-Za-z0-9_-]+$')
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=10, max_length=128)
    confirm_password: str


@router.get('/api/v1/desktop-setup')
def status(request: Request):
    authorize(request)
    with transaction() as db:
        return {'complete': bool(one(db, "SELECT id FROM users WHERE role='admin'"))}


@router.post('/api/v1/desktop-setup/content')
def prepare_content(request: Request, foundation:bool=True, samples:bool=False):
    authorize(request)
    with transaction() as db:
        owner=one(db, "SELECT id,role FROM users WHERE role='admin' AND status='active' ORDER BY created_at LIMIT 1")
        if not owner:
            raise HTTPException(409, '请先创建管理员')
    from app.services.python_foundations import import_pack
    # Only the project-authored foundation pack is installed automatically.
    # Source catalogs and unreviewed question candidates remain opt-in.
    try:
        result = import_pack() if foundation else {}
        if samples:
            from app.services.deploy_content import seed
            seed(owner,['ds','rag'])
    except Exception:
        import logging
        logging.getLogger(__name__).exception('Desktop foundation preparation failed')
        raise HTTPException(503, '基础课程准备失败，请检查安装内容并重试')
    return {'complete': True, 'result': result}


@router.post('/api/v1/desktop-setup')
def create(body: Setup, request: Request):
    authorize(request)
    if body.password != body.confirm_password or not body.name.strip():
        raise HTTPException(422, '请检查姓名和两次密码')
    encoded = password(body.password)
    with transaction() as db:
        # Serialize competing first-run requests before checking the administrator.
        run(db, 'UPDATE users SET id=id WHERE 0')
        if one(db, "SELECT id FROM users WHERE role='admin'"):
            raise HTTPException(409, '初始化已完成')
        ident = uid()
        insert(db, 'users', id=ident, username=body.username, name=body.name.strip(),
               role='admin', password_hash=encoded, must_change=0, created_at=now())
        audit(db, ident, 'desktop_initialized', ident)
        audit(db, ident, 'setup_welcome', ident)
    return {'complete': True}


@router.get('/desktop-setup', response_class=HTMLResponse)
def page():
    return HTMLResponse('''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>知行首次设置</title><style>body{font:18px sans-serif;max-width:560px;margin:60px auto;padding:24px}input,button{display:block;box-sizing:border-box;width:100%;padding:12px;margin:12px 0}#message{overflow-wrap:anywhere}</style>
<h1>欢迎使用知行</h1><p>创建此电脑当前用户的管理员账号。</p>
<form id="setup"><label>账号（字母、数字、下划线，至少3位）<input name="username" required minlength="3" autocomplete="username"></label>
<label>姓名<input name="name" required></label>
<label>密码（至少10位）<input name="password" type="password" required minlength="10" autocomplete="new-password"></label>
<label>确认密码<input name="confirm_password" type="password" required autocomplete="new-password"></label>
<label><input style="display:inline;width:auto" type="checkbox" id="foundation" checked> 导入 Python 基础讲义与 36 道题</label>
<label><input style="display:inline;width:auto" type="checkbox" id="samples"> 发布两门全校示例课，允许学生选课及教师引用</label>
<button>创建管理员并进入登录</button></form><p id="message" role="status"></p>
<script>const slot='desktop-init';
const token=location.hash.slice(1)||sessionStorage.getItem(slot)||'';
if(token)sessionStorage.setItem(slot,token);
history.replaceState(null,'',location.pathname);
function forget(){sessionStorage.removeItem(slot)}
const headers={'X-Desktop-Setup':token,'Content-Type':'application/json'};
async function content(){document.querySelector('#setup').hidden=true;document.querySelector('#message').textContent='正在准备基础课程……';try{const r=await fetch('/api/v1/desktop-setup/content?foundation='+document.querySelector('#foundation').checked+'&samples='+document.querySelector('#samples').checked,{method:'POST',headers});if(!r.ok)throw Error();forget();sessionStorage.setItem('quickAI','1');location.replace('/')}catch(e){document.querySelector('#message').textContent='管理员已创建。基础内容准备失败，请重新打开知行，登录后从部署与备份继续。';}}
fetch('/api/v1/desktop-setup',{headers}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(x=>{if(x.complete){forget();location.replace('/')}else sessionStorage.setItem(slot,token)}).catch(()=>{forget();document.querySelector('#setup').hidden=true;document.querySelector('#message').textContent='请右键点击系统托盘里的知行图标，选择「打开知行」重新获取授权。'});
document.querySelector('form').onsubmit=async e=>{e.preventDefault();const b=document.querySelector('button');b.disabled=true;
try{const r=await fetch('/api/v1/desktop-setup',{method:'POST',headers,body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});if(r.ok){forget();await content();}else document.querySelector('#message').textContent='设置失败，请检查账号格式、密码是否一致，或重新启动应用。'}catch(e){document.querySelector('#message').textContent='连接失败，请重新启动应用。'}finally{b.disabled=false}};</script></html>''', headers={'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'})
