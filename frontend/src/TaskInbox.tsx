import {OpenRubricFeedback} from './OpenRubricFeedback';
import {useRef,useState} from 'react';
import {api,parse} from './api';
import {ActivityTimer} from './ActivityTimer';
import {activityMinutes,clearActivity,startActivity,pauseActivity} from './activityClock';

const answerText=(a:any)=>{const s=String(a);if(/^\d+(,\d+)*$/.test(s)){const parts=s.split(',');return parts.length>1?parts.map(x=>'ABCDEF'[Number(x)]).join('、'):'第'+(Number(s)+1)+'项'}return s};
const statusNames:Record<string,string>={not_started:'未开始',in_progress:'进行中',completed:'已完成',overdue:'逾期',cancelled:'已取消'};
const statusWeight=(s:string)=>s==='completed'?3:s==='cancelled'?4:s==='overdue'?2:1;
const modeNames:Record<string,string>={quiz:'测验',code:'代码',checkin:'打卡'};
const fmtDue=(d:Date)=>`${d.getMonth()+1}月${d.getDate()}日 ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
function dueText(task:any){
 const due=new Date(task.due_at),ms=due.getTime()-Date.now();
 if(ms<0){const h=Math.round(-ms/36e5);return `已逾期 ${h>=24?Math.floor(h/24)+' 天':h+' 小时'}`;}
 const h=Math.floor(ms/36e5);
 return `${fmtDue(due)} 截止 · ${h>=24?'还剩 '+Math.floor(h/24)+' 天':'还剩 '+Math.max(h,1)+' 小时'}`;
}

export function TaskInbox({tasks,onChanged}:{tasks:any[];onChanged:()=>void}){
 const [status,setStatus]=useState('');
 const [kw,setKw]=useState('');
 const [openId,setOpenId]=useState('');
 const [message,setMessage]=useState('');
 const [busy,setBusy]=useState(false);
 const [source,setSource]=useState<{title:string;body:string;download?:string;filename?:string}|null>(null);
 const lock=useRef(false);
 const startedTasks=useRef(new Set<string>());
 const activeTask=useRef('');
 function beginAnswer(id:string){
  if(activeTask.current&&activeTask.current!==id){pauseActivity('task:'+activeTask.current);startedTasks.current.delete(activeTask.current)}
  activeTask.current=id;
  if(!startedTasks.current.has(id)){startActivity('task:'+id);startedTasks.current.add(id)}
 }
 async function save(form:HTMLFormElement,task:any,draft:boolean){
  if(lock.current)return;
  lock.current=true;setBusy(true);setMessage('');
  const values=new FormData(form);
  const answers=Object.fromEntries(task.questions.map((q:any)=>[q.id,values.getAll(q.id).map(String).join(',')]));
  try{
   const payload={answers,text:String(values.get('text')||''),minutes:activityMinutes('task:'+task.id,task.draft?.minutes||0)};
   await api('/tasks/'+task.id+(draft?'/draft':'/attempts'),draft?'PUT':'POST',payload);
   clearActivity('task:'+task.id);
   startedTasks.current.delete(task.id);
   setMessage(draft?'暂存成功，可稍后继续':'提交成功，结果已保存');onChanged();
  }catch(e){setMessage((e as Error).message)}
  finally{lock.current=false;setBusy(false)}
 }
 const shown=tasks
  .filter(t=>(!status||(status==='pending'?['not_started','in_progress'].includes(t.assignment_status):t.assignment_status===status))&&(!kw||t.title.toLowerCase().includes(kw.toLowerCase())))
  .sort((a,b)=>statusWeight(a.assignment_status)-statusWeight(b.assignment_status)||+new Date(a.due_at)-+new Date(b.due_at));
 return <>
  <section className="card">
   <div className="taskchips">{[['','全部'],['pending','未完成'],['completed','已完成'],['overdue','逾期']].map(([v,n])=>
    <button key={v} type="button" className={status===v?'taskchip active':'taskchip'} onClick={()=>setStatus(v)}>{n}</button>)}
    <input className="tasksearch" placeholder="按任务标题搜索" value={kw} onChange={e=>setKw(e.target.value)}/>
   </div>
   <p className="muted">{shown.length?`共 ${shown.length} 个任务 · 点击卡片标题行展开作答或查看反馈`:'暂无符合条件的任务'}</p>
   {message&&<p role="status">{message}</p>}
  </section>
  {source&&<section className="card"><h3>{source.title} · 任务资料</h3><article className="reading">{source.body}</article>{source.download&&<p><a href={source.download} download>{source.filename||'下载原文件'}</a></p>}<button onClick={()=>setSource(null)}>关闭任务资料</button></section>}
  <div className="taskgrid">
  {shown.map(task=>{
   const attempt=task.attempt;
   const feedback=attempt?parse<any[]>(attempt.feedback):[];
   const st=task.assignment_status;
   const badge=attempt?(attempt.status==='pending_review'?'待教师复核':attempt.score==null?'已提交':'得分 '+Math.round(attempt.score*100)+'%'):null;
   return <details className="card taskcard" key={task.id} open={openId?openId===task.id:st==='in_progress'}
    onToggle={e=>{const isOpen=e.currentTarget.open;if(isOpen&&openId!==task.id)setOpenId(task.id);if(!isOpen&&openId===task.id)setOpenId('')}}>
    <summary>
     <span className="taskcard-row">
      <strong className="taskcard-title">{task.title}</strong>
      <span className="taskcard-tags">
       {badge&&<span className="tag">{badge}</span>}
       <span className={'tag'+(st==='overdue'?' orange':'')}>{statusNames[st]||st}</span>
      </span>
     </span>
     <small className="taskcard-meta">{dueText(task)} · 约 {task.minutes} 分钟 · {modeNames[task.mode]||'文本提交'}{task.mode==='quiz'?` · ${task.questions.length} 题`:''}</small>
    </summary>
    <p>{task.description}</p>
    {task.resource_id&&<p><button disabled={busy} onClick={async()=>{
      setBusy(true);
      try{
        const path=task.resource_version_id
          ?'/resources/'+task.resource_id+'/versions/'+task.resource_version_id+'/content'
          :'/resources/'+task.resource_id;
        const result=await api<{body:string;has_download?:boolean;filename?:string}>(path);
        const download=task.resource_version_id&&result.has_download?'/api/v1/resources/'+task.resource_id+'/versions/'+task.resource_version_id+'/download':undefined;
        setSource({title:task.title,body:result.body||'该资料没有可读取正文，请下载原文件查看。',download,filename:result.filename});
      }catch(e){setMessage((e as Error).message)}finally{setBusy(false)}
    }}>查看关联资料</button></p>}
    {attempt?<OpenRubricFeedback key={attempt.id} attemptId={attempt.id}><div><h3>{attempt.status==='pending_review'?'待教师复核':attempt.score==null?'提交已保存':'得分 '+Math.round(attempt.score*100)+'%'}</h3>
     <p>{attempt.late?'逾期补交':'按时提交'} · 评分规则 {attempt.scoring_version}</p>
     {feedback.map((f:any,i:number)=><p key={i}>{f.prompt} {f.correct===true?'✓':f.correct===false?'✕':''} {f.answer!=null?'正确答案 '+answerText(f.answer):''} {f.explanation||f.comment||f.message} {f.skill&&'知识点 '+f.skill} {f.recommendation} {f.review_version&&'评分版本 '+f.review_version}</p>)}
    </div></OpenRubricFeedback>:task.status==='published'&&task.assignment_status!=='cancelled'?<form onFocusCapture={()=>beginAnswer(task.id)} onSubmit={e=>{e.preventDefault();if(confirm('确认提交？提交后作答将冻结。'))save(e.currentTarget,task,false)}}>
     {task.mode==='quiz'?task.questions.map((q:any)=><fieldset key={q.id}><legend>{q.prompt}</legend>{['single','boolean','multi'].includes(q.kind||'single')&&q.options?.length?q.options.map((option:string,index:number)=><label className="choice" key={index}>
      <input name={q.id} type={q.kind==='multi'?'checkbox':'radio'} value={index} defaultChecked={String(task.draft?.answers?.[q.id]||'').split(',').includes(String(index))}/>{option}
     </label>):<textarea name={q.id} maxLength={2000} defaultValue={task.draft?.answers?.[q.id]||''}/>}</fieldset>)
     :task.mode!=='checkin'&&<label>{task.mode==='code'?'Python程序':'提交内容'}<textarea name="text" maxLength={20000} defaultValue={task.draft?.text||''}/></label>}
     <p className="muted">进入本任务作答区后自动计时；离开页面或切换到后台的时间不计入。可按需暂停。</p>
     <ActivityTimer id={'task:'+task.id} label="教师任务用时" baseMinutes={task.draft?.minutes||0}/>
     <button disabled={busy} type="button" onClick={e=>save(e.currentTarget.form!,task,true)}>暂存作答</button>
     <button disabled={busy} type="submit">提交并查看反馈</button>
    </form>:<p>当前任务已停止接收提交</p>}
   </details>
  })}
  </div>
 </>;
}
