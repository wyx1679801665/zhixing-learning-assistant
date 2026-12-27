"""Daily learning check-ins and model-assisted quizzes."""
from datetime import date, datetime
import json
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.core.db import dump, insert, now, one, rows, run, touch, transaction, uid
from app.core.security import fail, goal_access
from app.services.learning import mastery, observations, public_questions, save_mastery


class DailyStudyInput(BaseModel):
    item_id: str
    local_date: date
    minutes: int = Field(ge=1, le=1440)
    content: str = Field(min_length=1, max_length=3000)
    model_consent: bool = False


def active_item(db, user, path_id, item_id):
    from app.api.goals import assessment_item
    return assessment_item(db, user, path_id, item_id)


def dto(db, record):
    data = {k: v for k, v in record.items() if k not in ('questions', 'model_config_id')}
    data['questions'] = public_questions(json.loads(record['questions'])) if record['questions'] else []
    path=one(db,'SELECT tasks,validation FROM paths WHERE id=:p',p=record['path_id'])
    tasks=json.loads(path['tasks'])+json.loads(path['validation']).get('remediations',[])
    item=next((task for task in tasks if task['id']==record['item_id']),{})
    data['planned_minutes']=planned_minutes(item,record['local_date'])
    data['analysis']=data['questions'][0].pop('study_analysis',None) if data['questions'] else None
    data['result'] = None
    if record['attempt_id']:
        data['result'] = one(db, 'SELECT score,feedback FROM attempts WHERE id=:a', a=record['attempt_id'])
        data['result']['feedback'] = json.loads(data['result']['feedback'])
        data['result']['mastery'] = mastery(db,record['student_id']).get(data['result']['feedback'][0]['skill'],{}).get('probability')
    return data


def listing(path_id,user):
    with transaction() as db:
        path=one(db,'SELECT goal_id FROM paths WHERE id=:p AND student_id=:u',p=path_id,u=user['id'])
        if not path:fail(404,'学习路径不存在')
        goal_access(db,user,path['goal_id'])
        entries=rows(db,'''SELECT d.* FROM path_daily_study d JOIN paths p ON p.id=d.path_id
            WHERE p.goal_id=:g AND d.student_id=:u ORDER BY d.local_date DESC,d.created_at DESC''',g=path['goal_id'],u=user['id'])
        return [dto(db,row) for row in entries]


def planned_minutes(item, day):
    return sum(slot['minutes'] for slot in item.get('dates',[]) if slot['date']==day)


def record(path_id, body, user):
    content=body.content.strip()
    if not content:fail(422,'请填写实际学习内容')
    if not body.model_consent:fail(422,'请确认允许发送当天填写的学习内容以生成测验')
    day=body.local_date.isoformat()
    with transaction() as db:
        path,item=active_item(db,user,path_id,body.item_id)
        budget=one(db,'SELECT timezone FROM budgets WHERE user_id=:u',u=user['id'])
        today=datetime.now(ZoneInfo(budget['timezone'])).date()
        if body.local_date>today:fail(422,'学习日期不能晚于今天')
        old=one(db,'SELECT * FROM path_daily_study WHERE path_id=:p AND item_id=:i AND local_date=:d',p=path_id,i=body.item_id,d=day)
        if old:
            if old['minutes']!=body.minutes or old['content']!=content:
                fail(409,'该任务当天已有学习记录，请打开已有记录继续')
            if old['questions']:
                return dto(db,old)
        total=one(db,'SELECT COALESCE(SUM(minutes),0) AS n FROM path_daily_study WHERE student_id=:u AND local_date=:d',u=user['id'],d=day)['n']
        delta=body.minutes-(old['minutes'] if old else 0)
        if total+delta>1440:fail(422,'当天学习记录合计不能超过1440分钟')
        ident=old['id'] if old else uid()
        if old:
            run(db,'UPDATE path_daily_study SET minutes=:m,content=:c,error=NULL WHERE id=:i',m=body.minutes,c=content,i=ident)
        else:
            insert(db,'path_daily_study',id=ident,path_id=path_id,item_id=body.item_id,student_id=user['id'],local_date=day,minutes=body.minutes,content=content,created_at=now())
        if delta>0:
            for reservation in rows(db,"SELECT id,minutes FROM reservations WHERE source_type='path' AND source_id=:p AND local_date=:d AND status='active' ORDER BY id",p=path_id,d=day):
                spent=min(reservation['minutes'],delta)
                if spent==reservation['minutes']:
                    run(db,"UPDATE reservations SET status='completed' WHERE id=:i",i=reservation['id'])
                else:
                    run(db,'UPDATE reservations SET minutes=minutes-:n WHERE id=:i',n=spent,i=reservation['id'])
                delta-=spent
                if not delta:break
        touch(db,user['id'])

    from app.services.engineering_goals import model_call
    message=None
    try:
        try:
            response,config_id=model_call('DailyStudyQuiz', {
                'topic':item['name'],'learning_notes':content,
                'planned_minutes':planned_minutes(item,day),'actual_minutes':body.minutes,
                'instruction':'返回JSON对象：questions恰好3道单选理解题，每题含简短prompt、4个同类、互斥且仅一个正确的简短options、整数answer(0至3)、简短explanation；analysis用一句话说明任务对应情况、时长差异和待补强点。只客观陈述用时差异，不凭时长推断掌握度、练习密度或学习深度。问返回值时选项仅列值，不混入正确的执行过程描述。问返回值时选项仅列值，不混入正确的执行过程描述。三题分别考查不同角度，避免重复同一结论。控制篇幅以完整返回所有题目。'})
        except HTTPException as exc:
            if not isinstance(exc.detail,dict) or exc.detail.get('code')!='MODEL_OUTPUT_TRUNCATED':raise
            response={};config_id=None
        raw_questions=response.get('questions')
        candidate_count=len(raw_questions) if isinstance(raw_questions,list) else 0
        questions=usable_questions(raw_questions,item['skill_id'])
        if len(questions)<3:
            missing=3-len(questions)
            repair,repair_config_id=model_call('DailyStudyQuiz',{
                'topic':item['name'],'learning_notes':content,
                'existing_prompts':[q['prompt'] for q in questions],
                'instruction':f'返回JSON对象，只含questions数组，恰好{missing}道新单选题。每题简短，字段为prompt、options(4个同类、互斥且仅一个正确的简短字符串)、answer(整数0至3)、explanation(简短字符串)。不重复已有题干；控制篇幅，保证JSON完整。'})
            repair_questions=repair.get('questions')
            candidate_count+=len(repair_questions) if isinstance(repair_questions,list) else 0
            questions.extend(usable_questions(repair_questions,item['skill_id'],{q['prompt'] for q in questions},missing))
            config_id=config_id or repair_config_id
        if len(questions)!=3:
            fail(503,f'模型返回{candidate_count}道候选题，其中{len(questions)}/3道有效，请重试','MODEL_SCHEMA_INVALID')
        analysis=response.get('analysis')
        if isinstance(analysis,str) and analysis.strip():
            questions[0]['study_analysis']=analysis.strip()[:600]
    except HTTPException as exc:
        message=exc.detail.get('message') if isinstance(exc.detail,dict) else str(exc.detail)

    with transaction() as db:
        saved=one(db,'SELECT * FROM path_daily_study WHERE id=:i',i=ident)
        if not saved:fail(404,'学习记录已删除')
        if saved['content']!=content or saved['minutes']!=body.minutes:fail(409,'学习记录已变化，请重新打开')
        if not saved['questions']:
            if message:
                run(db,'UPDATE path_daily_study SET error=:e WHERE id=:i',e=message,i=ident)
            else:
                run(db,'UPDATE path_daily_study SET questions=:q,model_config_id=:m,error=NULL WHERE id=:i',q=dump(questions),m=config_id,i=ident)
        return dto(db,one(db,'SELECT * FROM path_daily_study WHERE id=:i',i=ident))


