"""Opt-in open-response rubric identities; no material is approved by migration."""
from alembic import op
revision='0045'
down_revision='0044'


def upgrade():
    op.execute('''CREATE TABLE open_rubric_versions(id TEXT PRIMARY KEY,question_id TEXT NOT NULL,
      prompt_hash TEXT NOT NULL,skill_id TEXT NOT NULL,payload TEXT NOT NULL,content_hash TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'draft',reviewer_id TEXT REFERENCES users(id),created_at TEXT NOT NULL)''')
    op.execute('''CREATE TABLE task_open_rubric_bindings(task_id TEXT PRIMARY KEY REFERENCES tasks(id),
      question_id TEXT NOT NULL,rubric_id TEXT NOT NULL REFERENCES open_rubric_versions(id),
      prompt_hash TEXT NOT NULL,actor_id TEXT NOT NULL REFERENCES users(id),created_at TEXT NOT NULL)''')
    op.execute('''CREATE TRIGGER open_rubric_immutable BEFORE UPDATE ON open_rubric_versions
      BEGIN SELECT RAISE(ABORT,'Create a new rubric version'); END''')
    op.execute('''CREATE TRIGGER open_rubric_no_delete BEFORE DELETE ON open_rubric_versions
      BEGIN SELECT RAISE(ABORT,'Retain rubric history'); END''')


def downgrade():
    raise RuntimeError('Restore a verified backup to retain grading identities.')
