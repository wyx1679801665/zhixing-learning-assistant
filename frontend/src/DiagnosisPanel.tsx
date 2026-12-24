// DiagnosticCoverage 保留在源码中供后续管理员视图复用；学生端不渲染（见下方注释）
import {useState,useEffect,useRef} from 'react';
import {api,ApiError} from './api';
import {DiagnosticMastery} from './DiagnosticMastery';
function duration(seconds:number){
 const hours=Math.floor(seconds/3600),minutes=Math.floor(seconds/60)%60,rest=seconds%60;
 return [hours,minutes,rest].map(value=>String(value).padStart(2,'0')).join(':');
}
export function DiagnosisPanel({diagnosis:d,onChanged,renderFeedback}:{diagnosis:any;onChanged:(d:any)=>void;renderFeedback:(a:any)=>React.ReactNode}){
 const [answers,setAnswers]=useState<Record<string,string>>(d.draft_answers||{}),[error,setError]=useState(''),[message,setMessage]=useState(''),[busy,setBusy]=useState(false),[history,setHistory]=useState<any[]>([]);
 const [cloudRetest,setCloudRetest]=useState(false);
 useEffect(()=>setCloudRetest(false),[d.id]);
 const [clock,setClock]=useState(Date.now);
 useEffect(()=>{if(d.result)return;setClock(Date.now());const timer=window.setInterval(()=>setClock(Date.now()),1000);return()=>window.clearInterval(timer)},[d.id,!!d.result]);
 const started=Date.parse(d.created_at);
 const elapsed=Number.isFinite(started)?Math.max(0,Math.min(86400,Math.floor((clock-started)/1000))):null;
 useEffect(()=>{let active=true;setAnswers(d.draft_answers||{});setError('');setMessage('');api<any[]>('/goals/'+d.goal_id+'/diagnoses').then(h=>{if(active)setHistory(h)}).catch(e=>{if(active)setError(e.message)});return()=>{active=false}},[d.id,d.result?.id]);
 const lock=useRef(false);
 const panelRef=useRef<HTMLElement>(null);
 useEffect(()=>{panelRef.current?.scrollIntoView({behavior:'smooth',block:'start'})},[d.id]);
 async function perform(fn:()=>Promise<void>){if(lock.current)return;lock.current=true;setBusy(true);setError('');try{await fn()}catch(e){setMessage('');setError((e as Error).message)}finally{lock.current=false;setBusy(false)}}
 async function prepareRetest(){
  setMessage('正在准备未曝光重测试卷，缺题时按知识点生成…');
  try{
   const r=await api('/goals/'+d.goal_id+'/diagnoses/retest','POST',{cloud_consent:cloudRetest});
   onChanged(await api('/diagnoses/'+r.id));
   setMessage('');
  }catch(e){
   if(e instanceof ApiError&&e.status===503)throw new Error(e.message+'。请稍后再次点击「使用等价题重测」；若持续缺题或缺少资料，请联系教师补充对应知识点的资料与题目。');
   throw e;
  }
 }
 return <section ref={panelRef} className="card" aria-label="工程与目标诊断试卷"><h2>目标诊断 · {d.questions.length}题</h2>{/* DiagnosticCoverage 的 aside 元素与全局侧边栏样式冲突会浮到左侧栏，且覆盖映射为内部质检信息，不向学生展示 */}<p>本次诊断 · 学习目标第 {d.goal_version} 版</p><details><summary>诊断技术详情</summary><p style={{overflowWrap:'anywhere'}}>题库版本编号：{d.bank_version}</p></details>{!!d.coverage_gaps?.length&&<ul>{d.coverage_gaps.map((gap:{name:string;reason:string},index:number)=><li key={index}>{gap.name}（{gap.reason}）</li>)}</ul>}{!!d.unknown_skills?.length&&<p>本卷未覆盖：{d.unknown_skills.join('、')}。这些知识点在规划中标为未测。</p>}{error&&<p className="error" role="alert">{error}</p>}{message&&<p role="status">{message}</p>}{d.result?<>{!!d.evidence_corrections?.length&&<p role="status">本卷存在题目复核记录：{d.evidence_corrections.map((x:any)=>`第${x.sequence+1}题：${x.reason}`).join("；")}。原成绩保留作历史记录，这些题不再用于当前掌握度计算。</p>}{renderFeedback(d.result)}<p>已保存诊断评分与证据；用时（系统自动计时）：{d.result.minutes} 分钟。</p><DiagnosticMastery mastery={d.mastery||{}} goalId={d.goal_id}/><label className="choice"><input type="checkbox" checked={cloudRetest} disabled={busy} onChange={e=>setCloudRetest(e.target.checked)}/>允许云端模型读取知识点名称及已曝光题干，在缺题时生成新题（可能消耗API额度）</label><button disabled={busy} onClick={()=>perform(prepareRetest)}>{busy?'正在准备重测…':'使用等价题重测'}</button><p className="footnote">重测保留历史；题量按目标及全部先修覆盖确定，已曝光题不会重复使用。模型新题仅用于本次测验，不进入正式审核题库。</p></>:<form onSubmit={e=>{e.preventDefault();if(!confirm('确认交卷？提交后将保存评分和掌握度证据。'))return;perform(async()=>{await api('/diagnoses/'+d.id+'/submit','POST',{answers});onChanged(await api('/diagnoses/'+d.id))})}}>{d.questions.map((q:any,i:number)=><fieldset className="card" key={q.id} disabled={busy}><legend>{i+1}. {q.prompt}</legend>{q.source?.kind==='public_reference'&&<p><a href={q.source.url} target="_blank" rel="noopener noreferrer">命题参考：{q.source.title}</a></p>}{q.kind==='fill'?<label className="field">填写答案<input value={answers[q.id]??''} maxLength={500} required onChange={e=>setAnswers({...answers,[q.id]:e.target.value})}/></label>
:q.kind==='multi'?q.options.map((o:string,j:number)=><label className="choice" key={j}><input type="checkbox" checked={(answers[q.id]||'').split(',').includes(String(j))} onChange={e=>{const set=new Set((answers[q.id]||'').split(',').filter(Boolean));if(e.target.checked)set.add(String(j));else set.delete(String(j));const next={...answers};if(set.size)next[q.id]=[...set].sort().join(',');else delete next[q.id];setAnswers(next)}}/>{o}</label>)
:q.options.map((o:string,j:number)=><label className="choice" key={j}><input type="radio" name={q.id} value={j} checked={answers[q.id]===String(j)} onChange={()=>setAnswers({...answers,[q.id]:String(j)})} required/>{o}</label>)}</fieldset>)}<p>已答 {Object.keys(answers).length}/{d.questions.length} · 未答 {d.questions.map((q:any,i:number)=>!answers[q.id]?i+1:null).filter((n:any)=>n!==null).join('、')||'无'}</p><button type="button" disabled={busy} onClick={()=>perform(async()=>{await api('/diagnoses/'+d.id+'/draft','PUT',answers);setMessage('答案已暂存，可刷新后重新打开恢复；尚未评分。')})}>暂存答案</button><p role="timer" aria-label="诊断系统计时">用时（系统自动计时）：<strong>{elapsed===null?'计时信息暂不可用':duration(elapsed)}</strong></p><button className="primary" disabled={busy}>提交诊断</button></form>}<details><summary>诊断历史（{history.length}次）</summary>{history.map(h=><p key={h.id}><button disabled={busy} onClick={()=>perform(async()=>onChanged(await api('/diagnoses/'+h.id)))}>{new Date(h.created_at).toLocaleString()} · {h.attempt_id?'已提交':'待完成'}</button></p>)}</details></section>
}

