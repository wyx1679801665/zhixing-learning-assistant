"""Offline review hints for the published B01-B06 data format, not automatic grading."""
import json
import re
import csv
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

items=json.loads((Path(__file__).resolve().parents[1]/'docs/curriculum/B01-B06.json').read_bytes())
groups=defaultdict(list)
for item in items:
    key=(item['skill_id'],re.sub(r'\d+','#',item['prompt']))
    groups[key].append(item['id'])
with open('Review.csv','w',newline='',encoding='utf-8-sig') as output:
    writer=csv.writer(output)
    writer.writerow(['题号','批次','课程编号','知识点编号','题型','同数字模板组首题','审核提示'])
    for q in items:
        notes=[]
        group=groups[q['skill_id'],re.sub(r'\d+','#',q['prompt'])]
        if q.get('binding_note'):notes.append('核对近似映射')
        if len(group)>1:notes.append('核对参数变式')
        if q['kind']=='主观题' and len(q['answer'])<5:notes.append('短答案，核对评分步骤')
        if not q['url']:notes.append('参考来源文字，无外链')
        elif urlsplit(q['url']).hostname!='github.com':notes.append('核对链接域名')
        writer.writerow([q['id'],q['batch'],q['course_id'],q['skill_id'],q['kind'],group[0] if len(group)>1 else '', '；'.join(notes)])
print('Questions:',len(items),'numeric patterns:',len(groups),'variant groups:',sum(len(g)>1 for g in groups.values()))
