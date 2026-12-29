from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit
import os
import asyncio
from app.api import ai_setup, deployment, quick_ai
from app.services import ai_runtime as rt
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import JSONResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from app.core.db import transaction,run,uid
from app.api import discovery,project_work,projects,tutor,engineering_goals,learning_catalog,curriculum_catalog,phone,auth,classes,resources,tasks,goals,profiles,models,management,evidence,question_bank

@asynccontextmanager
async def lifespan(app):
    with transaction() as db:
        run(db,"UPDATE agent_runs SET status='interrupted',error='旧规划运行已中断' WHERE status IN ('queued','running')")
        run(db,"UPDATE diagnostic_preparations SET status='interrupted',message='服务重启中断了准备，可重新开始' WHERE status='running'")
    stop=asyncio.Event()
    async def consume(drain):
        while not stop.is_set():
            try:
                await asyncio.to_thread(drain)
            except Exception:
                import logging
                logging.getLogger(__name__).exception('Background consumer failed')
            try: await asyncio.wait_for(stop.wait(),timeout=5)
            except asyncio.TimeoutError: pass
    from app.services.profile_worker import drain_once as profile_once
    from app.services.parse_worker import drain_once as parse_once
    from app.services.vector_index import drain_once as vector_once
    from app.services.engineering_goals import auto_replan_once
    from app.services.diagnostic_preparation import drain_once as diagnostic_once
    from app.services.deploy_backup import periodic
    workers=[asyncio.create_task(consume(periodic)),asyncio.create_task(consume(diagnostic_once)),asyncio.create_task(consume(auto_replan_once)),asyncio.create_task(consume(profile_once)),asyncio.create_task(consume(parse_once)),asyncio.create_task(consume(vector_once))]
    try: yield
    finally:
        stop.set()
        from app.services.managed_ollama import stop as stop_local
        await asyncio.to_thread(stop_local)
        await asyncio.gather(*workers)

app=FastAPI(title='知行智能学习平台',version='0.1.0',lifespan=lifespan)
from app.api.school import router as school_router
app.include_router(school_router,prefix='/api/v1')
from app.api.course_offerings import router as offerings_router
app.include_router(offerings_router,prefix='/api/v1')
from app.api.diagnostic_preparations import router as diagnostic_preparations_router
app.include_router(diagnostic_preparations_router,prefix='/api/v1')
from app.api.chapter_structure import router as chapter_structure_router
app.include_router(chapter_structure_router,prefix='/api/v1')
from app.api.prerequisite_maintenance import router as prerequisite_maintenance_router
app.include_router(prerequisite_maintenance_router,prefix='/api/v1')
from app.api.desktop_setup import router as desktop_setup_router
app.include_router(desktop_setup_router)
from app.api.open_rubrics import router as open_rubrics_router
app.include_router(open_rubrics_router,prefix='/api/v1')
from app.api.question_import import router as question_import_router
app.include_router(question_import_router,prefix='/api/v1')
extra_hosts=[h.strip() for h in os.getenv('ZHIXING_ALLOWED_HOSTS','').split(',') if h.strip()]
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver',*extra_hosts])

@app.middleware('http')
async def safety(request:Request,call_next):
    rt.actor.set(request.scope.setdefault("state",{}))
    request.state.request_id=uid()
    if request.method not in ('GET','HEAD','OPTIONS'):
        # All browser mutations must originate from the same host, including login.
        origin=request.headers.get('origin')
        site=request.headers.get('sec-fetch-site')
        allowed={'http://127.0.0.1:8000','http://localhost:8000','http://127.0.0.1:5173','http://localhost:5173','http://testserver'}
        allowed.add(str(request.base_url).rstrip('/'))
        if (origin and origin not in allowed) or site=='cross-site':
            return JSONResponse({'code':'CSRF_REJECTED','message':'请求来源不受信任'},403)
    response=await call_next(request)
    if response.status_code>=400 and request.url.path.startswith('/api/') and request.method not in ('GET','HEAD','OPTIONS'):
        from app.core.db import audit
        with transaction() as db:
            audit(db,getattr(request.state,'actor_id',None),'request_failed',request.url.path,detail=str(response.status_code),result='failed')
    response.headers['X-Request-ID']=request.state.request_id
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='same-origin'
    if request.url.path.startswith('/api'): response.headers['Cache-Control']='no-store'
    return response

@app.exception_handler(HTTPException)
async def errors(request,exc):
    detail=exc.detail if isinstance(exc.detail,dict) else {'message':str(exc.detail),'code':'REQUEST_FAILED'}
    return JSONResponse({**detail,'request_id':getattr(request.state,'request_id','')},status_code=exc.status_code,headers=exc.headers)

for router in (quick_ai.router,deployment.router,ai_setup.router,discovery.router,project_work.router,projects.router,tutor.router,auth.router,classes.router,resources.router,tasks.router,goals.router,profiles.router,models.router,management.router,evidence.router,question_bank.router):
    app.include_router(router,prefix='/api/v1')

@app.get('/api/v1/health')
def health():
    from tempfile import TemporaryFile
    from sqlalchemy.exc import SQLAlchemyError
    from app.core.db import DATA, engine, one

    checks = {'database': 'unavailable', 'files': 'unavailable', 'model': 'unknown'}
    try:
        with engine.connect() as db:
            config = one(db, "SELECT secret_env FROM model_configs WHERE status='active' LIMIT 1")
            checks['database'] = 'ok'
            if config:
                checks['model'] = 'configured' if rt.ready(config['secret_env']) else 'missing_key'
            else:
                checks['model'] = 'not_configured'
    except SQLAlchemyError:
        pass
    try:
        with TemporaryFile(dir=DATA / 'files') as probe:
            probe.write(b'ok')
            probe.seek(0)
            if probe.read() == b'ok':
                checks['files'] = 'ok'
    except OSError:
        pass
    from importlib.util import find_spec
    from app.services.vector_index import MODEL_DIR
    checks['ocr']='available' if find_spec('rapidocr') else 'missing_dependency'
    checks['asr']='available' if find_spec('faster_whisper') and (MODEL_DIR/'whisper-tiny'/'model.bin').exists() else 'missing_dependency_or_model'
    checks['embedding']='available' if find_spec('fastembed') and (MODEL_DIR/'embeddings').exists() else 'missing_dependency_or_model'
    from app.services.web_evidence import search_status
    checks['search']='configured' if search_status()['configured'] else 'not_configured'
    ready = checks['database'] == checks['files'] == 'ok'
    from app.runtime_version import runtime_info
    return JSONResponse({'status': 'ok' if ready else 'degraded', 'version': runtime_info()['version'], 'runtime': runtime_info(),
                         'checks': checks}, status_code=200 if ready else 503)

dist=Path(__file__).resolve().parents[2]/'frontend'/'dist'
if not dist.exists(): dist=Path(__file__).resolve().parents[2].parent/'frontend'/'dist'
if dist.exists():
    app.mount('/assets',StaticFiles(directory=dist/'assets'),name='assets')
    @app.get('/')
    def index(): return FileResponse(dist/'index.html',headers={'Cache-Control':'no-cache'})

app.include_router(phone.router,prefix="/api/v1")

from app.api import professional
app.include_router(professional.router,prefix="/api/v1")
from app.api import practice_pack, onboarding
app.include_router(onboarding.router,prefix="/api/v1")
app.include_router(practice_pack.router,prefix="/api/v1")
app.include_router(curriculum_catalog.router,prefix="/api/v1")

app.include_router(learning_catalog.router,prefix="/api/v1")
app.include_router(engineering_goals.router,prefix="/api/v1")
