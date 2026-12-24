import {Fragment,useEffect,useState} from 'react';
import {api,ApiError} from './api';

type Filters={actor:string;target:string;category:string;action:string;result:string;start_at:string;end_at:string};
const empty:Filters={actor:'',target:'',category:'',action:'',result:'',start_at:'',end_at:''};
type AuditRow={id:string;created_at:string;actor_id:string|null;actor_label:string;actor_name:string|null;actor_username:string|null;actor_role_label:string;actor_is_system:boolean;action:string;action_label:string;category_label:string;target_id:string|null;target_label:string;target_name:string|null;target_type_label:string;target_name_basis:string;class_name:string|null;result:string;display_result:string;result_label:string;detail_summary:string};
type Result={items:AuditRow[];total:number;page:number;page_size:number;has_next:boolean;categories:{value:string;label:string}[]};
export function AuditLog({refreshToken=0}:{refreshToken?:number}){
 const [draft,setDraft]=useState<Filters>({...empty}),[filters,setFilters]=useState<Filters>({...empty});
 const [expanded,setExpanded]=useState<string|null>(null);
 const [page,setPage]=useState(1),[pageSize,setPageSize]=useState(25),[revision,setRevision]=useState(0);
 const [data,setData]=useState<Result|null>(null),[error,setError]=useState(''),[loading,setLoading]=useState(false);
 useEffect(()=>{let active=true;setLoading(true);setError('');setExpanded(null);
  api<Result>('/admin/audit/readable?'+new URLSearchParams({...filters,page:String(page),page_size:String(pageSize)}))
   .then(result=>{if(active)setData(result)}).catch(e=>{if(active){setData(null);setError(e instanceof ApiError&&e.status===404?'当前服务尚未加载新的审计接口，请重启云端搜索版后刷新。':e.message)}}).finally(()=>{if(active)setLoading(false)});
  return()=>{active=false};
 },[filters,page,pageSize,revision,refreshToken]);
 function update(key:keyof Filters,value:string){setDraft({...draft,[key]:value})}
 const time=(value:string)=>new Date(value).toLocaleString('zh-CN',{hour12:false});
 return <section className="card audit-log"><h2>操作记录</h2>
  <p className="muted">查看谁在什么时间，对哪个对象做了什么。姓名与对象名称按当前资料展示；原始编号保留在详情中。</p>
  <form onSubmit={e=>{e.preventDefault();try{const next={...draft};for(const key of ['start_at','end_at'] as const)if(next[key])next[key]=new Date(next[key]).toISOString();setPage(1);setFilters(next);setRevision(v=>v+1)}catch{setError('请填写有效的开始和结束时间')}}}>
   <div className="audit-filters">
    <label>操作人<input maxLength={100} value={draft.actor} onChange={e=>update('actor',e.target.value)} placeholder="姓名或账号，也支持编号"/></label>
    <label>操作对象<input maxLength={100} value={draft.target} onChange={e=>update('target',e.target.value)} placeholder="任务、资料、目标名称或编号"/></label>
    <label>业务类别<select value={draft.category} onChange={e=>update('category',e.target.value)}><option value="">全部类别</option>{(data?.categories||[]).map(c=><option key={c.value} value={c.value}>{c.label}</option>)}</select></label>
    <label>操作内容<input maxLength={100} value={draft.action} onChange={e=>update('action',e.target.value)} placeholder="例如：修改任务、登录"/></label>
    <label>操作结果<select value={draft.result} onChange={e=>update('result',e.target.value)}><option value="">全部结果</option><option value="success">操作成功</option><option value="failed">操作失败</option><option value="queued">请求已提交／已加入队列</option><option value="cancelled">已取消</option></select></label>
    <label>开始时间<input type="datetime-local" value={draft.start_at} onChange={e=>update('start_at',e.target.value)}/></label>
    <label>结束时间<input type="datetime-local" value={draft.end_at} onChange={e=>update('end_at',e.target.value)}/></label>
   </div>
   <div className="actions"><button disabled={loading}>查询</button><button type="button" disabled={loading} onClick={()=>{setDraft({...empty});setFilters({...empty});setPage(1)}}>重置筛选</button></div>
  </form>
  {error&&<p role="alert">{error}</p>}
  <p role="status">{loading?'正在读取操作记录…':data?`共 ${data.total} 条记录 · 按最新时间排序`:''}</p>
  {!loading&&!error&&<div className="scroll"><table className="audit-table"><thead><tr><th>时间</th><th>操作人</th><th>操作</th><th>操作对象</th><th>结果</th><th>详情</th></tr></thead><tbody>
   {(data?.items||[]).map(row=><Fragment key={row.id}><tr>
    <td className="audit-time">{time(row.created_at)}</td>
    <td><strong>{row.actor_label}</strong><span className="audit-secondary">{row.actor_is_system?'系统操作':row.actor_role_label}</span>{!row.actor_is_system&&row.actor_username&&<span className="audit-secondary">账号：{row.actor_username}</span>}</td>
    <td><strong>{row.action_label}</strong><span className="audit-secondary">{row.category_label}</span></td>
    <td><strong>{row.target_label}</strong><span className="audit-secondary">{row.target_type_label}{row.class_name?' · '+row.class_name:''}</span></td>
    <td><span className={'audit-result audit-result-'+(['success','failed','queued','cancelled'].includes(row.display_result)?row.display_result:'unknown')}>{row.result_label}</span></td>
    <td><button type="button" className="audit-detail-button" aria-expanded={expanded===row.id} onClick={()=>setExpanded(expanded===row.id?null:row.id)}>{expanded===row.id?'收起详情':'查看详情'}</button></td>
   </tr>{expanded===row.id&&<tr className="audit-detail-row"><td colSpan={6}><div className="audit-details"><dl>
     <dt>完整时间</dt><dd>{time(row.created_at)}<br/><code>{row.created_at}</code></dd>
     <dt>操作人</dt><dd>{row.actor_label} · {row.actor_is_system?'系统操作':row.actor_role_label}{row.actor_username?<><br/>{row.actor_is_system?'触发账号：':'账号：'}{row.actor_username}{row.actor_is_system&&row.actor_name?'（'+row.actor_name+'）':''}</>:null}</dd>
     <dt>操作人编号</dt><dd><code>{row.actor_id||'未记录'}</code></dd>
     <dt>操作对象</dt><dd>{row.target_label}{row.target_name_basis==='current'?'（当前名称）':'（名称不可用）'}</dd>
     <dt>对象编号</dt><dd><code>{row.target_id||'未记录具体对象'}</code></dd>
     <dt>动作代码</dt><dd><code>{row.action}</code></dd>
     <dt>记录编号</dt><dd><code>{row.id}</code></dd>
     <dt>操作说明</dt><dd>{row.detail_summary}</dd>
    </dl><p className="footnote">历史记录未补造变更内容；不展示密码、密钥或内部模型回复。</p></div></td></tr>}</Fragment>)}
  </tbody></table>{!data?.items.length&&<p className="muted">没有符合条件的操作记录，请调整筛选条件。</p>}</div>}
  <div className="actions audit-pagination"><button disabled={loading||page===1} onClick={()=>setPage(page-1)}>上一页</button><span>第 {page} / {Math.max(1,Math.ceil((data?.total||0)/pageSize))} 页</span><button disabled={loading||!data?.has_next} onClick={()=>setPage(page+1)}>下一页</button><label>每页<select value={pageSize} disabled={loading} onChange={e=>{setPageSize(Number(e.target.value));setPage(1)}}><option value={25}>25 条</option><option value={50}>50 条</option><option value={100}>100 条</option></select></label></div>
 </section>;
}
