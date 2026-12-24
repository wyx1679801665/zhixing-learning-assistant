import {useEffect,useRef,useState} from 'react';
import {DiscoveryDraft} from './DiscoveryDraft'
import {api,ApiError} from './api';



export function GoalCreator({classes,onCreated,savedProjectCount}:{classes:any[];savedProjectCount:number;onCreated:(goalId:string)=>void}){
 const [title,setTitle]=useState(''),[date,setDate]=useState(''),[minutes,setMinutes]=useState(300);
 const [proposal,setProposal]=useState<any>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState('');
 const [supplementStatus,setSupplementStatus]=useState<any[]>([]);
 const lock=useRef(false), goalInput=useRef<HTMLTextAreaElement>(null);
 const [draftId,setDraftId]=useState(''),[drafts,setDrafts]=useState<any[]>([]);
 async function loadDrafts(){setDrafts(await api('/engineering-goals/drafts'))}
 useEffect(()=>{void loadDrafts().catch(e=>setMessage(e.message))},[]);

 function editDraft(d:any){
  setSupplementStatus([]);
  setTitle(d.description);
  setDraftId(d.id);
  setDate(d.settings?.due_date||d.proposal?.due_date||'');
  setMinutes(d.settings?.weekly_minutes||d.proposal?.weekly_minutes||300);
  setProposal(d.mode==='unified'&&d.proposal?{...d.proposal,proposal_id:d.id}:null);
  setMessage('正在编辑工程草稿。');
  goalInput.current?.focus();
 }
 function startDraft(){
  setDraftId('');setTitle('');setDate('');setMinutes(300);setProposal(null);setSupplementStatus([]);setMessage('');
  goalInput.current?.focus();
 }
 async function saveDraft(){
  if(lock.current)return;
  lock.current=true;setBusy(true);
  try{
   const d=await api('/engineering-goals/drafts','POST',{draft_id:draftId||undefined,description:title,due_date:date,weekly_minutes:minutes});
   setDraftId(d.id);await loadDrafts();setMessage('工程草稿已保存。');
  }catch(e){setMessage((e as Error).message)}finally{lock.current=false;setBusy(false)}
 }
 async function deleteDraft(id:string){
  if(lock.current||!window.confirm('确定删除这份工程草稿吗？'))return;
  lock.current=true;setBusy(true);
  try{
   await api('/engineering-goals/drafts/'+encodeURIComponent(id),'DELETE');
   if(draftId===id)startDraft();
   setDrafts(current=>current.filter(d=>d.id!==id));
   setMessage('工程草稿已删除。');
  }catch(e){setMessage((e as Error).message)}finally{lock.current=false;setBusy(false)}
 }


 const labels:Record<string,string>={course:'课程目标',knowledge:'知识点目标',project:'工程目标',unclear:'需要补充说明'};
 async function interpret(){
  if(lock.current)return;lock.current=true;setBusy(true);setMessage('正在调用模型识别目标类型和知识范围…');setProposal(null);setSupplementStatus([]);
  let draftSaved=false;
  try{
   const draft=await api('/engineering-goals/drafts','POST',{draft_id:draftId||undefined,description:title,due_date:date,weekly_minutes:minutes});
   draftSaved=true;
   setDraftId(draft.id);
   const value=await api('/goals/interpret','POST',{text:title,cloud_consent:true,draft_id:draft.id});setProposal(value);setDraftId(value.proposal_id);void loadDrafts().catch(()=>{});
   // Time settings belong to the user's form, never to model output.
   setMessage(value.can_save?'模型解析完成，填写时间后可以保存目标与诊断。正式项目最多保存 3 个。':'请补充下面的问题或调整目标后重新解析。');
  }catch(e){setMessage((e instanceof ApiError&&e.status===404?'解析接口或草稿不可用，请刷新后重试。':(e as Error).message)+(draftSaved?' 目标描述与时间设置已保存为草稿；请稍后重新解析，本次失败不代表已完成目标解析。':''))}finally{lock.current=false;setBusy(false)}
 }
 async function requestSupplement(){
  if(!proposal?.proposal_id)return;
  setBusy(true);setMessage('正在生成待审核补充单元…');
  try{await api('/goals/interpretations/'+proposal.proposal_id+'/supplement','POST',{cloud_consent:true});
   const result=await api<{items:any[]}>('/goals/interpretations/'+proposal.proposal_id+'/supplement');
   setSupplementStatus(result.items);setMessage('补充单元已保存，等待管理员审核；不会直接进入诊断。')}
  catch(e){
   try{const result=await api<{items:any[]}>('/goals/interpretations/'+proposal.proposal_id+'/supplement');
    if(result.items.length){setSupplementStatus(result.items);setMessage('补充草稿已经保存，等待管理员审核。');return}
   }catch{ /* Keep the original generation error. */ }
   setMessage((e as Error).message+'；未发现已保存草稿，可稍后重试。');
  }finally{setBusy(false)}
 }
 const issues=[...(!title.trim()?['填写学习目标']:[]),...(!proposal?['点击「大模型解析目标」']:!proposal.can_save?['根据解析结果补充你想完成的成果，再重新解析']:[]),...(!date?['填写截止日期']:[]),...(!Number.isInteger(minutes)||minutes<1||minutes>10080?['每周分钟须为1至10080的整数']:[])];
 return <section className="card" aria-label="目标设定">
 <h2>目标设定</h2>
 {/* 项目名额（savedProjectCount / 3）为内部机制，不向用户展示；达到上限时后端会在保存时返回明确错误提示 */}
 <section aria-label="诊断草稿">
  <div className="actions"><h3>诊断草稿（{drafts.length}）</h3>{draftId&&<button type="button" disabled={busy} onClick={startDraft}>新建草稿</button>}</div>
  {drafts.length>0?<ul className="goal-draft-list">{drafts.map(d=><li key={d.id} className="goal-draft-row">
   <span>{d.description}{draftId===d.id&&<small>（当前草稿）</small>}</span>
   <div className="actions">
    <button type="button" disabled={busy} onClick={()=>editDraft(d)}>编辑</button>
    <button type="button" disabled={busy} onClick={()=>void deleteDraft(d.id)}>删除</button>
   </div>
  </li>)}</ul>:<p className="muted">暂无工程草稿。</p>}
 </section>
 <p>描述你想学什么或做出什么，模型会匹配课程与知识点。</p>
 {message&&<p role="status">{message}</p>}
 <form noValidate onSubmit={async e=>{
  e.preventDefault();if(lock.current)return;if(issues.length){setMessage('保存前请完成：'+issues.join('；'));return;}
  const form=new FormData(e.currentTarget);lock.current=true;setBusy(true);
  try{const saved=await api('/goals/from-interpretation','POST',{proposal_id:proposal.proposal_id,due_date:date,weekly_minutes:minutes,class_id:form.get('class_id')||null,preference:'unspecified'});setDrafts(current=>current.filter(d=>d.id!==proposal.proposal_id));setDraftId('');setMessage('学习内容已确认，请先完成首次诊断并交卷，再生成学习路径');onCreated(saved.id)}catch(e){setMessage((e as Error).message)}finally{lock.current=false;setBusy(false)}
 }}>
 <label className="field">学习目标<textarea ref={goalInput} aria-label="学习目标" disabled={busy} value={title} maxLength={2000} required onChange={e=>{setTitle(e.target.value);setProposal(null);setMessage('')}} placeholder="例如：两周学完数据结构；掌握Python递归；用OpenGL实现一个简单渲染器"/></label>
 <p>解析会使用目标描述和公开课程目录匹配资料，联网搜索开启时也会检索公开技术关键词。</p>
 <button type="button" disabled={busy||!title.trim()} onClick={()=>void interpret()}>{busy?'正在处理…':'大模型解析目标'}</button>
 {proposal&&<section aria-label="目标解析结果"><h3>{labels[proposal.goal_type]||'解析结果'}</h3><p>{proposal.model_called?(proposal.model?'已调用 '+proposal.model:'已调用模型'):'未调用模型'}</p><p>{proposal.summary}</p><p>自动匹配范围：{proposal.skills.map((s:any)=>s.name).join('、')||'尚未匹配'}</p>{!!proposal.custom_topics?.length&&<ol aria-label="计划学习任务">{proposal.custom_topics.map((topic:string)=><li key={topic}>{topic}</li>)}</ol>} {proposal.learning_materials?.topics&&<details open><summary>参考资料与预计学习量</summary>
  {Object.entries(proposal.learning_materials.topics).map(([key,item]:[string,any])=><div key={key}>
   <h4>{proposal.skills.find((skill:any)=>skill.id===key)?.name||key}</h4>
   <p>{item.workload.pages} 页阅读 · {item.workload.video_minutes} 分钟视频 · {item.workload.exercises} 项练习（估计）</p>
   {item.documents.length?<ul>{item.documents.map((doc:any)=><li key={doc.id}><a href={'/api/v1/resources/'+doc.id+'/download'}>{doc.title}</a></li>)}</ul>:<p>建议资料：{item.suggested_material}</p>}
  </div>)}
  {!!proposal.learning_materials.external?.length&&<><h4>外部参考链接</h4><ul>{proposal.learning_materials.external.map((item:any)=><li key={item.url}><a href={item.url} target="_blank" rel="noopener noreferrer">{item.title||item.url}</a>{item.platform&&' · '+item.platform}</li>)}</ul></>}
 </details>}
{proposal.scope_warnings?.map((s:string,i:number)=><p key={'scope'+i}>范围检查：{s}</p>)}{proposal.clarifications.map((s:string,i:number)=><p key={'clarify'+i}>请补充：{s}</p>)}{proposal.uncovered_capabilities.map((s:string,i:number)=><p key={'gap'+i}>未知／未诊断／待补齐：{s}</p>)}
{!!proposal.uncovered_capabilities?.length&&<div><button type="button" disabled={busy||!!supplementStatus.length} onClick={()=>void requestSupplement()}>申请生成补充课程草稿</button><p>需要云端模型；生成内容由管理员审核，不能直接作为诊断题。</p>{supplementStatus.map((u:any)=><p key={u.id}>补充单元 {u.ordinal+1}：{u.addressed_capability?'对应能力缺口：'+u.addressed_capability+' · ':''}{u.status==='approved'?'内容审核通过，等待正式发布':u.status==='rejected'?'已拒绝：'+u.review_comment:'待审核'}</p>)}</div>}</section>}
 <label className="field">每周目标分钟<input aria-label="每周目标分钟" type="number" disabled={busy} min={1} max={10080} required value={minutes} onBlur={()=>{if(draftId&&Number.isInteger(minutes)&&minutes>0&&minutes<=10080)void saveDraft()}} onChange={e=>setMinutes(Number(e.target.value))}/></label>
 <label className="field">截止日期<input aria-label="目标截止日期" type="date" disabled={busy} value={date} required onBlur={()=>{if(draftId&&date)void saveDraft()}} onChange={e=>setDate(e.target.value)}/></label>
 <label className="field">关联班级（默认私有）<select name="class_id" disabled={busy}><option value="">私有目标</option>{classes.filter(c=>c.status==='active').map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
 <p role="status">{issues.length?'保存前请完成：'+issues.join('；'):'可以确认学习内容并生成时间计划。'}</p>
 <button type="button" disabled={busy||!title.trim()} onClick={()=>void saveDraft()}>{draftId?'保存草稿修改':'保存工程草稿'}</button>
 <button className="primary goal-save-button" disabled={busy}>{busy?'正在处理…':'保存目标与诊断'}</button>
 </form><details><summary>联网个人学习草案</summary><DiscoveryDraft text={title} due={date} weekly={minutes}/></details></section>
}
