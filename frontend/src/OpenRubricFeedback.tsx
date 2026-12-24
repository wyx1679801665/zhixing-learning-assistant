import {ReactNode,useEffect,useState} from 'react';
import {api} from './api';
type Feedback={status:string;version?:number;earned?:string;maximum?:string;created_at?:string};
export function OpenRubricFeedback({attemptId,children}:{attemptId:string;children:ReactNode}){
 const [result,setResult]=useState<Feedback|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 async function load(){setBusy(true);setResult(null);setError('');try{setResult(await api('/submissions/'+attemptId+'/open-rubric-feedback'))}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 useEffect(()=>{let active=true;setResult(null);setError('');setBusy(true);api<Feedback>('/submissions/'+attemptId+'/open-rubric-feedback').then(r=>{if(active)setResult(r)}).catch(e=>{if(active)setError(e.message)}).finally(()=>{if(active)setBusy(false)});return()=>{active=false}},[attemptId]);
 if(result?.status==='legacy')return <>{children}</>;
 return <section aria-label="开放题复核反馈"><h3>教师复核结果</h3>
 {busy&&<p role="status">正在读取复核结果…</p>}
 {result?.status==='reviewed'&&<><p><strong>得分：{result.earned} / {result.maximum}</strong></p><p>复核版本 {result.version} · {result.created_at?new Date(result.created_at).toLocaleString():''}</p><p>此结果为教师复核得分，尚未计入知识掌握度。</p></>}
 {result?.status==='pending_review'&&<p>作答已保存，等待教师按维度复核。</p>}
 {result?.status==='review_unavailable'&&<p role="status">评分标准审核当前不可用，暂不展示得分。请联系教师核实。</p>}
 {result?.status==='disabled'&&<p>分维度复核反馈暂未启用，请联系教师。</p>}
 {error&&<p role="alert">无法读取复核结果：{error}</p>}
 <button type="button" disabled={busy} onClick={()=>void load()}>刷新复核结果</button></section>
}
