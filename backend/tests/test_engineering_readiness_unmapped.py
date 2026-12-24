import pytest
from app.api import engineering_goals


@pytest.mark.parametrize('nodes',[
    [{'id':'private-node','name':'工程实践','prerequisites':[]}],
    [{'id':'mapped-node','native_skill_id':'catalog-node','course_id':'missing-course','name':'目录知识点'},
     {'id':'private-node','name':'待补充能力'}],
    [],
])
def test_readiness_handles_unmapped_nodes_and_missing_courses(clients,monkeypatch,nodes):
    monkeypatch.setattr(engineering_goals,'goal_access',lambda *a:{'id':'fixture'})
    monkeypatch.setattr(engineering_goals.service,'context',lambda *a:{'relation_version':None,'graph_version':'fixture','analysis':'{}'})
    monkeypatch.setattr(engineering_goals.service,'graph_for',lambda *a:(nodes,'fixture'))
    monkeypatch.setattr(engineering_goals.service,'bank',lambda *a:[])
    response=clients['student'].get('/api/v1/engineering-goals/fixture/readiness')
    assert response.status_code==200,response.text
    data=response.json()
    assert data['ready'] is False
    assert len(data['skills'])==len(nodes)
    assert data['courses']==[]
    for actual,node in zip(data['skills'],nodes):
        assert actual['graph_skill_id']==node['id']
        assert actual['mapped_to_catalog']==bool(node.get('native_skill_id'))
        if not node.get('native_skill_id'):
            assert actual['course_id'] is None
            assert '尚未关联课程知识点，需确认归属或补充课程' in actual['gaps']
            assert actual['materials']==[]
