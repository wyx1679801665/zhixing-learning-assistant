"""Retain invalid question evidence with an explicit exclusion record."""
from alembic import op

revision='0044'
down_revision='0043'

def upgrade():
    op.execute('''CREATE TABLE observation_exclusions(
        observation_id TEXT PRIMARY KEY REFERENCES observations(id),
        reason TEXT NOT NULL,reviewer_id TEXT NOT NULL REFERENCES users(id),created_at TEXT NOT NULL)''')

def downgrade():
    raise RuntimeError('Restore a verified backup to retain correction history.')
