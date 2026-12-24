from app.services.quality_decision_frame import decision_frame
from app.services.quality_evaluation import cases


def test_server_frame_matches_all_60_expected_states_without_using_expected_status():
    examples=cases()
    assert len(examples)==60
    for case in examples:
        frame=decision_frame({key:value for key,value in case.items() if key!='expected_status'})
        assert frame['status']==case['expected_status'],case['id']
        assert frame['prerequisite_evidence_id']==case['prerequisite']['evidence_id']
        if frame['status']!='candidate':
            assert frame['tasks']==[]
            continue
        prior=[task for task in frame['tasks'] if task['role']=='prerequisite']
        target=[task for task in frame['tasks'] if task['role']=='target']
        expected_prior={'unknown':['diagnose'],'weak':['remediate','assessment'],'mastered':[]}[case['prerequisite']['state']]
        expected_target={'learn':['practice','assessment'],'review':['review','assessment'],'skip':[]}[case['target_action']]
        assert [task['kind'] for task in prior]==expected_prior,case['id']
        assert [task['kind'] for task in target]==expected_target,case['id']
        assert frame['tasks']==prior+target
        for task in frame['tasks']:
            assert task['gate']==({'evidence_id':case['prerequisite']['evidence_id'],'required_probability':.75}
                                  if task['role']=='target' and case['prerequisite']['state']!='mastered' else None)


def test_missing_assessment_asset_cannot_become_candidate():
    case=next(example for example in cases() if example['id']=='functions-01')
    assert decision_frame(case)['status']=='draft'
    available=next(example for example in cases() if example['id']=='functions-02')
    assert decision_frame(available)['status']=='candidate'
    incomplete={**available,'assets':[asset for asset in available['assets'] if asset['kind']!='assessment']}
    assert decision_frame(incomplete)=={**decision_frame(available),'status':'draft','tasks':[]}
