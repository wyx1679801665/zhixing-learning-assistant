import json

from app.services.quality_policy import config_fingerprint, connection_evaluation


def test_successful_recheck_preserves_valid_active_override():
    config = {'id': 'model-1', 'status': 'active', 'model': 'qwen-plus',
              'endpoint': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
              'secret_env': 'DASHSCOPE_API_KEY', 'timeout_seconds': 45,
              'max_tokens': 2048, 'temperature': .2, 'prompt_version': 'v1'}
    override = {'enabled': True, 'reason': '管理员已复核', 'actor_id': 'admin',
                'config_fingerprint': config_fingerprint(config)}
    config['evaluation'] = json.dumps({'json_ok': True, 'quality_override': override})
    checked = connection_evaluation(config, True, 'now')
    assert checked['quality_override'] == override
    assert checked['json_ok'] is True
    assert 'quality_override' not in connection_evaluation(config, False, 'now')
    config['model'] = 'another-model'
    assert 'quality_override' not in connection_evaluation(config, True, 'now')
