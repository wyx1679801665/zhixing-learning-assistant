from typing import Literal
from fastapi import APIRouter,Depends
from pydantic import BaseModel,Field
from app.core.db import transaction
from app.core.security import current_user,role
from app.services import prerequisite_maintenance as service

router=APIRouter()

class Change(BaseModel):
    level:Literal['course','skill','chapter']
    operation:Literal['add','update','disable']
    before_id:str=Field(min_length=1,max_length=200)
    after_id:str=Field(min_length=1,max_length=200)
    kind:Literal['required','recommended']='recommended'
    reason:str=Field(min_length=1,max_length=1000)

class Commit(Change):
    expected_version:str|None
    preview_token:str=Field(min_length=64,max_length=64)

@router.get('/admin/curriculum/prerequisite-maintenance')
def listing(level:str='course',course_id:str='',user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:return service.listing(db,level,course_id)

@router.post('/admin/curriculum/prerequisites/preview')
def preview(body:Change,user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:return service.prepare(db,body.model_dump())[0]

@router.post('/admin/curriculum/prerequisites/commit',status_code=201)
def commit(body:Commit,user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:return service.apply(db,body.model_dump(),user['id'],body.expected_version,body.preview_token)
