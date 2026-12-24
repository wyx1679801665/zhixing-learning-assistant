"""Offline gate experiment; callers must supply trusted server-side evidence.

Not an API, approval verifier, or production path builder.
"""
from hashlib import sha256


def candidate_check(*, actor_id, owner_id, mapping, budget_minutes,
                    required_minutes, diagnosis_complete, materials, questions,
                    exposed_identities, trusted_reviews, prerequisites=None):
    blocked = []
    if not actor_id or actor_id != owner_id:
        return {'status': 'blocked', 'reasons': ['owner_mismatch'], 'candidate': None}
    if not mapping or not mapping.get('course_id') or not mapping.get('skill_id'):
        blocked.append('mapping_missing')
    if type(budget_minutes) is not int or type(required_minutes) is not int or required_minutes <= 0 or budget_minutes < required_minutes:
        blocked.append('budget_insufficient')
    if diagnosis_complete is not True:
        blocked.append('diagnosis_required')
    if not isinstance(prerequisites, list):
        blocked.append('prerequisite_scope_unverified')
    else:
        for prior in prerequisites:
            if (not isinstance(prior, dict) or not prior.get('skill_id')
                    or prior.get('state') != 'mastered' or not prior.get('evidence_id')
                    or prior.get('student_id') != owner_id
                    or prior.get('current') is not True):
                blocked.append('prerequisite_evidence_insufficient')
    if not materials:
        blocked.append('material_missing')
    selected = []
    def reviewed(item):
        if not mapping or any(item.get(key) != mapping.get(key) for key in ('course_id', 'skill_id')):
            return False
        body = item.get('content')
        if not isinstance(body, str) or not body.strip() or not item.get('version_id'):
            return False
        digest = sha256(body.encode('utf-8')).hexdigest()
        review = trusted_reviews.get(item['version_id'])
        return (item.get('status') == 'published' and isinstance(review, dict)
                and review.get('content_sha256') == digest and bool(review.get('reviewer_id'))
                and review.get('approved') is True)
    if any(not reviewed(m) for m in materials):
        blocked.append('material_review_invalid')
    seen = set(exposed_identities)
    used_contents = set()
    for phase in ('diagnostic', 'practice', 'retest'):
        available = [q for q in questions if q.get('phase') == phase and reviewed(q)
                     and isinstance(q.get('identity'), str) and q['identity']
                     and q['identity'] not in seen
                     and ' '.join(q['content'].split()) not in used_contents]
        available.sort(key=lambda q: q['version_id'])
        if not available:
            blocked.append('unexposed_reviewed_question_missing:' + phase)
            continue
        q = available[0]
        seen.add(q['identity'])
        used_contents.add(' '.join(q['content'].split()))
        selected.append({'phase': phase, 'version_id': q['version_id']})
    if blocked:
        return {'status': 'blocked', 'reasons': sorted(set(blocked)), 'candidate': None}
    return {'status': 'offline_candidate', 'reasons': [],
            'candidate': {'course_id': mapping['course_id'], 'skill_id': mapping['skill_id'],
                          'material_versions': [m['version_id'] for m in materials],
                          'question_versions': selected, 'minutes': required_minutes,
                          'formal_path_eligible': False}}
