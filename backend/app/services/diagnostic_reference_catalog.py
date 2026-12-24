"""Public teaching URL hints shared by all users, not approved question content."""
URL='https://scikit-learn.org/stable/getting_started.html'
REFERENCES={
    'public-C06-K001':('https://learn.microsoft.com/en-us/cpp/cpp/references-cpp',('reference','lvalue','type','initialized')),
    'public-C06-K003':('https://learn.microsoft.com/en-us/cpp/cpp/classes-and-structs-cpp',('class','object','member','private','public')),
    'public-C15-K001':('https://www.ibm.com/cn-zh/think/topics/sdlc',('需求','设计','测试','交付','阶段')),
    'public-C15-K002':('https://www.ibm.com/think/topics/what-is-requirements-management',('elicitation','definition','stakeholder','specification','requirement')),
    'public-C24-K001':('https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html',('threat','trust','asset','mitigation','security')),
    'public-C24-K002':('https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html',('authentication','identity','password','factor','credential')),
    'public-C02-K006':(URL,('fitting','predict','pipeline','estimator')),
    'public-C02-K007':(URL,('train_test_split','test set','training','unseen')),
    'public-C02-K008':(URL,('classification','regression','target','predict')),
    'public-C02-K009':(URL,('evaluation','cross_validate','cross-validation','scoring')),
    'public-C02-K010':('https://fairlearn.org/main/user_guide/fairness_in_machine_learning.html',
        ('fairness','harm','sociotechnical','affected','assessment')),
}

def hint(node):
    return REFERENCES.get(node.get('native_skill_id') or node['id'])

def excerpt(body,terms):
    paragraphs=[line.strip() for line in body.splitlines() if len(line.strip())>=20]
    paragraphs.sort(key=lambda line:sum(term in line.lower() for term in terms),reverse=True)
    return '\n'.join(paragraphs)[:4500]
