"""Personal daily study minutes for scheduling."""
from alembic import op

revision = '0033'
down_revision = '0032'


def upgrade():
    op.execute("""CREATE TABLE personal_study_time (
        student_id TEXT NOT NULL REFERENCES users(id),
        local_date TEXT NOT NULL,
        minutes INTEGER NOT NULL CHECK(minutes BETWEEN 0 AND 1440),
        version INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        PRIMARY KEY (student_id, local_date)
    )""")


def downgrade():
    op.drop_table('personal_study_time')
