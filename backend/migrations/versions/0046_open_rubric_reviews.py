"""Append-only rubric review evidence; no automatic approvals."""
from alembic import op
revision='0046'
down_revision='0045'


def upgrade():
    op.execute('''CREATE TABLE open_rubric_reviews(id TEXT PRIMARY KEY,rubric_id TEXT NOT NULL REFERENCES open_rubric_versions(id),
      content_hash TEXT NOT NULL,reviewer_id TEXT NOT NULL REFERENCES users(id),approved INTEGER NOT NULL,
      checks TEXT NOT NULL,evidence TEXT NOT NULL,created_at TEXT NOT NULL)''')
    for action in ('UPDATE','DELETE'):
        op.execute(f'''CREATE TRIGGER open_rubric_reviews_{action.lower()} BEFORE {action} ON open_rubric_reviews
          BEGIN SELECT RAISE(ABORT,'Append a new rubric review'); END''')


def downgrade():raise RuntimeError('Restore a verified backup.')
