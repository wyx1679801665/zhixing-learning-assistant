"""Snapshot existing data before a schema change. Failure blocks migration."""
import json
import shutil
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


def before_migration(data, target_revision):
    data = Path(data)
    database = data / 'zhixing.db'
    if not database.exists():
        return None
    with sqlite3.connect(database) as source:
        tables = source.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        if not tables:
            return None
        current = source.execute('SELECT version_num FROM alembic_version').fetchall()
        if current == [(target_revision,)]:
            return None
        destination = data / 'upgrade-backups' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
        destination.mkdir(parents=True)
        with sqlite3.connect(destination / 'zhixing.db') as copied:
            source.backup(copied)
            if copied.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise RuntimeError('Upgrade backup integrity check failed')
        for item in data.iterdir():
            if item.name.startswith('ai-runtime.sqlite') or item.name in ('.service.lock', 'upgrade-backups', 'zhixing.db', 'zhixing.db-wal', 'zhixing.db-shm'):
                continue
            if item.is_symlink():
                raise RuntimeError('Data backup refuses symbolic links')
            if item.is_dir():
                if any(child.is_symlink() for child in item.rglob('*')):
                    raise RuntimeError('Data backup refuses nested symbolic links')
                shutil.copytree(item, destination / item.name)
            else:
                shutil.copy2(item, destination / item.name)
        (destination / 'upgrade.json').write_text(json.dumps({
            'from_revision': current, 'target_revision': target_revision,
            'complete': True}, ensure_ascii=False), encoding='utf-8')
    return destination
