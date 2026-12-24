import {useState} from 'react';
import {api,parse} from './api';
import {TaskSupplement} from './TaskSupplement';
import {PublishTask} from './PublishTask';

type Obj=Record<string,any>;
function Tag({children}:{children:React.ReactNode}){return <span className="tag">{children}</span>}
function Card({children,className=''}:{children:React.ReactNode;className?:string}){return <section className={'card '+className}>{children}</section>}

const modeLabel:Obj={quiz:'客观练习',text:'文本提交',link:'链接提交',checkin:'打卡任务',code:'代码判题'};
function kindOf(t:Obj):string{
 if(t.mode==='quiz'&&t.questions?.some((q:Obj)=>q.kind==='subjective'))return '主观复核';
 return modeLabel[t.mode]||t.mode;
}
function typeKey(t:Obj):string{
 if(t.mode==='quiz')return t.questions?.some((q:Obj)=>q.kind==='subjective')?'subjective':'objective';
 return 'other';
}
const statusGroups:[string,string][]=[['all','全部状态'],['draft','草稿'],['published','已发布'],['ended','已结束']];
const typeGroups:[string,string][]=[['all','全部类型'],['objective','客观练习'],['subjective','主观复核'],['other','文本/链接/打卡']];

export function TeacherTaskList({tasks,busy,states,percent,action,refresh,setEditor,setMembers,setNotice,setDetail}:{
 tasks:Obj[];busy:boolean;states:Obj;percent:(v:number|null)=>string;
 action:(fn:()=>Promise<any>,message?:string)=>Promise<any>;refresh:()=>void;
 setEditor:(v:Obj)=>void;setMembers:(v:Obj[])=>void;setNotice:(v:string)=>void;setDetail:(v:Obj)=>void;
}){
 const [statusFilter,setStatusFilter]=useState('all');
 const [typeFilter,setTypeFilter]=useState('all');
 const [search,setSearch]=useState('');
 const [open,setOpen]=useState('');

 function matchStatus(t:Obj){
  if(statusFilter==='draft')return t.status==='draft';
  if(statusFilter==='published')return t.status==='published';
  if(statusFilter==='ended')return ['closed','revoked'].includes(t.status);
  return true;
 }
 const shown=tasks.filter(t=>matchStatus(t)&&(typeFilter==='all'||typeKey(t)===typeFilter)&&(!search.trim()||t.title.includes(search.trim())))
  .sort((a,b)=>((a.status==='draft'?0:1)-(b.status==='draft'?0:1))||String(a.due_at).localeCompare(String(b.due_at)));

 return <>
  <Card>
   <div className="formgrid">
    <label className="field">状态<select value={statusFilter} onChange={e=>setStatusFilter(e.target.value)}>{statusGroups.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
    <label className="field">类型<select value={typeFilter} onChange={e=>setTypeFilter(e.target.value)}>{typeGroups.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
    <label className="field">搜索标题<input value={search} onChange={e=>setSearch(e.target.value)} placeholder="按标题筛选"/></label>
   </div>
   <p className="muted">共 {shown.length} 个任务{shown.length!==tasks.length&&`（全部 ${tasks.length} 个）`} · 点击标题行展开或收起详情</p>
  </Card>
  <div className="teacher-task-grid-shell"><div className="teacher-task-grid">{shown.map((t:Obj)=>{
   const total=t.submissions.length;
   const done=t.submissions.filter((s:Obj)=>s.status==='completed').length;
   const overdue=t.status==='published'&&new Date(t.due_at).getTime()<Date.now()&&done<total;
   const progress=t.status==='draft'?'待发布':`已交 ${done}/${total}${overdue?' · 有逾期':''}`;
   return <Card key={t.id} className={'teacher-task-card'+(open===t.id?' is-expanded':'')}>
    <h2 className="teacher-task-heading"><button type="button" className="teacher-task-toggle" aria-expanded={open===t.id} onClick={()=>setOpen(open===t.id?'':t.id)}><span>{t.title}</span><Tag>{states[t.status]}</Tag></button></h2>
    <p className="muted">{kindOf(t)} · 截止 {new Date(t.due_at).toLocaleString()} · {progress}{open===t.id?' · 点击收起':' · 点击展开'}</p>
    {open===t.id&&<>
     <p>{t.description}</p>
     {['published','closed','revoked'].includes(t.status)&&<TaskSupplement task={t} onChanged={refresh}/>}
     {t.status==='draft'&&<button onClick={()=>action(async()=>{const c=await api('/classes/'+t.class_id);setMembers(c.members.filter((m:Obj)=>m.status==='active'));setEditor({kind:'task',record:t})},'')}>编辑任务草稿</button>}
     {t.status==='draft'&&<PublishTask task={t} onChanged={message=>{setNotice(message);refresh()}}/>}
     {t.status==='draft'&&<button onClick={()=>confirm('删除后该草稿不再显示，数据保留用于审计。确认删除？')&&action(()=>api(`/teacher/tasks/${t.id}`,'DELETE'),'草稿已删除')}>删除草稿</button>}
     {['revoked','closed'].includes(t.status)&&<button disabled={busy} onClick={()=>action(()=>api(`/teacher/tasks/${t.id}/reissue`,'POST'),'已建立关联修订草稿，请编辑后再发布')}>创建修订版草稿</button>}
     {t.status==='published'&&<><button onClick={()=>confirm('撤回将取消未完成分配并释放负荷，确认？')&&action(()=>api(`/teacher/tasks/${t.id}/withdraw`,'POST'))}>撤回</button><button onClick={()=>confirm('关闭后不接受新提交，确认？')&&action(()=>api(`/teacher/tasks/${t.id}/close`,'POST'))}>关闭提交</button></>}
     {t.status!=='draft'&&<div className="scroll"><table><thead><tr><th>学生</th><th>状态</th><th>成绩</th><th>反馈</th></tr></thead><tbody>{t.submissions.map((s:Obj)=><tr key={s.assignment_id}><td>{s.name}</td><td>{states[s.status]} / {states[s.grade_status]||'未提交'}</td><td>{s.open_rubric_feedback?(s.open_rubric_feedback.status==='reviewed'?`${s.open_rubric_feedback.earned} / ${s.open_rubric_feedback.maximum} · 复核版本 ${s.open_rubric_feedback.version}`:({pending_review:'待分维度复核',review_unavailable:'审核不可用，得分已隐藏',disabled:'分维度反馈未启用'} as Obj)[s.open_rubric_feedback.status]||'暂无有效评分'):percent(s.score)}</td><td>{s.attempt_id&&<button onClick={()=>setDetail({...s,has_subjective:t.questions.some((q:Obj)=>q.kind==='subjective')})}>查看提交</button>}</td></tr>)}</tbody></table></div>}
    </>}
   </Card>
  })}</div></div>
  {!shown.length&&<Card><p className="muted">没有符合筛选条件的任务。</p></Card>}
 </>
}
