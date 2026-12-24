"""Summarize compatible offline audit reports. No eligibility is granted."""
import argparse
import json
from pathlib import Path


def summarize(folder):
    folder=Path(folder)
    def read(name):return json.loads((folder/name).read_text(encoding='utf-8-sig'))
    flow=read('goal-flow-audit.json')['goals']
    budget=read('dated-budget-probe.json')['items']
    deps=read('dependency-evidence-audit.json')['goals']
    indexed=[]
    for rows in (flow,budget,deps):
        table={r['goal_ref']:r for r in rows}
        if len(table)!=len(rows):raise ValueError('Duplicate goal reference')
        indexed.append(table)
    if any(set(table)!=set(indexed[0]) for table in indexed):raise ValueError('Audit goal sets differ')
    output=[]
    for ref in sorted(indexed[0]):
        f,b,d=(t[ref] for t in indexed)
        blockers=set(d['blockers'])
        # The flow inventory's generic freshness marker is superseded only by
        # the more specific dependency audit, not by a budget probe.
        blockers.update(x for x in f['blockers'] if x!='curriculum_snapshot_and_evidence_freshness_unverified')
        if b['status']!='probe_fits':blockers.add('dated_budget_probe_blocked')
        blockers.update(('full_workload_budget_unverified','canonical_material_scope_adapter_pending',
                         'prerequisite_evidence_policy_pending','formal_acceptance_not_implemented',
                         'teaching_material_approval_for_new_integration_pending'))
        output.append({'goal_ref':ref,'flow':f['flow'],'dependency_binding_matches':not d['blockers'],
                       'budget_probe_fits':b['status']=='probe_fits','blockers':sorted(blockers),
                       'formal_path_eligible':False})
    return {'scope':'offline_summary_not_release_approval','goals':output,
            'warning':'Input reports must belong to the same snapshot; this tool does not yet authenticate their provenance.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('folder');args=parser.parse_args()
    print(json.dumps(summarize(args.folder),ensure_ascii=False,indent=2))
