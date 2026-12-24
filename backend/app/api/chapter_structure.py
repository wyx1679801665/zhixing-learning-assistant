"""Administrator-owned chapter organization, without changing prerequisite policy."""
from typing import Literal
from fastapi import APIRouter,Depends
from pydantic import BaseModel,Field
from app.core.db import transaction
from app.core.security import current_user,role
from app.services import chapter_structure as service

router=APIRouter()

class Revision(BaseModel):
    expected_revision:str=Field(min_length=64,max_length=64)

class Title(Revision):
    title:str=Field(min_length=1,max_length=200)

class Order(Revision):
    chapter_ids:list[str]=Field(max_length=1000)

class Links(Revision):
    chapter_id:str=Field(min_length=1,max_length=200)
    skill_ids:list[str]=Field(min_length=1,max_length=500)
    operation:Literal['add','move','remove']

@router.get('/learning/courses/{id}/chapter-structure')
def structure(id:str,user=Depends(current_user)):
    with transaction() as db:return service.snapshot(db,id)

@router.post('/admin/learning/courses/{id}/chapters',status_code=201)
def create(id:str,body:Title,user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:return service.create(db,id,body.title,body.expected_revision,user['id'])

@router.patch('/admin/learning/courses/{id}/chapters/{chapter_id}')
def rename(id:str,chapter_id:str,body:Title,user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:return service.rename(db,id,chapter_id,body.title,body.expected_revision,user['id'])

@router.post('/admin/learning/courses/{id}/chapters/reorder')
def reorder(id:str,body:Order,user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:return service.reorder(db,id,body.chapter_ids,body.expected_revision,user['id'])

@router.post('/admin/learning/courses/{id}/chapter-links')
def links(id:str,body:Links,user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:return service.link(db,id,body.chapter_id,body.skill_ids,body.operation,body.expected_revision,user['id'])

@router.delete('/admin/learning/courses/{id}/chapters/{chapter_id}')
def delete(id:str,chapter_id:str,body:Revision,user=Depends(current_user)):
    role(user,'admin')
    with transaction() as db:return service.delete(db,id,chapter_id,body.expected_revision,user['id'])
