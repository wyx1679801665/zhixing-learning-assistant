"""Editable profile details associated with each student."""
from alembic import op

revision = '0034'
down_revision = '0033'


def upgrade():
    op.execute("""CREATE TABLE learner_profile_details (
        student_id TEXT PRIMARY KEY REFERENCES users(id),
        grade INTEGER CHECK(grade BETWEEN 1 AND 4),
        updated_at TEXT NOT NULL
    )""")


def downgrade():
    op.drop_table('learner_profile_details')
