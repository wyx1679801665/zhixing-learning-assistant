"""Persist public evidence and generated question drafts for content gaps."""
from alembic import op

revision = '0039'
down_revision = '0038'


def upgrade():
    op.execute('''CREATE TABLE content_gap_jobs(
        id TEXT PRIMARY KEY,
        actor_id TEXT NOT NULL REFERENCES users(id),
        goal_id TEXT REFERENCES goals(id),
        course_id TEXT REFERENCES curriculum_catalog_courses(id),
        skill_id TEXT NOT NULL,
        gap_kind TEXT NOT NULL CHECK(gap_kind IN ('diagnostic_question','practice_question','retest_question','material')),
        status TEXT NOT NULL CHECK(status IN ('found','drafted','blocked','failed')),
        detail TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL)''')
    op.execute('CREATE INDEX content_gap_jobs_scope ON content_gap_jobs(goal_id,course_id,skill_id,created_at)')
    op.execute('''CREATE TABLE external_content_candidates(
        id TEXT PRIMARY KEY,
        job_id TEXT NOT NULL REFERENCES content_gap_jobs(id),
        canonical_url TEXT NOT NULL,
        title TEXT NOT NULL,
        provider TEXT NOT NULL,
        content_hash TEXT NOT NULL,
        excerpt TEXT NOT NULL,
        resource_id TEXT REFERENCES resources(id),
        resource_version_id TEXT REFERENCES resource_versions(id),
        status TEXT NOT NULL DEFAULT 'local_draft' CHECK(status IN ('local_draft','approved','rejected')),
        created_at TEXT NOT NULL,
        UNIQUE(job_id,canonical_url,content_hash))''')
    op.execute('''CREATE TABLE question_source_citations(
        question_version_id TEXT NOT NULL REFERENCES learning_question_versions(id),
        resource_version_id TEXT NOT NULL REFERENCES resource_versions(id),
        source_url TEXT NOT NULL,
        locator TEXT NOT NULL DEFAULT '',
        excerpt_hash TEXT NOT NULL,
        created_at TEXT NOT NULL,
        PRIMARY KEY(question_version_id,resource_version_id))''')


def downgrade():
    raise RuntimeError('Restore a verified backup; generated-source provenance must not be dropped.')
