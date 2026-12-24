import {useEffect,useState} from 'react';
import {api} from './api';
import {SupplementPackage} from './SupplementPackage';

type Unit={id:string;description:string;proposal_id:string;ordinal:number;status:string;
 payload:{addressed_capability?:string;course:string;chapter:string;knowledge:string;prerequisites:string[];body:string;
 questions:{phase:string;prompt:string;options:string[];answer:number;explanation:string}[]}};

export function GoalSupplementReview(){
 const [units,setUnits]=useState<Unit[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 async function load(){setUnits(await api<Unit[]>('/admin/goal-supplement-units'))}
 useEffect(()=>{void load().catch(e=>setError((e as Error).message))},[]);
 async function review(id:string,approved:boolean,form:HTMLFormElement){
  setBusy(true);setError('');
  try{const comment=String(new FormData(form).get('comment')||'');
   await api('/admin/goal-supplement-units/'+id+'/review','POST',{approved,comment,expected_payload:units.find(u=>u.id===id)?.payload});await load()}
  catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 return <details className="card" aria-label="工程补充单元审核"><summary>工程补充单元审核</summary>
  <p>审核只确认草稿内容；课程、先修关系和题目尚未正式发布，学生诊断不会使用它们。</p>
  <button disabled={busy} onClick={()=>void load().catch(e=>setError((e as Error).message))}>刷新待审单元</button>
  {error&&<p role="alert">{error}</p>}{!units.length&&<p>暂无待审核补充单元。</p>}
  {units.map(unit=><article className="listrow" key={unit.id}><h3>{unit.payload.knowledge}</h3>
   <p>目标：{unit.description} · {unit.payload.course} / {unit.payload.chapter}</p>
   <p>对应能力缺口：{unit.payload.addressed_capability||'历史草稿未记录，请核对目标与正文'}</p>
   <p>建议先修：{unit.payload.prerequisites.join('、')||'无'}</p>
   <details><summary>完整正文与题目</summary><p style={{whiteSpace:'pre-wrap'}}>{unit.payload.body}</p>
    {unit.payload.questions.map((q,i)=><div key={i}><h4>{q.phase} · {q.prompt}</h4>
     <ol>{q.options.map((o,j)=><li key={j}>{o}</li>)}</ol>
     <p>正确答案：{q.answer+1}；解析：{q.explanation}</p></div>)}
   </details>
   {unit.status==='pending_review'&&<><form onSubmit={e=>{e.preventDefault();void review(unit.id,true,e.currentTarget)}}>
    <label>批准依据<input name="comment" required maxLength={1000}/></label>
    <button disabled={busy}>内容审核通过（暂不发布）</button>
   </form>
   <form onSubmit={e=>{e.preventDefault();void review(unit.id,false,e.currentTarget)}}>
    <label>拒绝原因<input name="comment" required maxLength={1000}/></label>
    <button disabled={busy}>拒绝</button>
   </form></>}
   {unit.status==='approved'&&<SupplementPackage unitId={unit.id} onPublished={()=>void load()}/>}
  </article>)}
 </details>
}
