import {useEffect,useState} from 'react';
import {api} from './api';

type Candidate={id:string;title:string;canonical_url:string;provider:string;excerpt:string;
 course_id:string|null;skill_id:string;goal_id:string|null;created_at:string};

export function ContentCandidates(){
 const [items,setItems]=useState<Candidate[]>([]),[error,setError]=useState(''),[message,setMessage]=useState(''),[busy,setBusy]=useState(false);
 async function load(){setItems(await api<Candidate[]>('/admin/content-candidates'))}
 useEffect(()=>{void load().catch(e=>setError((e as Error).message))},[]);
 async function review(item:Candidate,approved:boolean,form:HTMLFormElement){
  const fields=new FormData(form);setBusy(true);setError('');setMessage('');
  try{await api('/admin/content-candidates/'+item.id+'/review','POST',{
   approved,confirmed:true,source_license:String(fields.get('license')||''),reason:String(fields.get('reason')||'')});
   await load();setMessage(approved?'已保存为学校审核资料，请继续逐题核对并发布。':'候选来源已拒绝。');}
  catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 return <details className="card" aria-label="联网内容候选审核"><summary>联网内容候选审核</summary>
  <p>先核对原网页、摘录与使用许可。批准来源不会自动发布题目；题目仍需逐题审核。</p>
  <button disabled={busy} onClick={()=>void load().catch(e=>setError((e as Error).message))}>刷新候选</button>
  {error&&<p role="alert">{error}</p>}{message&&<p role="status">{message}</p>}
  {!items.length&&<p>暂无待审核来源。</p>}
  {items.map(item=><article className="listrow" key={item.id}><h3>{item.title}</h3>
   <p>课程 {item.course_id||'待确认'} · 知识点 {item.skill_id} · {item.provider} · {new Date(item.created_at).toLocaleString()}</p>
   <a href={item.canonical_url} target="_blank" rel="noopener noreferrer">打开原网页核对 ↗</a>
   <pre className="source-excerpt">{item.excerpt}</pre>
   <form onSubmit={e=>{e.preventDefault();void review(item,true,e.currentTarget)}}>
    <label>来源与使用许可说明<input name="license" maxLength={1000} required/></label>
    <button disabled={busy}>确认来源并批准</button>
   </form>
   <form onSubmit={e=>{e.preventDefault();void review(item,false,e.currentTarget)}}>
    <label>拒绝原因<input name="reason" maxLength={1000} required/></label>
    <button disabled={busy}>拒绝此来源</button>
   </form>
  </article>)}
 </details>
}
