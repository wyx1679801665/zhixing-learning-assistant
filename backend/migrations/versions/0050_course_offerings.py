"""Class and school course offerings, isolated from the curriculum."""

from alembic import op

revision = "0050_offerings"
down_revision = "0049"


def upgrade():
    op.execute("""CREATE TABLE course_offerings(
        id TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES users(id),
        course_id TEXT REFERENCES curriculum_catalog_courses(id),
        class_id TEXT REFERENCES classes(id), title TEXT NOT NULL,
        description TEXT NOT NULL, prerequisites TEXT NOT NULL,
        mode TEXT NOT NULL CHECK(mode IN ('class_required','class_optional','school_optional')),
        status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','published','archived')),
        revision INTEGER NOT NULL DEFAULT 1, updated_at TEXT NOT NULL,
        CHECK((mode='school_optional')=(class_id IS NULL)))""")
    op.execute("""CREATE TABLE offering_chapters(
        id TEXT PRIMARY KEY, offering_id TEXT NOT NULL REFERENCES course_offerings(id) ON DELETE CASCADE,
        title TEXT NOT NULL, position INTEGER NOT NULL, UNIQUE(offering_id,position))""")
    op.execute("""CREATE TABLE offering_lessons(
        id TEXT PRIMARY KEY, chapter_id TEXT NOT NULL REFERENCES offering_chapters(id) ON DELETE CASCADE,
        title TEXT NOT NULL, position INTEGER NOT NULL, required INTEGER NOT NULL,
        skill_ids TEXT NOT NULL, UNIQUE(chapter_id,position))""")
    op.execute("""CREATE TABLE offering_lesson_resources(
        lesson_id TEXT NOT NULL REFERENCES offering_lessons(id) ON DELETE CASCADE,
        resource_id TEXT NOT NULL REFERENCES resources(id),
        version_id TEXT NOT NULL REFERENCES resource_versions(id),
        position INTEGER NOT NULL, PRIMARY KEY(lesson_id,position), UNIQUE(lesson_id,resource_id))""")
    op.execute("""CREATE TABLE offering_enrollments(
        offering_id TEXT NOT NULL REFERENCES course_offerings(id),
        student_id TEXT NOT NULL REFERENCES users(id), active INTEGER NOT NULL,
        PRIMARY KEY(offering_id,student_id))""")
    op.execute("""CREATE TABLE offering_progress(
        lesson_id TEXT NOT NULL REFERENCES offering_lessons(id),
        student_id TEXT NOT NULL REFERENCES users(id), position_seconds REAL NOT NULL,
        completed INTEGER NOT NULL, updated_at TEXT NOT NULL, revision INTEGER NOT NULL,
        PRIMARY KEY(lesson_id,student_id))""")
    op.execute("CREATE INDEX ix_offering_student ON offering_progress(student_id,updated_at)")


def downgrade():
    for table in (
        "offering_progress",
        "offering_enrollments",
        "offering_lesson_resources",
        "offering_lessons",
        "offering_chapters",
        "course_offerings",
    ):
        op.execute("DROP TABLE " + table)
