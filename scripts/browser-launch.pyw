import ctypes
import runpy
import traceback
from pathlib import Path

try:
    runpy.run_path(str(Path(__file__).with_name('browser_app.py')), run_name='__main__')
except Exception:
    ctypes.windll.user32.MessageBoxW(0, traceback.format_exc()[-1800:], '知行启动失败', 0x10)
