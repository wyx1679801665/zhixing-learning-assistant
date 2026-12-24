"""Versioned school library. Keep offering IDs and all learning records intact."""

from alembic import op

revision = "0054_school"
down_revision = "0053_unified"


def upgrade():
    op.execute("""CREATE TABLE school_versions(
        oid TEXT PRIMARY KEY REFERENCES course_offerings(id) ON DELETE CASCADE,
        series TEXT NOT NULL,number INTEGER NOT NULL,selectable INTEGER NOT NULL DEFAULT 1,
        reusable INTEGER NOT NULL DEFAULT 0,subject TEXT NOT NULL DEFAULT '',
        UNIQUE(series,number))""")
    op.execute("""INSERT INTO school_versions(oid,series,number)
        SELECT id,id,1 FROM course_offerings WHERE class_id IS NULL""")
    op.execute("""CREATE TRIGGER school_register AFTER INSERT ON course_offerings
        WHEN NEW.class_id IS NULL BEGIN
        INSERT INTO school_versions(oid,series,number) VALUES(NEW.id,NEW.id,1); END""")
    op.execute("""CREATE TABLE school_submissions(
        id TEXT PRIMARY KEY,source TEXT NOT NULL REFERENCES course_offerings(id),
        author TEXT NOT NULL REFERENCES users(id),snapshot TEXT NOT NULL,note TEXT NOT NULL,
        created TEXT NOT NULL,state TEXT NOT NULL DEFAULT 'pending',revision INTEGER NOT NULL DEFAULT 1,
        reviewer TEXT,comment TEXT,reviewed TEXT,result TEXT)""")
    op.execute(
        """CREATE UNIQUE INDEX school_pending ON school_submissions(source) WHERE state='pending'"""
    )
    op.execute("""CREATE TABLE school_adoptions(
        target TEXT PRIMARY KEY REFERENCES course_offerings(id) ON DELETE CASCADE,
        source TEXT NOT NULL REFERENCES school_versions(oid),class_id TEXT NOT NULL,
        actor TEXT NOT NULL,created TEXT NOT NULL,UNIQUE(source,class_id))""")
    op.execute("""CREATE TABLE school_checks(
        oid TEXT REFERENCES school_versions(oid) ON DELETE CASCADE,
        lid TEXT NOT NULL,state TEXT NOT NULL, note TEXT NOT NULL,PRIMARY KEY(oid,lid))""")


def downgrade():
    raise RuntimeError("Restore the pre-upgrade backup to preserve school permissions")
