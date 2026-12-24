from alembic import op
revision='0049'
down_revision='0048'

def upgrade():
    op.execute('''CREATE TABLE diagnostic_candidates(
        goal_id TEXT NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
        student_id TEXT NOT NULL REFERENCES users(id),goal_version INTEGER NOT NULL,
        graph_version TEXT NOT NULL,skill_id TEXT NOT NULL,contract TEXT NOT NULL,
        question TEXT NOT NULL,updated_at TEXT NOT NULL,
        PRIMARY KEY(goal_id,goal_version,graph_version,skill_id,contract))''')

def downgrade():raise RuntimeError('Restore a verified backup.')
