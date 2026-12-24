from app.services.path_daily_study import usable_questions
from datetime import datetime
from zoneinfo import ZoneInfo
from test_batch5 import active_path
from test_platform import P
from fastapi import HTTPException


def test_usable_questions_keeps_valid_unique_items():
    def question(prompt):return {'prompt':prompt,'options':['甲','乙','丙','丁'],'answer':1,'explanation':'依据学习内容选择乙'}
    found=usable_questions([question('第一题'),question('第一题'),{'prompt':'无效'},question('第二题')],'functions')
    assert [item['prompt'] for item in found]==['第一题','第二题']
    missing=usable_questions([question('第二题'),question('第三题')],'functions',{item['prompt'] for item in found},1)
    assert [item['prompt'] for item in missing]==['第三题']


def test_daily_record_repairs_missing_question_without_losing_record(clients,monkeypatch):
    _,_,_,path_id=active_path(clients)
    student=clients['student']
    path=student.get(P+'/paths/'+path_id).json()
    item=next(task for task in path['tasks'] if not task['locked'])
    calls=[]
    def model(agent,payload):
        calls.append(payload)
        count=2 if len(calls)==1 else 1
        return {'questions':[{'prompt':f'学习理解题 {len(calls)}-{i}',
                              'options':['甲','乙','丙','丁'],'answer':i%4,
                              'explanation':'依据学习内容进行判断'} for i in range(count)],
                'analysis':'学习记录与任务相关'},None
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    today=datetime.now(ZoneInfo('Asia/Shanghai')).date().isoformat()
    response=student.post(P+'/paths/'+path_id+'/daily-study',json={
        'item_id':item['id'],'local_date':today,'minutes':1,
        'content':'阅读资料并完成函数调用练习，记录输入和返回值。','model_consent':True})
    assert response.status_code==200,response.text
    record=response.json()
    assert len(calls)==2 and len(record['questions'])==3
    assert record['error'] is None
    assert record['analysis']=='学习记录与任务相关'
    assert len(student.get(P+'/paths/'+path_id+'/daily-study').json())==1


def test_failed_quiz_retry_reuses_saved_daily_record(clients,monkeypatch):
    _,_,_,path_id=active_path(clients)
    student=clients['student']
    item=next(task for task in student.get(P+'/paths/'+path_id).json()['tasks'] if not task['locked'])
    calls=[]
    def model(agent,payload):
        calls.append(payload)
        count=1 if len(calls)<=2 else 3
        return {'questions':[{'prompt':f'重试题 {len(calls)}-{i}',
                              'options':['甲','乙','丙','丁'],'answer':0,
                              'explanation':'根据所学内容判断'} for i in range(count)]},None
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    body={'item_id':item['id'],'local_date':datetime.now(ZoneInfo('Asia/Shanghai')).date().isoformat(),
          'minutes':1,'content':'学习函数定义和调用，完成运行验证。','model_consent':True}
    first=student.post(P+'/paths/'+path_id+'/daily-study',json=body)
    assert first.status_code==200
    assert first.json()['error'] and first.json()['questions']==[]
    assert '返回2道候选题，其中2/3道有效' in first.json()['error']
    retry=student.post(P+'/paths/'+path_id+'/daily-study',json=body)
    assert retry.status_code==200
    assert retry.json()['id']==first.json()['id']
    assert retry.json()['error'] is None and len(retry.json()['questions'])==3


def test_truncated_first_response_retries_with_short_quiz(clients,monkeypatch):
    _,_,_,path_id=active_path(clients)
    student=clients['student']
    item=next(task for task in student.get(P+'/paths/'+path_id).json()['tasks'] if not task['locked'])
    calls=[]
    def model(agent,payload):
        calls.append(payload)
        if len(calls)==1:
            raise HTTPException(503,{'code':'MODEL_OUTPUT_TRUNCATED','message':'模型输出达到令牌上限'})
        return {'questions':[{'prompt':f'截断补题 {i}',
                              'options':['甲','乙','丙','丁'],'answer':i,
                              'explanation':'根据所学内容判断'} for i in range(3)]},None
    monkeypatch.setattr('app.services.engineering_goals.model_call',model)
    body={'item_id':item['id'],'local_date':datetime.now(ZoneInfo('Asia/Shanghai')).date().isoformat(),
          'minutes':1,'content':'学习函数定义和调用，完成运行验证。','model_consent':True}
    response=student.post(P+'/paths/'+path_id+'/daily-study',json=body)
    assert response.status_code==200,response.text
    assert len(calls)==2
    assert len(response.json()['questions'])==3 and response.json()['error'] is None
    assert calls[1]['existing_prompts']==[]
