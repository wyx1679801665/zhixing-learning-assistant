import {useEffect,useState} from 'react';
import {api} from './api';
const fmtTime=(iso?:string)=>iso?new Date(iso).toLocaleString('zh-CN',{hour12:false}):'';
const fmtDate=(iso?:string)=>iso?new Date(iso).toLocaleDateString('zh-CN'):'';
const levelOf=(p:number)=>p<.45?'待巩固':p<.75?'学习中':'已掌握';
const goalStatus:Record<string,string>={active:'进行中',pending_acceptance:'待确认',confirmed:'已确认',draft:'草稿',completed:'已完成',archived:'已归档'};
function RiskLine({risk}:{risk:any}){
 const names:string[]=risk.skill_names||[];
 const long=risk.reason==='有效测验证据低于0.45'&&names.length>2;
 const date=<span className="muted">· {fmtDate(risk.observed_at)}</span>;
 if(risk.reason==='任务逾期未交')return <p>有 {risk.count} 个任务逾期未交，建议优先补交 {date}</p>;
 if(risk.reason==='有效测验证据低于0.45')return <>
  <p>测验得分偏低的知识点：{(long?names.slice(0,2):names).join('、')||'若干'}{long?` 等 ${names.length} 个`:''}，建议复习后重测 {date}</p>
  {long&&<details><summary>查看全部 {names.length} 个知识点</summary><p className="muted">{names.join('、')}</p></details>}
 </>;
 return <p>{risk.reason} {date}</p>;
}
export function ProfileExplorer({classId}:{classId?:string}){
 const base=classId?'/teacher/classes/'+classId+'/profile':'/learners/me/profile';
 const [profile,setProfile]=useState<any>(null);
 const [history,setHistory]=useState<any[]>([]);
 const [events,setEvents]=useState<any[]>([]);
 const [error,setError]=useState('');
 const [busy,setBusy]=useState(false);
 const [historical,setHistorical]=useState(false);
 useEffect(()=>{let active=true;setProfile(null);setHistory([]);setHistorical(false);setError('');
  api<any>(base).then(p=>{if(active)setProfile(p)}).catch(e=>{if(active)setError(e.message)});
  return()=>{active=false};
 },[base]);
 async function load(kind:'current'|'history'|'events'){
  setBusy(true);setError('');
  try{
   if(kind==='current'){setProfile(await api(base+(classId?'':'/refresh'),classId?'GET':'POST'));setHistorical(false)}
   if(kind==='history')setHistory(await api<any[]>(base+'/history'));
   if(kind==='events')setEvents(await api<any[]>(base+'/refresh-events'));
  }catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 return <section className="card"><h2>{classId?'班级画像快照':'完整学习画像'}</h2>
  {error&&<p role="alert">{error}</p>}
  <button disabled={busy} onClick={()=>load('current')}>刷新当前画像</button>
  <button disabled={busy} onClick={()=>load('history')}>查看画像历史</button>
  {!classId&&<button disabled={busy} onClick={()=>load('events')}>查看刷新任务</button>}
  {profile&&<>
   {classId?<><p>版本{profile.version} · {historical?'历史快照':'当前读取'} · {profile.generated_at} · {profile.data_quality?.status}</p>
    {profile.data_quality?.status==='stale'&&<p role="alert">刷新失败，正在显示上一有效版本，请重试。</p>}
    <p>统计窗口 全部本班授权记录 · 完成{profile.task_metrics.completed}/{profile.task_metrics.assigned} · 学习{profile.learning_time}分钟 · 风险{profile.risk_students}人</p>
    {Object.entries(profile.mastery_distribution||{}).map(([skill,value]:any)=><p key={skill}>{skill} · 已测{value.tested}人 · 掌握{value.mastered}人 · 薄弱{value.weak}人</p>)}
   </>:<>
    <p className="muted">更新于 {fmtTime(profile.generated_at)}{historical?' · 历史快照':''} · 统计范围 {fmtDate(profile.query_window?.from)||'暂无起点'} 至 {fmtDate(profile.query_window?.through)||'暂无记录'}</p>
    {profile.data_quality?.status==='stale'&&<p role="alert">刷新失败，正在显示上一有效版本，请重试。</p>}
    <h3>学习目标</h3>
    {profile.learning_context.goals.map((g:any)=><p key={g.id}>{g.title} <span className="muted">· {goalStatus[g.status]||g.status}</span></p>)}
    {!profile.learning_context.goals.length&&<p>暂无学习目标，可先在首页确认一个学习目标</p>}
    <h3>学习行为</h3>
    <p>实际学习 {profile.learning_behavior.actual_minutes} 分钟 · 任务完成 {profile.learning_behavior.completed}/{profile.learning_behavior.assigned}</p>
    <h3>知识掌握</h3>
    {(()=>{const items=Object.entries(profile.mastery_state).sort((a:any,b:any)=>a[1].probability-b[1].probability);const line=([skill,m]:any)=><p key={skill}>{m.name||'未命名知识点'} · {Math.round(m.probability*100)}% · {levelOf(m.probability)} <span className="muted">· 证据 {m.evidence_count} 条</span></p>;return <>
     {items.slice(0,3).map(line)}
     {items.length>3&&<details key={profile.generated_at}><summary>其余 {items.length-3} 条知识点（共 {items.length} 条）</summary>{items.slice(3).map(line)}</details>}
    </>})()}
    {!Object.keys(profile.mastery_state).length&&<p>暂无测验证据，当前掌握情况未知</p>}
    <h3>需要关注</h3>
    {profile.risk_summary.map((r:any,i:number)=><RiskLine key={i} risk={r}/>)}
    {!profile.risk_summary.length&&<p>当前没有需要特别关注的事项，继续保持</p>}
    <h3>证据质量</h3>
    <p>有效测验证据 {profile.evidence_quality.valid_observations} 条 · 待复核 {profile.evidence_quality.pending_review} 条</p>
    <details><summary>技术详情</summary>
     <p className="muted">版本 {profile.version} · 规则 {profile.data_quality?.rules_version} · 状态 {profile.data_quality?.status} · 生成时间 {profile.generated_at}</p>
     {profile.risk_summary.map((r:any,i:number)=>!!r.evidence_ids?.length&&<p key={i} className="muted">风险「{r.reason}」证据 ID：{r.evidence_ids.join('、')}</p>)}
    </details>
   </>}
  </>}
  {!!history.length&&<details open><summary>画像历史（{history.length}版）</summary>{history.map(h=><button key={h.id} disabled={busy} onClick={()=>{setProfile({...JSON.parse(h.payload),version:h.version,generated_at:h.created_at,snapshot_id:h.id});setHistorical(true)}}>查看画像版本{h.version}</button>)}</details>}
  {events.map(e=><p key={e.id}>刷新水位{e.source_watermark} · {e.status} · {e.error||'无错误'}</p>)}
 </section>
}
