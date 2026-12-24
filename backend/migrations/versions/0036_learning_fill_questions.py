"""Typed short answers in the curriculum question bank."""
from alembic import op

revision = '0036'
down_revision = '0035'


def upgrade():
    op.execute("ALTER TABLE learning_question_versions ADD COLUMN kind TEXT NOT NULL DEFAULT 'choice' CHECK(kind IN ('choice','fill'))")
    op.execute("ALTER TABLE learning_responses ADD COLUMN submitted_text TEXT")
    op.execute("""CREATE TRIGGER learning_question_kind_immutable BEFORE UPDATE OF kind ON learning_question_versions
        BEGIN SELECT RAISE(ABORT,'create a new question version'); END""")


def downgrade():
    raise RuntimeError('Restore a verified backup; fill-in responses must be preserved.')
