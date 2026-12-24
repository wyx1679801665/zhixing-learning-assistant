from app.services import quality_evaluation


def test_repair_regression_keeps_best_provider_attempt(monkeypatch):
    responses = iter([{'score': 2}, {'score': 1}, {'score': 1}])
    monkeypatch.setattr(quality_evaluation, 'grade',
                        lambda case, response: {'first': response['score'] >= 1,
                                                'second': response['score'] >= 2,
                                                'third': False})
    result = quality_evaluation.evaluate_case({}, {'id': 'case-1'},
                                               lambda config, payload: next(responses))
    assert result['selected_attempt'] == 1
    assert result['response'] == {'score': 2}
    assert result['automated_pass'] is False
    assert result['repair_count'] == 2
    assert len(result['attempts']) == 3


def test_passing_repair_is_selected(monkeypatch):
    responses = iter([{'score': 1}, {'score': 2}])
    monkeypatch.setattr(quality_evaluation, 'grade',
                        lambda case, response: {'enough': response['score'] == 2})
    result = quality_evaluation.evaluate_case({}, {'id': 'case-2'},
                                               lambda config, payload: next(responses))
    assert result['selected_attempt'] == 2
    assert result['automated_pass'] is True
    assert len(result['attempts']) == 2
