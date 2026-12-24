"""Persist model-generated engineering curriculum units for human review."""
from alembic import op

revision='0040'
down_revision='0039'

def upgrade():
    op.execute('''CREATE TABLE goal_supplement_units(
        id TEXT PRIMARY KEY,
        proposal_id TEXT NOT NULL REFERENCES project_goal_proposals(id),
        student_id TEXT NOT NULL REFERENCES users(id),
        ordinal INTEGER NOT NULL,
        payload TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('pending_review','approved','rejected')),
        reviewer_id TEXT REFERENCES users(id),
        review_comment TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        reviewed_at TEXT,
        UNIQUE(proposal_id,ordinal))''')
    op.execute('CREATE INDEX goal_supplement_review_queue ON goal_supplement_units(status,created_at)')

def downgrade():
    raise RuntimeError('Restore a verified backup to preserve reviewed engineering content.')
