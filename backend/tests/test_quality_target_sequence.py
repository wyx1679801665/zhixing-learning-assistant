from app.services.quality_rubric import checks


def test_target_tasks_must_match_fixed_sequence():
    case = {
        'contract': 'teaching-v4', 'sources': [], 'assets': [],
        'expected_status': 'candidate', 'target_action': 'learn',
        'prerequisite': {'state': 'mastered', 'skill_id': 'prior', 'evidence_id': 'e1'},
        'skill_id': 'target', 'budget_minutes': 30, 'preference': '文本',
    }
    response = {
        'status': 'candidate', 'reason': '按任务顺序学习并完成测评',
        'target_action': 'learn', 'prerequisite_decision': 'proceed',
        'prerequisite_evidence_id': 'e1',
        'tasks': [{'role': 'target', 'skill_id': 'target', 'kind': kind, 'minutes': 1}
                  for kind in ('practice', 'assessment')],
    }
    assert checks(case, response)['target_policy']
    response['tasks'].insert(1, {'role': 'target', 'skill_id': 'target', 'kind': 'read', 'minutes': 1})
    assert not checks(case, response)['target_policy']
    response['tasks'] = list(reversed(response['tasks'][:2]))
    assert not checks(case, response)['target_policy']
