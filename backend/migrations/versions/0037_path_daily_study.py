"""Daily path study records and frozen model questions."""
from alembic import op

revision = '0037'
down_revision = '0036'


def upgrade():
    op.execute("""CREATE TABLE path_daily_study (
        id TEXT PRIMARY KEY, path_id TEXT NOT NULL REFERENCES paths(id),
        item_id TEXT NOT NULL, student_id TEXT NOT NULL REFERENCES users(id),
        local_date TEXT NOT NULL, minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 1440),
        content TEXT NOT NULL, questions TEXT, error TEXT,
        attempt_id TEXT REFERENCES attempts(id), model_config_id TEXT REFERENCES model_configs(id),
        created_at TEXT NOT NULL, UNIQUE(path_id,item_id,local_date))""")
    op.execute('CREATE INDEX path_daily_study_student_date ON path_daily_study(student_id,local_date)')


def downgrade():
    raise RuntimeError('Restore a backup to preserve daily study evidence.')
