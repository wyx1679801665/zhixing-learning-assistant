"""Build a directory-based Windows desktop candidate from a full Python runtime."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(destination, runtime, browser=False,offline=False):
    destination = Path(destination).resolve()
    runtime = Path(runtime).resolve()
    if destination.exists():
        raise ValueError('Destination must not exist')
    for item in ('python.exe', 'pythonw.exe', 'Lib/encodings', 'DLLs'):
        if not (runtime / item).exists():
            raise ValueError('A full Windows Python installation is required: ' + item)
    subprocess.run([str(runtime / 'python.exe'), '-c',
                    "import sys,struct; assert sys.version_info >= (3,11) and struct.calcsize('P')==8"], check=True)
    destination.mkdir(parents=True)
    target = destination / 'runtime'
    target.mkdir()
    for file in runtime.iterdir():
        if file.is_file() and (file.suffix.lower() in ('.exe', '.dll') or file.name.startswith('LICENSE')):
            shutil.copy2(file, target / file.name)
    for name in ('Lib', 'DLLs'):
        shutil.copytree(runtime / name, target / name,
                        ignore=shutil.ignore_patterns(*([] if offline else ['site-packages']), '__pycache__', '*.pyc'))
    if not offline:
        subprocess.run([str(target / 'python.exe'), '-m', 'ensurepip'], check=True)
        subprocess.run([str(target / 'python.exe'), '-m', 'pip', 'install',
                    '-r', str(ROOT / 'backend/requirements-lock.txt'),
                    '-r', str(ROOT / ('scripts/requirements-browser.txt' if browser else 'scripts/requirements-desktop.txt'))], check=True)
    subprocess.run([str(target / 'python.exe'), '-m', 'pip', 'check'], check=True)
    for name in ('backend/app', 'backend/migrations', 'frontend/dist',
                 'docs/curriculum/python-foundations'):
        shutil.copytree(ROOT / name, destination / name,
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for name in ('release.json', 'backend/alembic.ini', 'scripts/run.py', 'scripts/migration_backup.py','scripts/instance.py','scripts/lan_panel.py','scripts/course_videos.json',
                 'docs/curriculum/mooc-course-links.json','docs/curriculum/B01-B06.json','docs/curriculum/professional.json','docs/curriculum/companion.json',
                 'docs/curriculum/bit-cs-all-years-draft.json','docs/curriculum/public-sources-catalog.json'):
        output = destination / name
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, output)
    for name in (('browser_app.py', 'browser-launch.pyw') if browser else ('desktop.py', 'desktop-launch.pyw')):
        shutil.copy2(ROOT / 'scripts' / name, destination / 'scripts' / name)
    launcher = 'browser-launch.pyw' if browser else 'desktop-launch.pyw'
    (destination / 'Start-Zhixing.cmd').write_bytes(
        ('@echo off\r\nstart "" "%~dp0runtime\\pythonw.exe" "%~dp0scripts\\' + launcher + '"\r\n').encode('ascii'))
    (destination / 'BUILD-STATUS.txt').write_text(
        'Desktop directory candidate. Relocation, licensing and independent machine acceptance pending.\n', encoding='utf-8')
    subprocess.run([str(target / 'python.exe'), '-c',
                    ('from PySide6.QtWidgets import QSystemTrayIcon; import fastapi,sqlalchemy' if browser else
                     'from PySide6.QtWebEngineWidgets import QWebEngineView; import fastapi,sqlalchemy')], check=True)
    print('Built candidate:', destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination')
    parser.add_argument('--runtime', required=True)
    parser.add_argument('--browser', action='store_true')
    parser.add_argument('--offline',action='store_true',help='Use a previously prepared full runtime with dependencies; no pip install/download')
    args = parser.parse_args()
    build(args.destination, args.runtime, args.browser,args.offline)
