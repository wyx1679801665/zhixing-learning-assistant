"""Read-only experimental review schema; not a production database adapter.

The connection must be supplied by trusted server code. Never accept a database
or approved flag from a student request. This loader does not authenticate writers.
"""


def load_reviews(db):
    # Tables deliberately have experiment-specific names: no production fallback.
    rows = db.execute('''SELECT r.version_id,r.content_sha256,r.reviewer_id
        FROM pilot_candidate_reviews r JOIN pilot_candidate_reviewers u ON u.id=r.reviewer_id
        WHERE r.approved=1 AND r.current=1 AND r.reviewed_at IS NOT NULL
        AND u.role IN ('teacher','admin') AND u.active=1''').fetchall()
    result = {}
    duplicates = set()
    for version, content_hash, reviewer in rows:
        if version in result:
            duplicates.add(version)
        result[version] = {'content_sha256': content_hash, 'reviewer_id': reviewer, 'approved': True}
    for version in duplicates:
        result.pop(version, None)
    return result
