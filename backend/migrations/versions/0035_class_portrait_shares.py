"""Student-authorized portrait sharing for a specific class."""
from alembic import op

revision = '0035'
down_revision = '0034'


def upgrade():
    op.execute("""CREATE TABLE class_portrait_shares (
        class_id TEXT NOT NULL,
        student_id TEXT NOT NULL,
        created_at TEXT NOT NULL,
        PRIMARY KEY (class_id, student_id),
        FOREIGN KEY (class_id, student_id) REFERENCES memberships(class_id, user_id) ON DELETE CASCADE
    )""")


def downgrade():
    op.drop_table('class_portrait_shares')
