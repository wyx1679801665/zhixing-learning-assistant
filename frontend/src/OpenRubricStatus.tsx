import {useCallback,useEffect,useState} from 'react';
import {api} from './api';
import {OpenRubricDraft} from './OpenRubricDraft';

const steps=['起草评分维度','管理员审核','启用评分版本','发布任务'];

export function OpenRubricStatus({taskId}:{taskId:string}){
 const [status,setStatus]=useState<any>(null);
 const [versions,setVersions]=useState<any[]>([]);
 const [error,setError]=useState('');
 const load=useCallback(async()=>{
  setError('');
  const s=await api('/teacher/tasks/'+taskId+'/open-rubric-status').catch(e=>{setError(e.message);return null});
  setStatus(s);
  if(s&&s.status!=='disabled')setVersions(await api<any[]>('/teacher/tasks/'+taskId+'/open-rubric-drafts').catch(()=>[]));
 },[taskId]);
 useEffect(()=>{setStatus(null);setVersions([]);void load()},[load]);
 const step=!status||status.status==='disabled'?-1
  :status.status==='unbound'?(versions.some(v=>v.latest_review?.approved===1)?2:versions.length?1:0)
  :status.publication_allowed?3:2;
 return <details open={step>=0&&step<3}><summary>开放题分维度评分准备</summary>
  <p className="muted">分维度评分仅用于成绩，不影响知识画像。</p>
  {status&&status.status!=='disabled'&&<p>{steps.map((label,i)=><span key={label}>{i===step?<strong>{i+1}. {label}</strong>:<span className="muted">{i+1}. {label}</span>}{i<steps.length-1?' → ':''}</span>)}</p>}
  {status&&<p role="status">{status.status==='disabled'?'功能未启用':status.status==='unbound'?'尚未启用评分版本':status.publication_allowed?'评分版本已启用且校验通过，可继续预览接收人并发布':'已启用评分版本，暂不能发布'}{status.publication_reason?' · '+status.publication_reason:''}{status.latest_review_passed===false?' · 最新审核未通过':''}</p>}
  {status?.status==='unbound'&&<OpenRubricDraft taskId={taskId} onChanged={load}/>}
  <button type="button" onClick={()=>void load()}>刷新状态</button>
  {error&&<p role="alert">{error}</p>}
 </details>
}
