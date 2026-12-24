import {useState} from 'react';
import {api,parse} from './api';
import {SkillName} from './AdditionalSkillPicker';
const criteria=[['correctness','事实与概念正确'],['coverage','评分覆盖全部作答要求'],['no_answer_leak','不向学生预填答案'],['alignment','题目与评分标准一致'],['teaching_support','资料与教学支撑充分']];
export function OpenRubricReviews(){
 const [items,setItems]=useState<any[]>([]),[selected,setSelected]=useState<any>(null),[checks,setChecks]=useState<Record<string,string>>({});
 const [evidence,setEvidence]=useState(''),[message,setMessage]=useState(''),[busy,setBusy]=useState(false);
 async function perform(fn:()=>Promise<void>){setBusy(true);setMessage('');try{await fn()}catch(e){setMessage((e as Error).message)}finally{setBusy(false)}}
 const payload=selected?parse<any>(selected.version.payload):null;
 const question=(()=>{try{const qs=parse<any[]>(selected?.task?.questions||'[]');return qs[0]}catch{return null}})();
 return <details className="card"><summary>开放题评分版本审核</summary><p>此处只列出各任务最新提交且待审核的评分版本，完成五项审核后自动从队列移除。审核不发布任务，也不更新学生掌握度。</p>
 <button type="button" disabled={busy} onClick={()=>void perform(async()=>setItems(await api<any[]>('/admin/open-rubrics')))}>加载待审核列表</button>
 {items.map(i=><div key={i.id}><button type="button" disabled={busy} onClick={()=>void perform(async()=>{setSelected(null);setChecks({});setEvidence('');setSelected(await api('/admin/open-rubrics/'+i.id))})}>审核：{i.task_title||'未命名任务'} · {i.teacher_name||'未知教师'} · {i.created_at?new Date(i.created_at).toLocaleString('zh-CN',{hour12:false}):''}</button></div>)}
 {selected&&<section>
  {!selected.current_prompt_matches&&<p role="alert">题目、知识点映射或教师参考内容已变化，或来源缺失，不允许审核通过。</p>}
  <h3>题目</h3>
  {selected.task?<><p><strong>{selected.task.title}</strong></p><p className="reading">{question?.prompt||'题干读取失败'}</p></>:<p role="alert">来源任务缺失</p>}
  <details><summary>教师参考答案与解析（不向学生下发）</summary><p className="reading">{question?.answer||'未提供参考答案'}</p><p className="reading">{question?.explanation||'未提供解析'}</p></details>
  <h3>评分维度（总分 {payload?.total}）</h3>
  <table><thead><tr><th>维度</th><th>满分</th><th>考查知识点</th></tr></thead><tbody>
   {Object.entries(payload?.dimensions||{}).map(([name,max])=><tr key={name}><td>{name}</td><td>{String(max)}</td><td>{payload?.dimension_skills?.[name]?.length?payload.dimension_skills[name].map((id:string,j:number)=><span key={id}>{j?'、':''}<SkillName id={id}/></span>):'通用维度'}</td></tr>)}
  </tbody></table>
  <h3>最近审核</h3>
  {selected.latest_review?<p>{selected.latest_review.approved?'通过':'未通过'} · {selected.latest_review.evidence} · {selected.latest_review.created_at?new Date(selected.latest_review.created_at).toLocaleString('zh-CN',{hour12:false}):''}</p>:<p>待审核</p>}
  <h3>本次审核结论</h3>
  {criteria.map(([key,label])=><label key={key}>{label}<select disabled={busy} value={checks[key]||''} onChange={e=>setChecks({...checks,[key]:e.target.value})}><option value="">请选择</option><option value="pass">通过</option><option value="fail">不通过</option></select></label>)}
  <label>逐项审核依据<textarea disabled={busy} value={evidence} maxLength={4000} onChange={e=>setEvidence(e.target.value)}/></label>
  <button type="button" disabled={busy||criteria.some(([key])=>!checks[key])||evidence.trim().length<10} onClick={()=>void perform(async()=>{await api('/admin/open-rubrics/'+selected.version.id+'/reviews','POST',{content_hash:selected.version.content_hash,checks:Object.fromEntries(criteria.map(([key])=>[key,checks[key]==='pass'])),evidence});setSelected(null);setChecks({});setEvidence('');setItems(await api<any[]>('/admin/open-rubrics'));setMessage('审核已追加保存；任务仍不发布')})}>保存审核（不发布）</button>
 </section>}{message&&<p role="status">{message}</p>}</details>
}
