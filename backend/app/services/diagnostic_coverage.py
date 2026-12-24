"""Coverage is a mapping count, never semantic approval or mastery."""
from app.services.course_planning import closure


def summarize(graph,selected,questions,version_matches=True):
    required=closure(graph,selected)
    mapped={q['skill'] for q in questions}
    covered=required & mapped
    names={n['id']:n['name'] for n in graph}
    return {'required_skill_count':len(required),'mapped_skill_count':len(covered),
            'complete':bool(required) and required<=mapped,
            'missing_skills':[{'id':s,'name':names.get(s,s)} for s in sorted(required-mapped)],
            'out_of_scope_question_count':sum(q['skill'] not in required for q in questions),
            'target_version_matches':version_matches,
            'meaning':'题目与知识点的身份映射数量，不代表题目已通过内容适配审查或学生已掌握。'}
