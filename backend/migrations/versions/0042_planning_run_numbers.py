"""Keep a stable planning number within each learning goal."""
from alembic import op

revision='0042'
down_revision='0041'


def upgrade():
    op.execute("ALTER TABLE goals ADD COLUMN next_planning_run_number INTEGER NOT NULL DEFAULT 1")
    op.execute("ALTER TABLE agent_runs ADD COLUMN sequence_number INTEGER")
    op.execute('''WITH numbered AS (
        SELECT id, ROW_NUMBER() OVER (PARTITION BY goal_id ORDER BY created_at,rowid) AS n
        FROM agent_runs
    )
    UPDATE agent_runs SET sequence_number=(SELECT n FROM numbered WHERE numbered.id=agent_runs.id)''')
    op.execute('''UPDATE goals SET next_planning_run_number=COALESCE(
        (SELECT MAX(sequence_number)+1 FROM agent_runs WHERE goal_id=goals.id),1)''')
    op.execute('CREATE UNIQUE INDEX agent_runs_goal_sequence ON agent_runs(goal_id,sequence_number)')


def downgrade():
    raise RuntimeError('Restore a verified backup to preserve stable planning numbers.')
