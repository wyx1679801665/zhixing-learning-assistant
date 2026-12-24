"""Share stable knowledge points across courses and chapters."""
from alembic import op

revision = '0038'
down_revision = '0037'


def rebuild(connection, table, changes):
    schema = connection.exec_driver_sql(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).scalar_one()
    ancillary = connection.exec_driver_sql(
        "SELECT sql FROM sqlite_master WHERE tbl_name=? AND type IN ('index','trigger') AND sql IS NOT NULL",
        (table,),
    ).scalars().all()
    temporary = table + '_new'
    schema = schema.replace('CREATE TABLE ' + table, 'CREATE TABLE ' + temporary, 1)
    for before, after in changes:
        if before not in schema:
            raise RuntimeError('Unexpected relationship schema for ' + table)
        schema = schema.replace(before, after, 1)
    connection.exec_driver_sql(schema)
    columns = ','.join('"' + row[1] + '"' for row in connection.exec_driver_sql('PRAGMA table_info(' + table + ')'))
    connection.exec_driver_sql(f'INSERT INTO {temporary}({columns}) SELECT {columns} FROM {table}')
    connection.exec_driver_sql(f'DROP TABLE {table}')
    connection.exec_driver_sql(f'ALTER TABLE {temporary} RENAME TO {table}')
    for statement in ancillary:
        connection.exec_driver_sql(statement)


def upgrade():
    with op.get_context().autocommit_block():
        connection = op.get_bind()
        connection.exec_driver_sql('PRAGMA foreign_keys=OFF')
        try:
            connection.exec_driver_sql('BEGIN IMMEDIATE')
            connection.exec_driver_sql("""CREATE TABLE curriculum_course_skills(
                course_id TEXT NOT NULL REFERENCES curriculum_catalog_courses(id),
                skill_id TEXT NOT NULL REFERENCES curriculum_catalog_skills(id),
                PRIMARY KEY(course_id,skill_id), UNIQUE(skill_id,course_id))""")
            connection.exec_driver_sql("""INSERT INTO curriculum_course_skills(course_id,skill_id)
                SELECT course_id,id FROM curriculum_catalog_skills""")
            connection.exec_driver_sql("""CREATE TRIGGER curriculum_skill_origin_link
                AFTER INSERT ON curriculum_catalog_skills BEGIN
                INSERT INTO curriculum_course_skills(course_id,skill_id) VALUES(NEW.course_id,NEW.id);
                END""")
            old_fk = 'REFERENCES curriculum_catalog_skills(id,course_id)'
            new_fk = 'REFERENCES curriculum_course_skills(skill_id,course_id)'
            rebuild(connection,'learning_skill_chapters',[
                ('skill_id TEXT PRIMARY KEY','skill_id TEXT NOT NULL'),
                ('FOREIGN KEY(skill_id,course_id)', 'PRIMARY KEY(chapter_id,skill_id), FOREIGN KEY(skill_id,course_id)'),
                (old_fk,new_fk)])
            rebuild(connection,'learning_material_links',[
                ('UNIQUE(skill_id,resource_version_id)','UNIQUE(course_id,skill_id,resource_version_id)'),
                (old_fk,new_fk)])
            rebuild(connection,'learning_question_versions',[(old_fk,new_fk)])
            connection.exec_driver_sql('CREATE INDEX learning_chapters_by_skill ON learning_skill_chapters(course_id,skill_id)')
            if connection.exec_driver_sql('PRAGMA foreign_key_check').first():
                raise RuntimeError('Curriculum migration found an invalid foreign key')
            connection.exec_driver_sql('COMMIT')
        except Exception:
            connection.exec_driver_sql('ROLLBACK')
            raise
        finally:
            connection.exec_driver_sql('PRAGMA foreign_keys=ON')


def downgrade():
    raise RuntimeError('Restore a verified backup to preserve shared curriculum relationships.')
