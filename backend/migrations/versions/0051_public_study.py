"""Curated optional links and learner self-reports."""

from alembic import op

revision = "0051_public_study"
down_revision = "0050_offerings"


def upgrade():
    op.execute("""CREATE TABLE lesson_extensions(
        lesson_id TEXT NOT NULL REFERENCES offering_lessons(id) ON DELETE CASCADE,
        link_key TEXT NOT NULL,position INTEGER NOT NULL,
        PRIMARY KEY(lesson_id,link_key))""")
    op.execute("""CREATE TABLE extension_visits(
        lesson_id TEXT NOT NULL,link_key TEXT NOT NULL,
        student_id TEXT NOT NULL REFERENCES users(id),visited_at TEXT NOT NULL,
        finished_at TEXT,PRIMARY KEY(lesson_id,link_key,student_id),
        FOREIGN KEY(lesson_id,link_key) REFERENCES lesson_extensions(lesson_id,link_key) ON DELETE CASCADE)""")


def downgrade():
    op.execute("DROP TABLE extension_visits")
    op.execute("DROP TABLE lesson_extensions")
