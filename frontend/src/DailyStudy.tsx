import {useEffect,useState} from 'react';
import {api} from './api';
import {ActivityTimer} from './ActivityTimer';
import {activityMinutes,clearActivity} from './activityClock';

type StudyRecord = {
  id:string; path_id:string; item_id:string; local_date:string; minutes:number; content:string; error?:string; planned_minutes?:number; analysis?:string;
  questions:{id:string;prompt:string;options:string[]}[];
  result?:{score:number; mastery?:number; feedback:{id:string;correct:boolean;explanation:string}[]};
  replan?:{run_id:string}; replan_message?:string;
};

function today() {
  const now=new Date();
  return new Date(now.getTime()-now.getTimezoneOffset()*60000).toISOString().slice(0,10);
}

export function DailyStudy({pathId,items,onChanged}:{pathId:string;items:{id:string;name:string}[];onChanged:()=>Promise<void>}) {
  const [records,setRecords]=useState<StudyRecord[]>([]);
  const [selected,setSelected]=useState<StudyRecord>();
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [itemId,setItemId]=useState(items[0]?.id||'');
  useEffect(()=>{if(!items.some(item=>item.id===itemId))setItemId(items[0]?.id||'')},[items,itemId]);
  const base='/paths/'+pathId+'/daily-study';
  useEffect(()=>{
    let live=true;
    api<StudyRecord[]>(base).then(value=>{if(live)setRecords(value)}).catch(e=>{if(live)setError(e.message)});
    return ()=>{live=false};
  },[base]);

  async function save(fn:()=>Promise<StudyRecord>) {
    setBusy(true);setError('');
    try{
      const record=await fn();
      setSelected(record);
      setRecords(previous=>[record,...previous.filter(item=>item.id!==record.id)]);
      await onChanged();
    }catch(e){setError((e as Error).message)}
    finally{setBusy(false)}
  }
  return <section className="card" aria-label="按天记录学习">
    <h4>按天记录学习</h4>
    <p>记录做了什么和用了多久。保存后生成针对所学内容的测验，交卷后评估掌握度并生成重规划候选。</p>
    {error&&<p role="alert" className="error">{error}</p>}
    {!!items.length&&<form onSubmit={e=>{
      e.preventDefault();
      const form=new FormData(e.currentTarget);
      const timerId='daily:'+pathId+':'+String(form.get('item'))+':'+today();
      void save(async()=>{const result=await api<StudyRecord>(base,'POST',{item_id:form.get('item'),local_date:form.get('day'),
        minutes:activityMinutes(timerId),content:form.get('content'),model_consent:form.get('consent')==='on'});clearActivity(timerId);return result});
    }}>
      <fieldset disabled={busy}>
        <label className="field">学习任务<select name="item" value={itemId} onChange={e=>setItemId(e.target.value)}>{items.map(item=><option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        <label className="field">学习日期<input type="date" name="day" value={today()} readOnly required/></label>
        <ActivityTimer id={'daily:'+pathId+':'+itemId+':'+today()} label="当日学习用时"/>
        <label className="field">实际学习内容<textarea name="content" placeholder="写下学了什么、完成了哪些练习或遇到了什么问题" maxLength={3000} required/></label>
        <label><input type="checkbox" name="consent" required/>允许模型读取本次填写的学习内容以生成测验</label>
        <div className="actions"><button type="submit" className="primary">{busy?'正在处理…':'保存学习记录并生成测验'}</button></div>
      </fieldset>
    </form>}
    {!!records.length&&<details><summary>查看每日学习记录</summary>
      {records.map(record=><p key={record.id}><button type="button" disabled={busy} onClick={()=>setSelected(record)}>
        {record.local_date} · {items.find(item=>item.id===record.item_id)?.name||'学习任务'} · {record.minutes} 分钟 · {record.result?'已测验':record.questions.length?'待作答':'待生成测验'}
      </button></p>)}
    </details>}
    {selected&&<section aria-label="当日学习测验" key={selected.id}>
      <h4>{selected.local_date} 的学习反馈</h4><p>{selected.content}</p>
      {selected.planned_minutes!==undefined&&<p>计划 {selected.planned_minutes} 分钟 · 实际 {selected.minutes} 分钟
        {selected.planned_minutes!==selected.minutes&&' · 实际时长与计划不同'}</p>}
      {selected.analysis&&<p><strong>模型分析</strong>　{selected.analysis}</p>}
      {!!selected.questions.length&&!selected.result&&<p>提交测验后，系统会将得分、实际时长和掌握度用于模型重规划。</p>}
      {selected.error&&<p role="alert">学习记录已保存。{selected.error}</p>}
      {selected.path_id===pathId&&!selected.questions.length&&<button type="button" disabled={busy} onClick={()=>void save(()=>api(base,'POST',{
        item_id:selected.item_id,local_date:selected.local_date,minutes:selected.minutes,content:selected.content,model_consent:true
      }))}>重试生成测验</button>}
      {selected.result?<><p>本次得分 {Math.round(selected.result.score*100)} 分
        {selected.result.mastery!=null&&' · 当前掌握度 '+Math.round(selected.result.mastery*100)+'%'}</p>
        {selected.result.feedback.map((item,i)=><p key={item.id}>第 {i+1} 题 {item.correct?'答对':'答错'} · {item.explanation}</p>)}
        {selected.replan&&<p role="status">已提交重规划，生成后可在上方查看候选。</p>}
        {selected.replan_message&&<p role="status">{selected.replan_message}</p>}
      </>:selected.path_id===pathId&&!!selected.questions.length&&<form onSubmit={e=>{
        e.preventDefault();
        void save(()=>api(base+'/'+selected.id+'/submit','POST',{answers:Object.fromEntries(new FormData(e.currentTarget))}));
      }}>
        <fieldset disabled={busy}>
          {selected.questions.map((q,i)=><fieldset key={q.id}><legend>{i+1}. {q.prompt}</legend>
            {q.options.map((option,index)=><label className="choice" key={index}><input type="radio" name={q.id} value={index} required/>{option}</label>)}
          </fieldset>)}
          <button type="submit" className="primary">提交测验并重规划</button>
        </fieldset>
      </form>}
    </section>}
  </section>;
}
