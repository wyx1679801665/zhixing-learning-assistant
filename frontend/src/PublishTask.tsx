import {useState} from 'react';
import {api} from './api';
import {OpenRubricStatus} from './OpenRubricStatus';

export function PublishTask({task,onChanged}:{task:any;onChanged:(message:string)=>void}){
 const [preview,setPreview]=useState<any|null>(null);
 const [busy,setBusy]=useState(false);
 const [message,setMessage]=useState('');
 const ordinary=['text','link','checkin'].includes(task.mode);
 const modeLabel:Record<string,string>={quiz:'测验',code:'代码任务',text:'文本提交',link:'链接提交',checkin:'打卡任务'};
 async function directPublish(){
  setBusy(true);setMessage('');
  try{
   const result=await api<any>('/teacher/tasks/'+task.id+'/publish','POST');
   const notice=result.budget_conflicts?.length?'已发布，部分学生的学习时间预算冲突，请查看班级进度':'任务已直接发布给学生，无需管理员审核';
   setPreview(null);setMessage(notice);onChanged(notice);
  }catch(e){setMessage((e as Error).message)}finally{setBusy(false)}
 }
 async function inspect(){
  setBusy(true);setMessage('');
  try{
   setPreview(await api<any>('/teacher/tasks/'+task.id+'/publish-preview'));
  }catch(e){setMessage((e as Error).message)}finally{setBusy(false)}
 }
 async function publish(){
  setBusy(true);
  try{
   const result=await api<any>('/teacher/tasks/'+task.id+'/publish','POST',{
    task_version:preview.task_version,recipient_ids:preview.recipient_ids,
    resource_version_id:preview.resource_version_id,budget_conflicts:preview.budget_conflicts
   });
   const notice=result.budget_conflicts?.length?'已发布，预算冲突学生 '+result.budget_conflicts.join('、')+'，请评估重规划':'发布成功';
   setMessage(notice);setPreview(null);onChanged(notice);
  }catch(e){setMessage((e as Error).message);setPreview(null)}finally{setBusy(false)}
 }
 return <div>{task.mode==='quiz'&&task.questions?.some((q:any)=>q.kind==='subjective')&&<OpenRubricStatus taskId={task.id}/>}
  {ordinary&&<><p className="footnote">无需管理员审核；学生提交即完成，不打分，不写入知识掌握度。</p><button disabled={busy} onClick={directPublish}>直接发布给学生</button></>}
  <button disabled={busy} onClick={inspect}>{ordinary?'预览接收人':'预览接收人并发布'}</button>
  {preview&&<section><h3>发布前核对</h3>
   <p>截止：{new Date(preview.due_at).toLocaleString()} · 预计{preview.minutes}分钟 · {modeLabel[preview.mode]||'任务'}{preview.mode==='quiz'?' · '+preview.question_count+'道题':''}</p>
   <p>关联资料：{preview.resource_title||'无'}{preview.resource_version_id?'（版本 '+preview.resource_version_id+'）':''}</p>
   <p>接收{preview.recipients.length}人，发布时冻结内容及成员快照</p>
   {preview.recipients.map((m:any)=><p key={m.user_id}>{m.name} · {m.username}{preview.budget_conflicts.includes(m.user_id)?' · 学习时间预算冲突':''}</p>)}
   {preview.budget_conflicts.length>0&&<p role="alert">有{preview.budget_conflicts.length}名学生的学习时间预算冲突，发布后需查看重规划建议。</p>}
   <button disabled={busy||!preview.recipients.length} onClick={publish}>确认发布任务</button>
   <button disabled={busy} onClick={()=>setPreview(null)}>取消发布</button></section>}
  {message&&<p role="status">{message}</p>}
 </div>
}
