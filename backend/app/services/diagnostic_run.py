"""Request-local diagnostic telemetry; never records prompts or credentials."""
from contextvars import ContextVar
from contextlib import contextmanager
from time import monotonic
from uuid import uuid4
from threading import Lock

_current=ContextVar('diagnostic_run',default=None)
MODEL_ERRORS={
    'MODEL_AUTH_ERROR':'模型认证失败，请管理员检查配置',
    'MODEL_KEY_MISSING':'模型密钥未加载，请管理员检查启动配置',
    'MODEL_QUALITY_REQUIRED':'模型尚未满足激活要求，请管理员检查',
    'MODEL_RATE_LIMIT':'模型服务限流，请稍后重试',
    'MODEL_QUOTA_EXHAUSTED':'模型额度不足，请管理员处理',
    'MODEL_TIMEOUT':'模型请求超时，请稍后重试',
    'MODEL_NETWORK_ERROR':'模型连接失败，请检查网络后重试',
    'MODEL_PROVIDER_UNAVAILABLE':'模型供应商暂不可用，请稍后重试',
    'MODEL_JSON_INVALID':'模型回复格式无效，请稍后重试',
    'MODEL_OUTPUT_TRUNCATED':'模型回复被截断，请管理员调整配置',
    'MODEL_NOT_FOUND':'模型或接口不存在，请管理员检查配置',
    'MODEL_REQUEST_INVALID':'模型请求参数不被支持，请管理员检查配置',
    'MODEL_CONTEXT_TOO_LONG':'模型输入过长，请减少资料范围',
    'MODEL_HTTP_ERROR':'模型服务响应异常，请管理员检查',
}

def error_code(exc):
    detail=exc.detail if isinstance(exc.detail,dict) else {}
    code=detail.get('code')
    return code if isinstance(code,str) and code in MODEL_ERRORS else 'ALIGNMENT_REVIEW_UNAVAILABLE'

def event(stage,code,skill_id=None):
    run=_current.get()
    if run is not None:
        with run['_lock']:
            run['events'].append({'stage':stage,'code':code,'skill_id':skill_id,
                'elapsed_seconds':round(monotonic()-run['_start'],3)})

@contextmanager
def track():
    run={'run_id':uuid4().hex,'events':[],'_start':monotonic(),'_lock':Lock()}
    token=_current.set(run)
    try:yield run
    finally:
        run['elapsed_seconds']=round(monotonic()-run.pop('_start'),3)
        run.pop('_lock')
        _current.reset(token)
