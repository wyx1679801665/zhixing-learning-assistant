"""Restore main-only tables for databases already past local revision 0031."""
from alembic import op
from sqlalchemy import inspect

revision="0053_unified"
down_revision="0052_course_video"

def main_0029():
    op.execute('''CREATE TABLE course_reviewers(
        course_id TEXT NOT NULL REFERENCES curriculum_catalog_courses(id),
        teacher_id TEXT NOT NULL REFERENCES users(id),
        assigned_by TEXT NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,
        PRIMARY KEY(course_id,teacher_id))''')

def main_0030():
    op.execute('''CREATE TABLE project_submissions(
        id TEXT PRIMARY KEY,
        rubric_id TEXT NOT NULL REFERENCES learning_project_rubrics(id),
        course_id TEXT NOT NULL REFERENCES curriculum_catalog_courses(id),
        student_id TEXT NOT NULL REFERENCES users(id),
        version INTEGER NOT NULL,
        code_text TEXT NOT NULL,
        test_code TEXT NOT NULL,
        observed TEXT NOT NULL,
        input_contract TEXT NOT NULL,
        explanation TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('submitted','graded','revision_requested')),
        created_at TEXT NOT NULL,
        UNIQUE(rubric_id,student_id,version)
    )''')
    op.execute('CREATE INDEX ix_project_submissions_course_status ON project_submissions(course_id,status,created_at)')
    op.execute('''CREATE TABLE project_reviews(
        id TEXT PRIMARY KEY,
        submission_id TEXT NOT NULL UNIQUE REFERENCES project_submissions(id),
        teacher_id TEXT NOT NULL REFERENCES users(id),
        criterion_scores TEXT NOT NULL,
        total_score INTEGER NOT NULL,
        requires_revision INTEGER NOT NULL,
        comment TEXT NOT NULL,
        created_at TEXT NOT NULL
    )''')


def main_0031():
    op.execute("""CREATE TABLE discovery_drafts (
        id TEXT PRIMARY KEY, student_id TEXT NOT NULL REFERENCES users(id),
        request_key TEXT NOT NULL, description TEXT NOT NULL, created_at TEXT NOT NULL,
        status TEXT NOT NULL, revision INTEGER NOT NULL, content TEXT NOT NULL,
        UNIQUE(student_id,request_key))""")



def upgrade():
    tables=set(inspect(op.get_bind()).get_table_names())
    if "course_reviewers" not in tables: main_0029()
    if ("project_submissions" in tables)!=("project_reviews" in tables):
        raise RuntimeError("Incomplete project review tables")
    if "project_submissions" not in tables: main_0030()
    if "discovery_drafts" not in tables:main_0031()


def downgrade():
    # Main databases owned these tables before 0032. Never drop their rows.
    pass
