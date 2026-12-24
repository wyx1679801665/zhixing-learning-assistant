from app.services.diagnostic_coverage import summarize

GRAPH=[{'id':'a','name':'需求','prerequisites':[]},{'id':'b','name':'设计','prerequisites':['a']}]

def test_repeated_questions_do_not_inflate_skill_coverage():
    result=summarize(GRAPH,['b'],[{'skill':'b'}]*3)
    assert result['mapped_skill_count']==1 and result['required_skill_count']==2
    assert not result['complete'] and result['missing_skills']==[{'id':'a','name':'需求'}]

def test_unrelated_question_is_not_counted_as_coverage():
    result=summarize(GRAPH,['b'],[{'skill':'a'},{'skill':'unrelated'}])
    assert result['mapped_skill_count']==1 and result['out_of_scope_question_count']==1
    assert not result['complete']

def test_full_mapping_retains_historical_version_warning():
    result=summarize(GRAPH,['b'],[{'skill':'a'},{'skill':'b'}],False)
    assert result['complete'] and not result['target_version_matches']
    assert '不代表' in result['meaning']
