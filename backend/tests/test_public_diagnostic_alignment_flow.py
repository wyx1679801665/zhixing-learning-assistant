from app.services import public_diagnostic
import pytest
import http.client


def prepare(monkeypatch,question_valid=True):
    monkeypatch.setattr('app.services.web_evidence.search_status',lambda:{'configured':True})
    monkeypatch.setattr('app.services.web_evidence.search_web',lambda *a,**k:[{'url':'https://icourse163.org/wrong','domain':'icourse163.org'},{'url':'https://icourse163.org/good','domain':'icourse163.org'}])
    monkeypatch.setattr('app.services.web_evidence.fetch_page',lambda url:{'title':'隔离正文','url':url,'body':'需求阶段明确用户需要和验收条件，设计阶段明确系统结构与接口，测试阶段验证规定行为。'})
    calls=[]
    def review(topic,source,question=None):
        calls.append((source['url'],question is not None))
        if question is not None:return question_valid,'passed' if question_valid else 'QUESTION_SKILL_MISMATCH'
        return source['url'].endswith('/good'),'passed' if source['url'].endswith('/good') else 'SOURCE_NOT_RELEVANT'
    monkeypatch.setattr('app.services.diagnostic_alignment.review',review)
    def model(agent,payload,**kwargs):
        assert len(payload['sources'])==1 and payload['sources'][0]['url'].endswith('/good')
        return {'questions':[{'skill_id':'lifecycle','source_index':0,'prompt':'设计阶段用于约定模块数据格式的交付物是什么？','options':['接口契约','课堂签到表','硬件型号清单','招生宣传册'],'answer':0,'explanation':'设计阶段的接口契约规定模块间交换的数据格式。'}]},'fixture'
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    return calls


def test_wrong_first_source_is_skipped_then_supported_question_is_returned(monkeypatch):
    calls=prepare(monkeypatch);report={}
    result=public_diagnostic.fill_missing([{'id':'lifecycle','name':'软件生命周期'}],report)
    assert len(result)==1 and result[0]['source']['alignment']=='passed-v1'
    assert result[0]['_evidence']['url'].endswith('/good')
    assert calls==[('https://icourse163.org/wrong',False),('https://icourse163.org/good',False),('https://icourse163.org/good',True)]
    assert 'lifecycle' not in report


def test_rejected_generated_question_is_not_returned_as_evidence(monkeypatch):
    prepare(monkeypatch,False);report={}
    assert public_diagnostic.fill_missing([{'id':'lifecycle','name':'软件生命周期'}],report)==[]
    assert '未通过知识点适配' in report['lifecycle']


@pytest.mark.parametrize('second_prompt',['接口契约的作用是什么？',' 接口契约的作用是 什么？ '])
def test_duplicate_stems_do_not_claim_independent_skill_coverage(monkeypatch,second_prompt):
    prepare(monkeypatch)
    monkeypatch.setattr('app.services.diagnostic_alignment.review',lambda *a:(True,'passed'))
    def model(agent,payload,**kwargs):
        sources=payload['sources']
        return {'questions':[{'skill_id':source['skill_id'],'source_index':i,
            'prompt':'接口契约的作用是什么？' if i==0 else second_prompt,
            'options':['明确数据格式','课程报名','课堂签到','硬件采购'],
            'answer':0,'explanation':'接口契约约定数据格式。'} for i,source in enumerate(sources)]},'fixture'
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    report={}
    assert public_diagnostic.fill_missing([{'id':'design','name':'模块设计'},{'id':'interface','name':'接口契约'}],report)==[]
    assert all('重复使用相同题干' in report[key] for key in ('design','interface'))


@pytest.mark.parametrize('error',[http.client.BadStatusLine('invalid HTTP status'),LookupError('unknown encoding: invalid-charset')])
def test_unreadable_http_page_is_skipped_without_losing_next_source(monkeypatch,error):
    prepare(monkeypatch)
    original=public_diagnostic.web_evidence.fetch_page
    def fetch(url):
        if url.endswith('/wrong'):raise error
        return original(url)
    monkeypatch.setattr('app.services.web_evidence.fetch_page',fetch)
    report={}
    questions=public_diagnostic.fill_missing([{'id':'lifecycle','name':'软件生命周期'}],report)
    assert len(questions)==1
    assert questions[0]['_evidence']['url'].endswith('/good')
    assert not report


def test_substantive_web_query_precedes_course_landing_pages(monkeypatch):
    prepare(monkeypatch)
    queries=[]
    def search(query,**kwargs):
        queries.append(query)
        return [{'url':'https://icourse163.org/good','domain':'icourse163.org'}]
    monkeypatch.setattr('app.services.web_evidence.search_web',search)
    result=public_diagnostic.fill_missing([{'id':'lifecycle','name':'软件生命周期'}])
    assert len(result)==1
    assert len(queries)==1
    assert 'site:' not in queries[0]
    assert '教程 方法 示例' in queries[0]


def test_course_landing_is_skipped_before_fetch_and_review(monkeypatch):
    calls=prepare(monkeypatch)
    monkeypatch.setattr('app.services.web_evidence.search_web',lambda *a,**k:[
        {'url':'https://www.icourse163.org/course/JIT-1001757003','domain':'www.icourse163.org'},
        {'url':'https://icourse163.org/good','domain':'icourse163.org'}])
    original=public_diagnostic.web_evidence.fetch_page
    def fetch(url):
        assert '/course/' not in url
        return original(url)
    monkeypatch.setattr('app.services.web_evidence.fetch_page',fetch)
    assert len(public_diagnostic.fill_missing([{'id':'lifecycle','name':'软件生命周期'}]))==1
    assert calls==[('https://icourse163.org/good',False),('https://icourse163.org/good',True)]


def test_authorized_material_can_generate_without_web_search(monkeypatch):
    prepare(monkeypatch)
    monkeypatch.setattr('app.services.web_evidence.search_status',lambda:{'configured':False})
    def forbidden(*a,**k):raise AssertionError('Authorized source should not trigger search')
    monkeypatch.setattr('app.services.web_evidence.search_web',forbidden)
    monkeypatch.setattr('app.services.diagnostic_alignment.review',lambda *a:(True,'passed'))
    def model(agent,payload,**kwargs):
        assert payload['sources'][0]['resource_version_id']=='version'
        return {'questions':[{'skill_id':'lifecycle','source_index':0,'prompt':'设计阶段用于约定模块数据格式的交付物是什么？',
            'options':['接口契约','课堂签到表','硬件型号清单','招生宣传册'],'answer':0,'explanation':'接口契约约定模块交换的数据格式。'}]},'fixture'
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    report={}
    source={'skill_id':'lifecycle','title':'授权正文','url':'','excerpt':'设计阶段通过接口契约明确模块之间的数据交换格式。',
        'resource_id':'resource','resource_version_id':'version','provider':'authorized_material'}
    result=public_diagnostic.fill_missing([{'id':'lifecycle','name':'软件生命周期'}],report,local_sources={'lifecycle':[source]})
    assert len(result)==1 and not report
    assert result[0]['source']['kind']=='authorized_material'
    assert result[0]['_authorized_evidence']['resource_version_id']=='version'
    assert '_evidence' not in result[0]
