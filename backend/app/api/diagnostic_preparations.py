from fastapi import APIRouter,Depends
from app.core.security import current_user,role
from app.services import diagnostic_preparation as service
router=APIRouter()

@router.post('/goals/{goal_id}/diagnostic-preparations',status_code=202)
def start(goal_id:str,user=Depends(current_user)):
    role(user,'student')
    return service.start(goal_id,user)

@router.get('/diagnostic-preparations/{ident}')
def read(ident:str,user=Depends(current_user)):
    return service.read(ident,user)
