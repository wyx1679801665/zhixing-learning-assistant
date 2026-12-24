from app.core.db import transaction,one
import pytest

URL='/api/v1/admin/diagnostics/generation-preview'
TOPICS=[{'id':'requirements','name':'需求获取与用例建模'},{'id':'design','name':'模块设计与接口契约'}]


def question(skill):
    return {'id':'preview-'+skill,'skill':skill,'prompt':'接口契约约定什么？','options':['交互','签到','报名','采购'],
        'answer':'0','explanation':'约定交互。','_evidence':{'excerpt':'internal source'}}


@pytest.mark.parametrize('complete',[True,False])
def test_generation_preview_reports_exact_coverage_without_learning_writes(clients,monkeypatch,complete):
    def generate(topics,report):
        assert topics==TOPICS
        report['design']='题目未通过知识点适配、场景或答案审查'
        return [question(t['id']) for t in topics[:2 if complete else 1]]
    monkeypatch.setattr('app.services.public_diagnostic.fill_missing',generate)
    tables=('goals','paths','diagnoses','attempts','observations','resources','resource_versions',
        'question_source_citations','learning_questions','learning_question_versions','external_content_candidates')
    with transaction() as db:before={t:one(db,'SELECT count(*) n FROM '+t)['n'] for t in tables}
    response=clients['admin'].post(URL,json={'topics':TOPICS})
    assert response.status_code==200,response.text
    data=response.json()
    assert data['complete']==complete
    assert data['coverage']=={'required':2,'mapped':2 if complete else 1}
    assert data['preview_only'] and not any(data[k] for k in ('paper_created','learning_evidence_written','published'))
    assert all('_evidence' not in q for q in data['questions'])
    if not complete:assert data['missing']==[{'id':'design','name':TOPICS[1]['name'],'reason':'题目未通过知识点适配、场景或答案审查'}]
    with transaction() as db:assert before=={t:one(db,'SELECT count(*) n FROM '+t)['n'] for t in tables}


def test_unauthorized_preview_never_invokes_generation(clients,monkeypatch):
    def forbidden(*a):raise AssertionError('Unauthorized generation')
    monkeypatch.setattr('app.services.public_diagnostic.fill_missing',forbidden)
    for role in ('student','teacher'):
        assert clients[role].post(URL,json={'topics':TOPICS}).status_code==403


@pytest.mark.parametrize('topics',[[],TOPICS*2,[TOPICS[0],TOPICS[0]],[{'id':' ','name':'name'}],[{'id':'id','name':' '}]] )
def test_invalid_topics_rejected_before_generation(clients,monkeypatch,topics):
    def forbidden(*a):raise AssertionError('Invalid generation')
    monkeypatch.setattr('app.services.public_diagnostic.fill_missing',forbidden)
    assert clients['admin'].post(URL,json={'topics':topics}).status_code==422
