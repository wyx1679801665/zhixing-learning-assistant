"""Only the bundled, fixed-path Ollama executable can be started by a local admin."""
import atexit
import os
from pathlib import Path
import socket
import subprocess
import threading
import time

from app.core.security import fail

ROOT = Path(__file__).resolve().parents[3] / 'local-ai'
EXE = ROOT / 'ollama.exe'
_lock = threading.Lock()
_process = None


def running():
    return _process is not None and _process.poll() is None


def stop():
    global _process
    with _lock:
        if running():
            _process.terminate()
            try:
                _process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                _process.kill()
        _process = None


def start():
    global _process
    with _lock:
        if running():
            return
        if not EXE.is_file():
            fail(409,'未安装内置组件，请安装并启动 Ollama')
        with socket.socket() as sock:
            if sock.connect_ex(('127.0.0.1',11434)) == 0:
                fail(409,'本机已有服务占用 11434，请刷新状态')
        env={k:v for k,v in os.environ.items() if k.upper() in {
            'PATH','SYSTEMROOT','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA',
            'PROGRAMFILES','PROGRAMDATA','HOMEDRIVE','HOMEPATH','WINDIR','COMSPEC'}}
        env.update(OLLAMA_MODELS=str(ROOT/'models'), OLLAMA_HOST='127.0.0.1:11434',
                   OLLAMA_NO_CLOUD='1', OLLAMA_CONTEXT_LENGTH='4096', OLLAMA_KEEP_ALIVE='2m')
        _process=subprocess.Popen([str(EXE),'serve'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(120):
            if not running():
                break
            with socket.socket() as sock:
                sock.settimeout(.15)
                if sock.connect_ex(('127.0.0.1',11434)) == 0:
                    return
            time.sleep(.15)
        if running():
            _process.terminate()
        fail(503,'本地服务未能启动，请检查端口和组件完整性')


atexit.register(stop)
