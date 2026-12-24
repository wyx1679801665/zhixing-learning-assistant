import pytest
from fastapi import HTTPException
from app.services import diagnostic_materials as service

BASE={'resource_id':'r','title':'教学正文','status':'published','current_version':'v',
    'resource_version_id':'v','cloud_allowed':1,'body':'接口契约规定模块之间的数据格式、调用约束和返回值，调用双方均应遵守接口约定。',
    'parse_status':'ready','index_status':'indexed'}


@pytest.mark.parametrize('change',[{'status':'withdrawn'},{'status':'draft'},{'cloud_allowed':0},
    {'current_version':'new'},{'parse_status':'failed'},{'index_status':'pending'},{'body':None}])
def test_ineligible_material_is_never_returned(monkeypatch,change):
    monkeypatch.setattr(service,'rows',lambda *a,**k:[{**BASE,**change}])
    monkeypatch.setattr(service,'resource_access',lambda *a:BASE)
    assert service.candidates(None,{'id':'student'},[{'id':'skill'}])=={'skill':[]}


def test_other_account_material_is_excluded(monkeypatch):
    monkeypatch.setattr(service,'rows',lambda *a,**k:[BASE])
    def denied(*a):raise HTTPException(404,'private')
    monkeypatch.setattr(service,'resource_access',denied)
    assert service.candidates(None,{'id':'student'},[{'id':'skill'}])=={'skill':[]}


def test_native_mapping_is_explicit_and_result_is_bounded(monkeypatch):
    captured={}
    def query(*a,**k):captured.update(k);return [{**BASE,'resource_id':str(i)} for i in range(5)]
    monkeypatch.setattr(service,'rows',query)
    monkeypatch.setattr(service,'resource_access',lambda *a:BASE)
    result=service.candidates(None,{'id':'student'},[{'id':'project-skill','native_skill_id':'catalog-skill'}])
    assert captured['s']=='catalog-skill'
    assert len(result['project-skill'])==3
    assert result['project-skill'][0]['skill_id']=='project-skill'
    assert result['project-skill'][0]['resource_version_id']=='v'


@pytest.mark.parametrize('change',[{'status':'withdrawn'},{'cloud_allowed':0},{'current_version':'new'}])
def test_save_validation_rejects_changed_material(monkeypatch,change):
    monkeypatch.setattr(service,'resource_access',lambda *a:{**BASE,'id':'r',**change})
    monkeypatch.setattr(service,'one',lambda *a,**k:{'resource_id':'r','parse_status':'ready','index_status':'indexed'})
    with pytest.raises(HTTPException) as error:service.validate(None,{'id':'student'},{'resource_id':'r','resource_version_id':'v'})
    assert error.value.status_code==409
