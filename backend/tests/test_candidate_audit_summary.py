import importlib.util,json
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('audit_summary',Path(__file__).resolve().parents[2]/'scripts/summarize_candidate_audits.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def files(folder):
    payloads={'goal-flow-audit.json':{'goals':[{'goal_ref':'goal','flow':'ordinary','blockers':['curriculum_snapshot_and_evidence_freshness_unverified']}]},
              'dated-budget-probe.json':{'items':[{'goal_ref':'goal','status':'probe_fits'}]},
              'dependency-evidence-audit.json':{'goals':[{'goal_ref':'goal','blockers':[]}]}}
    for name,payload in payloads.items():(folder/name).write_text(json.dumps(payload))


def test_summary_never_upgrades_partial_evidence_to_approval(tmp_path):
    files(tmp_path);r=module.summarize(tmp_path)['goals'][0]
    assert r['dependency_binding_matches'] and r['budget_probe_fits']
    assert not r['formal_path_eligible'] and 'full_workload_budget_unverified' in r['blockers']


def test_incompatible_goal_sets_are_rejected(tmp_path):
    files(tmp_path)
    (tmp_path/'dated-budget-probe.json').write_text(json.dumps({'items':[]}))
    with pytest.raises(ValueError):module.summarize(tmp_path)
