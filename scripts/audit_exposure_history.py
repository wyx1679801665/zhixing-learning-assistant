"""Read-only counterpart of exposure history inventory. Never calls recovery."""
import argparse
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path


def keys(question):
    result=['prompt:'+re.sub(r'[\W_]+','',question['prompt'].casefold())]
    if question.get('question_id'):result.append(question['question_id'])
    if question.get('family'):result.append('family:'+question['skill']+':'+question['family'])
    return result


def inspect(path,student_id=None,*,include_identities=False):
    expected={};malformed=0;counts={}
    def add(student,payload,origin):
        nonlocal malformed
        if student_id is not None and student!=student_id:return
        counts[origin]=counts.get(origin,0)+1
        try:
            values=json.loads(payload)
            if isinstance(values,dict):values=[values]
            if not isinstance(values,list):raise ValueError()
            for question in values:
                if not isinstance(question.get('prompt'),str) or not question['prompt'].strip():raise ValueError()
                for identity in keys(question):expected.setdefault((student,identity),set()).add(origin)
        except (ValueError,TypeError,KeyError,AttributeError):malformed+=1
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        for student,payload in db.execute('SELECT student_id,questions FROM diagnoses'):add(student,payload,'diagnosis')
        for student,payload in db.execute('SELECT student_id,questions FROM assessment_sessions'):add(student,payload,'session')
        for student,payload in db.execute('''SELECT a.student_id,i.snapshot FROM learning_assessment_items i
          JOIN learning_assessments a ON a.id=i.assessment_id'''):add(student,payload,'course_paper')
        for student,payload in db.execute('''SELECT a.student_id,t.questions FROM tasks t
          JOIN assignments a ON a.task_id=t.id'''):add(student,payload,'assigned_conservative')
        legacy_missing=0
        for student,payload in db.execute('''SELECT a.student_id,b.questions FROM path_assessments pa
          JOIN attempts a ON a.id=pa.attempt_id LEFT JOIN path_question_bank b
          ON b.path_id=pa.path_id AND b.item_id=pa.item_id
          WHERE NOT EXISTS(SELECT 1 FROM assessment_sessions s WHERE s.attempt_id=pa.attempt_id)'''):
            if student_id is not None and student!=student_id:continue
            if payload is None:legacy_missing+=1
            else:add(student,payload,'legacy_frozen_bank')
        seen=set(db.execute('SELECT student_id,identity FROM question_exposures'))
        if student_id is not None:seen={pair for pair in seen if pair[0]==student_id}
        missing=[{'student_ref':hashlib.sha256(student.encode()).hexdigest()[:16],
                  'identity_sha256':hashlib.sha256(identity.encode()).hexdigest(),
                  'origins':sorted(origins)} for (student,identity),origins in expected.items()
                 if (student,identity) not in seen]
        result={'scope':'readonly_history_inventory','history_rows':counts,'expected_identity_pairs':len(expected),
                'recorded_identity_pairs':len(seen),'missing_pairs':missing,'malformed_snapshots':malformed,
                'legacy_without_frozen_questions':legacy_missing,'formal_path_eligible':False,
                'limitations':['Assignments are treated conservatively, not proof of actual viewing',
                    'Missing historical snapshots cannot be reconstructed by guessing',
                    'Does not detect all semantic paraphrases or verify production access control']}
        if include_identities:
            if not student_id:raise ValueError('Explicit student required for merged identities')
            result['merged_identities']=sorted({identity for student,identity in seen|set(expected)})
            result['history_status']='blocked' if malformed or legacy_missing else 'merged_verified_snapshots_only'
        return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('database');args=parser.parse_args()
    print(json.dumps(inspect(args.database),ensure_ascii=False,indent=2))
