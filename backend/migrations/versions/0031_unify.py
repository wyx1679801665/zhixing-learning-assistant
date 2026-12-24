"""Unify the two 0031 histories without deleting or reassigning existing IDs."""
from alembic import op
from sqlalchemy import inspect

revision = "0031_unify"
down_revision = "0031"

def local_0029():
    op.execute('''CREATE TABLE tutor_runs(id TEXT PRIMARY KEY,actor_id TEXT NOT NULL REFERENCES users(id),
        course_id TEXT NOT NULL REFERENCES curriculum_catalog_courses(id),skill_id TEXT NOT NULL REFERENCES curriculum_catalog_skills(id),
        request_key TEXT NOT NULL,mode TEXT NOT NULL,level INTEGER NOT NULL,question TEXT NOT NULL,
        assessment_item_id TEXT,model_config_id TEXT REFERENCES model_configs(id),status TEXT NOT NULL,
        sources TEXT NOT NULL DEFAULT '[]',result TEXT NOT NULL DEFAULT '{}',error_code TEXT,
        elapsed_ms INTEGER,created_at TEXT NOT NULL,finished_at TEXT,UNIQUE(actor_id,request_key))''')
    op.execute('CREATE INDEX tutor_history ON tutor_runs(actor_id,course_id,created_at)')

GROUP_0029 = {'tutor_runs'}

def local_0030():
    for sql in [
        '''CREATE TABLE project_workspaces(goal_id TEXT PRIMARY KEY REFERENCES goals(id),
        spec TEXT NOT NULL,version INTEGER NOT NULL DEFAULT 1,progress_version INTEGER NOT NULL DEFAULT 0,auto_last_key TEXT,auto_error TEXT,created_at TEXT NOT NULL)''',
        '''CREATE TABLE project_delivery_plans(id TEXT PRIMARY KEY,goal_id TEXT NOT NULL REFERENCES goals(id),
        status TEXT NOT NULL,payload TEXT NOT NULL,fingerprint TEXT NOT NULL,mode TEXT NOT NULL,created_at TEXT NOT NULL)''',
        "CREATE UNIQUE INDEX one_project_delivery_plan ON project_delivery_plans(goal_id) WHERE status='active'",
        '''CREATE TABLE project_milestones(id TEXT PRIMARY KEY,goal_id TEXT NOT NULL REFERENCES goals(id),
        milestone_key TEXT NOT NULL,payload TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'not_started',
        actual_minutes INTEGER NOT NULL DEFAULT 0,UNIQUE(goal_id,milestone_key))''',
        '''CREATE TABLE project_deliveries(id TEXT PRIMARY KEY,milestone_id TEXT NOT NULL REFERENCES project_milestones(id),
        plan_id TEXT NOT NULL REFERENCES project_delivery_plans(id),student_id TEXT NOT NULL REFERENCES users(id),
        revision INTEGER NOT NULL,snapshot TEXT NOT NULL,evidence TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',
        created_at TEXT NOT NULL,UNIQUE(milestone_id,revision))''',
        '''CREATE TABLE project_delivery_reviews(id TEXT PRIMARY KEY,delivery_id TEXT NOT NULL REFERENCES project_deliveries(id),
        reviewer_id TEXT NOT NULL REFERENCES users(id),accepted INTEGER NOT NULL,checks TEXT NOT NULL,comment TEXT NOT NULL,created_at TEXT NOT NULL)''',
        '''CREATE TABLE project_worklogs(id TEXT PRIMARY KEY,student_id TEXT NOT NULL REFERENCES users(id),
        goal_id TEXT,source_id TEXT,class_id TEXT,minutes INTEGER NOT NULL,created_at TEXT NOT NULL)''',
        'CREATE INDEX project_delivery_history ON project_deliveries(milestone_id,revision)',
    ]:op.execute(sql)


GROUP_0030 = {'project_workspaces', 'project_delivery_reviews', 'project_delivery_plans', 'project_milestones', 'project_deliveries', 'project_worklogs'}

def local_0031():
    for sql in [
        '''CREATE TABLE knowledge_id_aliases(namespace TEXT NOT NULL,alias TEXT NOT NULL,
        skill_id TEXT NOT NULL REFERENCES curriculum_catalog_skills(id),
        PRIMARY KEY(namespace,alias))''',
        '''CREATE TABLE curriculum_object_revisions(id TEXT PRIMARY KEY,object_type TEXT NOT NULL,
        object_id TEXT NOT NULL,content_hash TEXT NOT NULL,payload TEXT NOT NULL,created_at TEXT NOT NULL,
        UNIQUE(object_type,object_id,content_hash))''',
        '''CREATE TABLE curriculum_validation_events(id TEXT PRIMARY KEY,revision_id TEXT NOT NULL
        REFERENCES curriculum_object_revisions(id),method TEXT NOT NULL,status TEXT NOT NULL,
        checks TEXT NOT NULL,reviewer_id TEXT REFERENCES users(id),created_at TEXT NOT NULL)''',
        '''CREATE TABLE goal_curriculum_dependencies(goal_id TEXT NOT NULL REFERENCES goals(id),
        object_type TEXT NOT NULL,object_id TEXT NOT NULL,revision_id TEXT NOT NULL
        REFERENCES curriculum_object_revisions(id),PRIMARY KEY(goal_id,object_type,object_id))''',
        "INSERT INTO knowledge_id_aliases SELECT 'canonical',id,id FROM curriculum_catalog_skills",
        "INSERT INTO knowledge_id_aliases SELECT 'legacy_catalog','catalog:'||id,id FROM curriculum_catalog_skills",
        "INSERT OR IGNORE INTO knowledge_id_aliases SELECT 'graph:'||graph_version,graph_skill_id,skill_id FROM curriculum_graph_mappings",
        "CREATE TRIGGER curriculum_revision_no_update BEFORE UPDATE ON curriculum_object_revisions BEGIN SELECT RAISE(ABORT,'immutable curriculum revision'); END",
        "CREATE TRIGGER curriculum_validation_no_update BEFORE UPDATE ON curriculum_validation_events BEGIN SELECT RAISE(ABORT,'immutable validation event'); END",
    ]:op.execute(sql)


GROUP_0031 = {'curriculum_validation_events', 'goal_curriculum_dependencies', 'knowledge_id_aliases', 'curriculum_object_revisions'}

def upgrade():
    present=set(inspect(op.get_bind()).get_table_names())
    for tables,install in [(GROUP_0029,local_0029),(GROUP_0030,local_0030),(GROUP_0031,local_0031)]:
        if tables <= present:
            continue
        if tables & present:
            raise RuntimeError("Incomplete 0031 schema; restore a consistent backup")
        install()


def downgrade():
    raise RuntimeError("Restore the pre-upgrade backup to preserve history")
