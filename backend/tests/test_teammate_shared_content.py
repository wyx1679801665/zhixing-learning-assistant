from app.core.db import insert, one, transaction

P = '/api/v1'


def test_shared_skill_gap_draft_stays_in_requested_course(clients, monkeypatch):
    with transaction() as db:
        for cid in ('shared-origin', 'shared-target'):
            insert(db, 'curriculum_catalog_courses', id=cid, name=cid, category='test',
                   elective=0, assessment_mode='single_choice', status='published', source_basis='test')
        insert(db, 'curriculum_catalog_skills', id='shared-skill', course_id='shared-origin',
               name='共享知识点', status='project_technical_checked')
    admin = clients['admin']
    linked = admin.post(P + '/admin/learning/courses/shared-target/skills',
                        json={'skill_id': 'shared-skill'})
    assert linked.status_code == 200, linked.text
    assert clients['student'].post(P + '/admin/learning/courses/shared-target/skills',
                                   json={'skill_id': 'shared-skill'}).status_code == 403
    assert admin.post(P + '/admin/learning/courses/shared-target/skills',
                      json={'skill_id': 'shared-skill'}).status_code == 200
    target = clients['student'].get(P + '/learning/courses/shared-target')
    assert target.status_code == 200, target.text
    assert [skill['id'] for skill in target.json()['skills']] == ['shared-skill']

    def generated(nodes, report):
        return [{'skill': 'shared-skill', 'prompt': '示例题？',
                 'options': ['正确', '错误'], 'answer': 0, 'explanation': '公开正文支持正确选项',
                 'source': {'kind': 'public_reference'},
                 '_evidence': {'url': 'https://example.org/lesson', 'title': '公开课',
                               'excerpt': '这是供测试使用的公开课程正文，说明示例题的正确答案。课程还解释了相关条件、反例和适用范围，供审核人员逐项核对。'}}]

    monkeypatch.setattr('app.services.public_diagnostic.fill_missing', generated)
    monkeypatch.setattr('app.services.curriculum_governance.check_question', lambda *args: {'status': 'passed'})
    result = clients['student'].post(P + '/learning/courses/shared-target/content-gaps/fill',
                                     json={'skill_ids': ['shared-skill'], 'phase': 'diagnostic'})
    assert result.status_code == 200, result.text
    assert result.json()['generated'] == 1
    other = clients['student2'].post(P + '/learning/courses/shared-target/content-gaps/fill',
                                     json={'skill_ids': ['shared-skill'], 'phase': 'diagnostic'})
    assert other.status_code == 200, other.text
    with transaction() as db:
        student_question = one(db, """SELECT v.id FROM learning_question_versions v JOIN learning_questions q
            ON q.id=v.question_id WHERE q.owner_id='student' AND v.prompt='示例题？'""")['id']
        candidate_id = one(db, """SELECT c.id FROM external_content_candidates c JOIN content_gap_jobs j
            ON j.id=c.job_id WHERE j.actor_id='student'""")['id']
    assert admin.post(P + f'/learning/questions/{student_question}/publish',
                      json={'confirmed': True}).status_code == 409
    assert clients['student'].get(P + '/admin/content-candidates').status_code == 403
    assert len(admin.get(P + '/admin/content-candidates').json()) == 2
    review = admin.post(P + f'/admin/content-candidates/{candidate_id}/review',
                        json={'approved': True, 'confirmed': True,
                              'source_license': '确认允许本校教学引用该公开摘录'})
    assert review.status_code == 200, review.text
    assert review.json()['status'] == 'approved'
    with transaction() as db:
        question = one(db, "SELECT course_id,status FROM learning_question_versions WHERE prompt='示例题？' LIMIT 1")
        assert question == {'course_id': 'shared-target', 'status': 'draft'}
        assert one(db, "SELECT COUNT(*) AS n FROM curriculum_course_skills WHERE course_id='shared-target' AND skill_id='shared-skill'")['n'] == 1
        assert one(db, "SELECT course_id FROM learning_material_links WHERE course_id='shared-target' AND skill_id='shared-skill'")
        assert one(db, "SELECT COUNT(*) AS n FROM external_content_candidates WHERE canonical_url='https://example.org/lesson'")['n'] == 2
        assert one(db, "SELECT COUNT(DISTINCT r.owner_id) AS n FROM external_content_candidates c JOIN resources r ON r.id=c.resource_id")['n'] == 2
        assert one(db, "SELECT COUNT(*) AS n FROM external_content_candidates WHERE status='approved'")['n'] == 1
        assert one(db, """SELECT r.scope,r.status,v.review_status FROM question_source_citations c
            JOIN resource_versions v ON v.id=c.resource_version_id JOIN resources r ON r.id=v.resource_id
            WHERE c.question_version_id=:q""", q=student_question) == {
                'scope': 'school', 'status': 'published', 'review_status': 'approved'}


def test_gap_fill_accepts_thirty_selected_skills(clients, monkeypatch):
    course_id = 'batch-gap-course'
    ids = [f'batch-gap-{i}' for i in range(30)]
    with transaction() as db:
        insert(db, 'curriculum_catalog_courses', id=course_id, name='补题批次', category='test',
               elective=0, assessment_mode='single_choice', status='published', source_basis='test')
        for skill_id in ids:
            insert(db, 'curriculum_catalog_skills', id=skill_id, course_id=course_id,
                   name=skill_id, status='project_technical_checked')
    batches = []
    def fill(nodes, report):
        batches.append(len(nodes))
        return []
    monkeypatch.setattr('app.services.public_diagnostic.fill_missing', fill)
    response = clients['student'].post(P + f'/learning/courses/{course_id}/content-gaps/fill',
                                       json={'skill_ids': ids})
    assert response.status_code == 200, response.text
    assert batches == [12, 12, 6]
