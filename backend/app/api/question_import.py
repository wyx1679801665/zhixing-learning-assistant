"""Import task questions from uploaded documents (PDF/DOCX/PPTX/TXT/MD) via the configured cloud model."""
import json,re
from pathlib import Path
from fastapi import APIRouter,Depends,UploadFile,File
from app.core.db import transaction,rows,audit,dump
from app.core.security import current_user,role,fail

router=APIRouter()

IMPORT_EXTENSIONS={'.pdf','.docx','.pptx','.txt','.md'}
MAX_BYTES=20*1024*1024
MAX_TEXT=16000
MAX_QUESTIONS=20
KINDS=('single','multi','boolean','fill','subjective')
LETTERS='ABCDEF'

def normalize_options(raw):
    if not isinstance(raw,list):return []
    cleaned=[]
    for item in raw[:6]:
        if not isinstance(item,str):continue
        text=re.sub(r'^\s*[A-Fa-f][\.、\)\)．:：]\s*','',item).strip()
        if text:cleaned.append(text[:500])
    return cleaned

def letter_index(value):
    if not isinstance(value,str):return None
    value=value.strip().upper()
    if value in LETTERS:return LETTERS.index(value)
    if value.isdigit():
        n=int(value)
        return n-1 if 1<=n<=6 else (n if 0<=n<=5 else None)
    return None

def normalize_question(raw):
    if not isinstance(raw,dict):return None
    prompt=raw.get('prompt')
    if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=2000:return None
    kind=raw.get('kind')
    if kind not in KINDS:return None
    explanation=raw.get('explanation') if isinstance(raw.get('explanation'),str) else ''
    hint=raw.get('skill_hint') if isinstance(raw.get('skill_hint'),str) else ''
    q={'prompt':prompt.strip(),'kind':kind,'explanation':explanation.strip()[:1000],'skill_hint':hint.strip()[:100],'options':[],'answer':''}
    answer=raw.get('answer')
    if kind=='boolean':
        q['options']=['正确','错误']
        text=str(answer or '').strip()
        if text in ('正确','对','True','true','T','√'):q['answer']='0'
        elif text in ('错误','错','False','false','F','×'):q['answer']='1'
        else:
            idx=letter_index(text)
            if idx not in (0,1):return None
            q['answer']=str(idx)
    elif kind in ('single','multi'):
        options=normalize_options(raw.get('options'))
        if not 2<=len(options)<=6:return None
        q['options']=options
        if kind=='single':
            idx=letter_index(str(answer or ''))
            if idx is None or idx>=len(options):return None
            q['answer']=str(idx)
        else:
            letters=re.findall(r'[A-Fa-f]',str(answer or ''))
            picked=sorted({LETTERS.index(c.upper()) for c in letters})
            if not picked or picked[-1]>=len(options):return None
            q['answer']=','.join(str(i) for i in picked)
    elif kind=='fill':
        if not isinstance(answer,str) or not 1<=len(answer.strip())<=500:return None
        q['answer']=answer.strip()
    return q

def match_skill(db,hint):
    if not hint:return ''
    catalog=rows(db,'SELECT s.id,s.name FROM curriculum_catalog_skills s')
    folded=hint.casefold().replace(' ','')
    for row in catalog:
        if row['name'].casefold().replace(' ','')==folded:return row['id']
    hits=[row['id'] for row in catalog if folded in row['name'].casefold().replace(' ','') or row['name'].casefold().replace(' ','') in folded]
    return hits[0] if len(hits)==1 else ''

@router.post('/tasks/question-import')
async def import_questions(file:UploadFile=File(...),user=Depends(current_user)):
    role(user,'teacher','admin')
    ext=Path(file.filename or '').suffix.lower()
    data=await file.read(MAX_BYTES+1)
    if not data or len(data)>MAX_BYTES or ext not in IMPORT_EXTENSIONS:
        fail(422,'请选择20MiB内的 PDF、Word、PPT 或 UTF-8 文本文件')
    from app.api.resources import extract_text
    try:body=extract_text(data,ext)
    except Exception:fail(422,'文档解析失败，请使用文本型PDF、DOCX、PPTX或UTF-8文本；扫描件暂不支持')
    truncated=len(body)>MAX_TEXT
    excerpt=body[:MAX_TEXT]
    payload={'document_excerpt':excerpt,'truncated':truncated,
        'output':{'questions':[{'prompt':'题干原文','kind':'single|multi|boolean|fill|subjective','options':['单选/多选给2至6个选项文本，不要带ABCD前缀；其他题型留空数组'],'answer':'单选填正确选项字母如A；多选填字母组合如AC；判断填"正确"或"错误"；填空填参考答案；主观题留空','explanation':'可选，一句话解析','skill_hint':'本题考查的知识点中文名称'}]},
        'instruction':'从文档内容中整理练习题。文档自带题目按原意规范化；也可依据文档知识点改编少量题目，但不得编造文档没有的知识。答案不能从文档确定时不要输出该题。最多输出20题。'}
    from app.services.engineering_goals import model_call
    response,_=model_call('QuestionImportAgent',payload)
    raw_questions=response.get('questions') if isinstance(response,dict) else None
    if not isinstance(raw_questions,list):
        response,_=model_call('QuestionImportAgent',{**payload,'repair_instruction':'上次输出不是有效的questions数组。请只返回{"questions":[...]}，每题字段严格按output约定。'})
        raw_questions=response.get('questions') if isinstance(response,dict) else None
    if not isinstance(raw_questions,list):fail(503,'模型未返回有效题目，请重试或改用文本更清晰的文档','MODEL_SCHEMA_INVALID')
    questions=[]
    for raw in raw_questions[:MAX_QUESTIONS]:
        normalized=normalize_question(raw)
        if normalized:questions.append(normalized)
    if not questions:fail(422,'未能从文档识别出可判分的题目，请检查文档内容或改用更规范的题目文本')
    with transaction() as db:
        for q in questions:
            q['skill']=match_skill(db,q.pop('skill_hint'))
        audit(db,user['id'],'task_questions_imported','',detail=dump({'filename':Path(file.filename or '').name,'imported':len(questions),'skipped':len(raw_questions[:MAX_QUESTIONS])-len(questions),'truncated':truncated}))
    return {'questions':questions,'skipped':len(raw_questions[:MAX_QUESTIONS])-len(questions),'truncated':truncated,'filename':Path(file.filename or '').name}
