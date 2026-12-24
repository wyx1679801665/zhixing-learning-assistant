from alembic import op
revision='0048'
down_revision='0047'

def upgrade():
    op.execute('''CREATE TABLE diagnostic_preparations(
        id TEXT PRIMARY KEY,goal_id TEXT NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
        student_id TEXT NOT NULL REFERENCES users(id),goal_version INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'queued',diagnosis_id TEXT,error_code TEXT,message TEXT,
        created_at TEXT NOT NULL,updated_at TEXT NOT NULL)''')
    op.execute("CREATE UNIQUE INDEX diagnostic_preparation_active ON diagnostic_preparations(goal_id,goal_version) WHERE status IN ('queued','running')")

def downgrade():raise RuntimeError('Restore a verified backup.')
