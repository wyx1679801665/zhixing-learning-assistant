from app.core.db import transaction,insert,now
from app.services.prerequisite_semantics import mandatory_changed,required_payload_changed
from test_chapter_structure import seed


def test_recommended_only_versions_do_not_change_mandatory_scope(clients):
    seed()
    with transaction() as db:
        for version in ('old','new','required'):
            insert(db,'curriculum_relation_versions',id=version,payload_hash=version,basis='合成测试',active=0,created_at=now())
        insert(db,'curriculum_skill_prerequisites',version_id='new',before_id='s1',after_id='s2',kind='recommended',reason='学习建议')
        insert(db,'curriculum_skill_prerequisites',version_id='required',before_id='s1',after_id='s2',kind='required',reason='必修依据')
        assert not mandatory_changed(db,'old','new')
        assert mandatory_changed(db,'old','required')
        assert mandatory_changed(db,'missing-history','new')


def test_dependency_payload_ignores_only_recommendations(clients):
    from app.services.curriculum_governance import revision
    with transaction() as db:
        old=revision(db,'prerequisites','scope',[])
        suggested=revision(db,'prerequisites','scope',[{'before_id':'s1','kind':'recommended','reason':'建议'}])
        required=revision(db,'prerequisites','scope',[{'before_id':'s1','kind':'required','reason':'依据'}])
        assert not required_payload_changed(db,old,suggested)
        assert required_payload_changed(db,old,required)
        assert required_payload_changed(db,old,'missing')


def test_legacy_goal_guard_allows_advice_but_rejects_required_change(clients,monkeypatch):
    import pytest
    from fastapi import HTTPException
    from app.services import engineering_goals,curriculum_governance
    from app.core.db import run
    seed();bound=[]
    monkeypatch.setattr(engineering_goals,'context',lambda *a:{'relation_version':'baseline','skill_ids':'["s2"]'})
    monkeypatch.setattr(curriculum_governance,'bind_dependencies',lambda *a:bound.append(True))
    with transaction() as db:
        insert(db,'curriculum_relation_versions',id='baseline',payload_hash='baseline',basis='测试',active=0,created_at=now())
        insert(db,'curriculum_relation_versions',id='advice',payload_hash='advice',basis='测试',active=1,created_at=now())
        insert(db,'curriculum_skill_prerequisites',version_id='advice',before_id='s1',after_id='s2',kind='recommended',reason='建议')
        engineering_goals.validate_scope(db,'synthetic-goal')
        assert bound==[True]
        assert engineering_goals.planning_scope_warning(db,'synthetic-goal') is None
        run(db,'UPDATE curriculum_relation_versions SET active=0 WHERE active=1')
        insert(db,'curriculum_relation_versions',id='mandatory',payload_hash='mandatory',basis='测试',active=1,created_at=now())
        insert(db,'curriculum_skill_prerequisites',version_id='mandatory',before_id='s1',after_id='s2',kind='required',reason='必修')
        with pytest.raises(HTTPException) as error:engineering_goals.validate_scope(db,'synthetic-goal')
        assert error.value.status_code==409
        assert engineering_goals.planning_scope_warning(db,'synthetic-goal')
