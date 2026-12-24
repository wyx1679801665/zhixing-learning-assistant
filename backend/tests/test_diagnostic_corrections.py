from app.core.db import transaction,insert,one,dump
from app.services.diagnostic_corrections import exclude
from app.services.learning import mastery

def test_exclusion_preserves_answer_score_and_original_evidence(clients):
    with transaction() as db:
        insert(db,'attempts',id='attempt',student_id='student',answers='{"q":"0"}',feedback='[]',status='scored',minutes=1,score=1,created_at='2026-12-03')
        insert(db,'goals',id='goal',student_id='student',title='测试',skills='["skill"]',weekly_minutes=60,due_date='2027-01-01',created_at='2026-12-03')
        insert(db,'diagnoses',id='diagnosis',goal_id='goal',student_id='student',questions=dump([{'id':'q','skill':'skill'}]),goal_version=1,bank_version='test',attempt_id='attempt',created_at='2026-12-03')
        insert(db,'observations',id='observation',attempt_id='attempt',student_id='student',skill='skill',correct=1,sequence=0)
        assert mastery(db,'student')['skill']['evidence_count']==1
    assert 'skill' not in exclude('diagnosis',{'q':'题目有歧义'},{'id':'admin'})
    exclude('diagnosis',{'q':'题目有歧义'},{'id':'admin'})
    with transaction() as db:
        assert one(db,'SELECT score,answers FROM attempts WHERE id="attempt"')['score']==1
        assert one(db,'SELECT count(*) n FROM observations')['n']==1
        assert one(db,'SELECT count(*) n FROM observation_exclusions')['n']==1
        from app.services.planning_evidence import learner_evidence
        evidence=learner_evidence(db,'student',one(db,'SELECT * FROM goals WHERE id="goal"'),
            [{'id':'skill','name':'测试技能','prerequisites':[]}],one(db,'SELECT * FROM diagnoses WHERE id="diagnosis"'))
        assert evidence['skills'][0]['diagnostic_total']==0
        assert evidence['skills'][0]['evidence_count']==0
        assert evidence['skills'][0]['diagnostic_probability'] is None
        assert evidence['skills'][0]['historical_snapshot_affected_by_correction'] is True
