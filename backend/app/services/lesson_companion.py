"""Read-only supplements for the original professional materials, including existing enrolments."""
from functools import lru_cache
from pathlib import Path
import json
from app.core.db import one, rows, run, now


@lru_cache(maxsize=1)
def index():
    return json.loads((Path(__file__).resolve().parents[3]/'docs/curriculum/companion.json').read_bytes())


def switches(db):
    if not one(db,"SELECT 1 FROM sqlite_master WHERE type='table' AND name='lesson_companion_switch'"):
        return {}
    return {r['cid']:bool(r['enabled']) for r in rows(db,'SELECT cid,enabled FROM lesson_companion_switch')}


def toggle(db, cid, enabled):
    run(db,'''CREATE TABLE IF NOT EXISTS lesson_companion_switch(
        cid TEXT PRIMARY KEY,enabled INTEGER NOT NULL,updated TEXT NOT NULL)''')
    run(db,'INSERT OR REPLACE INTO lesson_companion_switch VALUES(:c,:e,:t)',c=cid,e=int(enabled),t=now())


def find(cid, skills, metadata):
    if len(skills)!=1 or json.loads(metadata or '{}').get('kind')!='professional_intro':
        return None
    entry=index().get(skills[0])
    if entry and entry['course']==cid:
        return entry


def attach(db,obj):
    cid=obj.get('course_id')
    if not cid or not switches(db).get(cid,True):
        return
    for chapter in obj['chapters']:
        for lesson in chapter['lessons']:
            for ref in lesson['resources']:
                if ref.get('unavailable') or not ref.get('title','').endswith(' · 导读'):
                    continue
                item=one(db,'''SELECT v.extraction_json,m.skill_id FROM resource_versions v
                    JOIN learning_material_links m ON m.resource_version_id=v.id
                    WHERE v.id=:v AND m.course_id=:c''',v=ref['version_id'],c=cid)
                if item and item['skill_id'] in lesson['skill_ids']:
                    supplement=find(cid,lesson['skill_ids'],item['extraction_json'])
                    if supplement:
                        lesson['companion']=supplement
                        break

