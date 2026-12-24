"""Select linked teaching text without bypassing resource access or cloud consent."""
from fastapi import HTTPException
from app.core.db import rows
from app.core.security import resource_access
from app.core.db import one


def validate(db,user,evidence):
    record=resource_access(db,user,evidence['resource_id'])
    version=one(db,'SELECT * FROM resource_versions WHERE id=:v',v=evidence['resource_version_id'])
    if (record['status']!='published' or not record['cloud_allowed'] or
            record['current_version']!=evidence['resource_version_id'] or not version or
            version['resource_id']!=record['id'] or version['parse_status']!='ready' or version['index_status']!='indexed'):
        raise HTTPException(409,{'code':'DIAGNOSTIC_SOURCE_CHANGED','message':'出题资料已变更或不可用，请重新生成诊断'})


def candidates(db,user,nodes):
    result={}
    for node in nodes:
        native=node.get('native_skill_id') or node['id']
        records=rows(db,'''SELECT r.id AS resource_id,r.title,r.status,r.current_version,r.cloud_allowed,
            v.id AS resource_version_id,v.body,v.parse_status,v.index_status
            FROM learning_material_links m JOIN resources r ON r.id=m.resource_id
            JOIN resource_versions v ON v.id=m.resource_version_id
            WHERE m.skill_id=:s AND r.current_version=v.id
            AND r.status='published' AND r.cloud_allowed=1
            AND v.parse_status='ready' AND v.index_status='indexed'
            ORDER BY r.id,v.id''',s=native)
        selected=[]
        for record in records:
            # Keep policy explicit even if callers supply an alternate query adapter.
            if (record['status']!='published' or not record['cloud_allowed'] or
                    record['current_version']!=record['resource_version_id'] or
                    record['parse_status']!='ready' or record['index_status']!='indexed'):
                continue
            try:resource_access(db,user,record['resource_id'])
            except HTTPException as exc:
                if exc.status_code in (403,404):continue
                raise
            body=(record['body'] or '').strip()
            if len(body)<30:continue
            selected.append({'skill_id':node['id'],'title':record['title'],
                'resource_id':record['resource_id'],'resource_version_id':record['resource_version_id'],
                'excerpt':body[:5000],'url':'','provider':'authorized_material'})
            if len(selected)>=3:break
        result[node['id']]=selected
    return result
