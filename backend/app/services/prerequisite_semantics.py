"""Recommendation-only edits do not change mandatory learning scope."""
from app.core.db import one,rows,dump


def required_signature(db,version):
    if version and not one(db,'SELECT id FROM curriculum_relation_versions WHERE id=:v',v=version):
        return None  # Unknown historical state must still require review.
    tables=('curriculum_course_prerequisites','curriculum_skill_prerequisites','curriculum_chapter_prerequisites')
    data={table:rows(db,f"SELECT before_id,after_id,kind,reason FROM {table} WHERE version_id=:v AND kind='required' ORDER BY before_id,after_id",v=version) for table in tables}
    data['external']=rows(db,"SELECT course_id,name,kind,reason FROM curriculum_external_requirements WHERE version_id=:v AND kind='required' ORDER BY course_id,name",v=version)
    return dump(data)


def mandatory_changed(db,before,after):
    left=required_signature(db,before);right=required_signature(db,after)
    return left is None or right is None or left!=right


def required_payload_changed(db,before,after):
    import json
    old=one(db,'SELECT payload FROM curriculum_object_revisions WHERE id=:i',i=before)
    new=one(db,'SELECT payload FROM curriculum_object_revisions WHERE id=:i',i=after)
    if not old or not new:return True
    try:
        old=json.loads(old['payload']);new=json.loads(new['payload'])
        if not isinstance(old,list) or not isinstance(new,list):return True
        return [e for e in old if e.get('kind')=='required']!=[e for e in new if e.get('kind')=='required']
    except (ValueError,TypeError,AttributeError):return True