def validated_questions(raw,skill,count=3):
    if not isinstance(raw,list) or len(raw)!=count:
        fail(503,'模型未返回预期数量的有效测验题，请重试','MODEL_SCHEMA_INVALID')
    result=[]
    prompts=set()
    for q in raw:
        if not isinstance(q,dict):fail(503,'题目格式无效，请重试','MODEL_SCHEMA_INVALID')
        prompt=q.get('prompt');options=q.get('options');answer=q.get('answer');explanation=q.get('explanation')
        if (not isinstance(prompt,str) or not prompt.strip() or len(prompt)>1000 or prompt.strip() in prompts
                or not isinstance(options,list) or len(options)!=4
                or any(not isinstance(option,str) or not option.strip() or len(option)>500 for option in options)
                or len({option.strip() for option in options})!=4
                or type(answer) is not int or not 0<=answer<4
                or not isinstance(explanation,str) or not explanation.strip() or len(explanation)>1000):
            fail(503,'模型题目格式无效，请重试','MODEL_SCHEMA_INVALID')
        prompts.add(prompt.strip())
        result.append({'id':uid(),'skill':skill,'prompt':prompt.strip(),'options':options,'answer':str(answer),'explanation':explanation})
    return result


def usable_questions(raw,skill,existing=None,limit=3):
    result=[];prompts=set(existing or ())
    if not isinstance(raw,list):return result
    for candidate in raw:
        try:question=validated_questions([candidate],skill,count=1)[0]
        except HTTPException:continue
        if question['prompt'] in prompts:continue
        prompts.add(question['prompt']);result.append(question)
        if len(result)==limit:break
    return result


def submit(path_id,ident,answers,user):
    from app.services.diagnostic_bank import validate_answers
    with transaction() as db:
        record=one(db,'SELECT * FROM path_daily_study WHERE id=:i AND path_id=:p AND student_id=:u',i=ident,p=path_id,u=user['id'])
        if not record:fail(404,'学习记录不存在')
        if record['attempt_id']:return dto(db,record),None
        path,_=active_item(db,user,path_id,record['item_id'])
        goal=goal_access(db,user,path['goal_id'])
        if not record['questions']:fail(409,'学习测验尚未就绪')
        questions=json.loads(record['questions'])
        validate_answers(questions,answers)
        attempt=uid()
        insert(db,'attempts',id=attempt,student_id=user['id'],goal_id=goal['id'],class_id=goal['class_id'],
               answers=dump(answers),feedback='[]',status='scored',minutes=0,created_at=now())
        feedback,score=observations(db,attempt,questions,answers,user['id'],goal['class_id'])
        run(db,'UPDATE attempts SET score=:s,feedback=:f WHERE id=:i',s=score,f=dump(feedback),i=attempt)
        run(db,'UPDATE path_daily_study SET attempt_id=:a WHERE id=:i',a=attempt,i=ident)
        save_mastery(db,user['id'])
        from app.services.engineering_goals import context,event_key
        if context(db,goal['id']):
            run(db,'UPDATE project_goal_contexts SET auto_last_key=:k WHERE goal_id=:g',g=goal['id'],k=event_key(db,goal['id']))
        saved=one(db,'SELECT * FROM path_daily_study WHERE id=:i',i=ident)
        return dto(db,saved),(goal['id'],'cloud')
