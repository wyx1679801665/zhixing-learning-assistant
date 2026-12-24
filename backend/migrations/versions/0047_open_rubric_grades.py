from alembic import op
revision='0047'
down_revision='0046'


def upgrade():
    op.execute('''CREATE TABLE open_rubric_grades(id TEXT PRIMARY KEY,attempt_id TEXT NOT NULL REFERENCES attempts(id),
      version INTEGER NOT NULL,actor_id TEXT NOT NULL REFERENCES users(id),request_key TEXT NOT NULL,
      payload_hash TEXT NOT NULL,result TEXT NOT NULL,created_at TEXT NOT NULL,
      UNIQUE(attempt_id,version),UNIQUE(actor_id,request_key))''')
    for action in ('UPDATE','DELETE'):
        op.execute(f'''CREATE TRIGGER open_rubric_grades_{action.lower()} BEFORE {action} ON open_rubric_grades
        BEGIN SELECT RAISE(ABORT,'Append a new grade version'); END''')


def downgrade():raise RuntimeError('Restore a verified backup.')
