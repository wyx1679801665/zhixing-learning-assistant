"""Ordered video tracks and independent student checkpoints."""

from alembic import op

revision = "0052_course_video"
down_revision = "0051_public_study"


def upgrade():
    op.execute("""CREATE TABLE offering_lesson_videos(
        id TEXT PRIMARY KEY, lesson_id TEXT NOT NULL REFERENCES offering_lessons(id) ON DELETE CASCADE,
        position INTEGER NOT NULL, config TEXT NOT NULL, UNIQUE(lesson_id,position))""")
    op.execute("""CREATE TABLE offering_video_progress(
        video_id TEXT NOT NULL REFERENCES offering_lesson_videos(id) ON DELETE CASCADE,
        student_id TEXT NOT NULL REFERENCES users(id), position_seconds REAL NOT NULL DEFAULT 0,
        watched_ranges TEXT NOT NULL DEFAULT '[]', watched_seconds REAL NOT NULL DEFAULT 0,
        completion_type TEXT, planned_date TEXT, started INTEGER NOT NULL DEFAULT 0,
        revision INTEGER NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY(video_id,student_id))""")
    op.execute("""INSERT INTO offering_lesson_videos SELECT lower(hex(randomblob(16))),x.lesson_id,x.position,
        json_object('source_type','local','version_id',x.version_id,'title',r.title,'source_license',coalesce(nullif(r.source_license,''),'资料库'))
        FROM offering_lesson_resources x JOIN resources r ON x.resource_id=r.id WHERE r.kind='video'""")
    op.execute("""INSERT INTO offering_video_progress(video_id,student_id,position_seconds,started,revision,updated_at)
        SELECT v.id,p.student_id,p.position_seconds,1,1,p.updated_at FROM offering_progress p
        JOIN offering_lesson_videos v ON p.lesson_id=v.lesson_id WHERE v.position=0 AND p.position_seconds>0""")


def downgrade():
    op.execute("DROP TABLE offering_video_progress")
    op.execute("DROP TABLE offering_lesson_videos")
