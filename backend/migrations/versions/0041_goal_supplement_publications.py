"""Record publication of reviewed engineering curriculum units."""
from alembic import op

revision='0041'
down_revision='0040'

def upgrade():
    op.execute('''CREATE TABLE goal_supplement_publications(
        unit_id TEXT PRIMARY KEY REFERENCES goal_supplement_units(id),
        course_id TEXT NOT NULL REFERENCES curriculum_catalog_courses(id),
        chapter_id TEXT NOT NULL REFERENCES learning_chapters(id),
        skill_id TEXT NOT NULL REFERENCES curriculum_catalog_skills(id),
        resource_id TEXT NOT NULL REFERENCES resources(id),
        relation_version_id TEXT REFERENCES curriculum_relation_versions(id),
        question_version_ids TEXT NOT NULL,
        publisher_id TEXT NOT NULL REFERENCES users(id),
        published_at TEXT NOT NULL)''')

def downgrade():
    raise RuntimeError('Restore a verified backup to preserve published curriculum history.')
