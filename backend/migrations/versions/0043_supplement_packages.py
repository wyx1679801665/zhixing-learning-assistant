"""Persist supplement mapping drafts and prerequisite generation work."""
from alembic import op

revision='0043'
down_revision='0042'

def upgrade():
    op.execute('''CREATE TABLE supplement_packages(
        unit_id TEXT PRIMARY KEY REFERENCES goal_supplement_units(id),
        version INTEGER NOT NULL DEFAULT 1,
        payload TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL)''')

def downgrade():
    raise RuntimeError('Restore a verified backup to preserve mapping drafts.')
