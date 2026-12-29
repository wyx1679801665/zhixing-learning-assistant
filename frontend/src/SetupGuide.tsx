import {useEffect,useState} from 'react'
import {api} from './api'
import {requestId} from './requestId'
import './setup-guide.css'

const base='/admin/onboarding/'
const labels: Record<string,string>={all:'课程与题库',questions:'题库草稿',courses:'课程草稿',catalog:'仅准备目录'}
type Job={id:string,state:string,scope:string,batch:string,step:string,done:number,total:number,
  message:string,backup?:string,added:number,created:number,updated:string}
type Summary={welcome:boolean,job:Job|null,fingerprint:string,catalog:number,total:number,
  guides:number,lessons:number,videos:number,pending:number,paused:number,questions:number,
  existing:number,ready:number,waiting:number,issues:number,drafts:number,published:number,
  archived:number,new:number,conflicts:string[],foundation:boolean,professional:boolean,linked:number}
type Props={entry:'first'|'deployment'|'questions'|'courses',batch?:string,after?:()=>void}

export function SetupGuide({entry,batch='',after}:Props){
 const first=entry==='first'
 const [s,set]=useState<Summary>(),[job,track]=useState<Job|null>(null)
 const [scope,choose]=useState(entry==='courses'||entry==='questions'?entry as string:'all')
 const [err,say]=useState(''),[busy,lock]=useState(false),[closed,close]=useState(false)
 const [expanded,open]=useState(first),[review,show]=useState(false)
 const active=job?.state==='running'
 const retry=job&&['failed','interrupted','partial'].includes(job.state)
 const [restored,restore]=useState<string>()
 const group=scope==='questions'?(restored??batch):''
 async function read(){
   const x=await api<Summary>(base+'preview','POST',{})
   set(x);track(x.job);say('');show(false)
 }
 useEffect(()=>{
   restore(undefined);if(!expanded||closed)return
   read().catch(e=>say(e.message))
 },[expanded,closed,batch])
 useEffect(()=>{
   if(!active||!expanded||closed)return
   let stop=false,timer:number
   async function poll(){
     try{
       const x=await api<{job:Job}>(base+'progress?id='+job!.id)
       if(stop)return
       if(x.job.state!=='running'){
         await read();after?.();return
       }
       track(x.job);timer=window.setTimeout(poll,900)
     }catch(e){if(!stop)say((e as Error).message)}
   }
   timer=window.setTimeout(poll,600)
   return ()=>{stop=true;clearTimeout(timer)}
 },[active,job?.id,expanded,closed])
 async function act(fn:()=>Promise<void>){
   lock(true);say('')
   try{await fn()}catch(e){say((e as Error).message)}finally{lock(false)}
 }
 function leave(dest:string){
   void act(async()=>{
     if(first)await api(base+'skip','POST',{})
     close(true)
     if(dest)location.hash=dest
   })
 }
 const resume=retry&&job.scope===scope&&job.batch===group
 function start(){
   void act(async()=>{
     const r=await api<Job>(base+(resume?'retry':'start'),'POST',{
       fingerprint:s!.fingerprint,scope,batch:group,request_id:requestId(),confirm:true,
       previous:resume?job!.id:''})
     track(r);show(false)
   })
 }
 if(closed||first&&!s?.welcome)return null
 const panel=<div className="prepare-panel">
   {first&&<><small>首次设置　·　教学资料 → AI 服务（可选）→ 开始使用</small>
     <h2>{job?.state==='done'?'教学资料准备结果':'欢迎使用知行'}</h2></>}
   {err&&<p role="alert">{err} <button onClick={()=>act(read)}>重新检查</button></p>}
   {!s&&!err&&<p>正在核对本机资料…</p>}
   {s&&<>
     <div className="prepare-counts">
       <div>已准备课程目录<strong>{s.catalog} / {s.total} 门</strong></div>
       <div>资源包内讲义<strong>{s.guides} / {s.lessons} 节</strong></div>
       <div>已导入练习题<strong>{s.existing} / {s.questions} 道</strong></div>
     </div>
     <p>全校专业课　草稿 {s.drafts} · 已发布 {s.published} · 已归档 {s.archived} · 已关联导读 {s.linked} 节</p>
     <p>题库　可导入 {s.ready} · 等待目录 {s.waiting} · 需修订 {s.issues}</p>
     <details><summary>检查详情与上次记录</summary>
       <p>包内视频入口 {s.videos} 节，其中 {s.pending} 节待教学复核。视频播放需要联网。暂停补充内容 {s.paused} 门。</p>
       <p>关联数按内置课程的导读和知识点统计。学生可见范围取决于发布、选课与资料设置。</p>
       {job&&<p>上次任务　{new Date(job.updated).toLocaleString()} · {labels[job.scope]} {job.batch} · {job.backup||'尚无备份编号'}</p>}
     </details>
     {!!s.conflicts.length&&<p>以下同名课程将跳过，请人工核对：{s.conflicts.join('、')}</p>}
     {job&&<div role="status">
       {active?<><strong>{job.step} · 已完成 {job.done}/{job.total} 步</strong>
       <progress max={job.total} value={job.done}/></>:<p>{job.message}</p>}
       本次新增 {job.created} 门课程草稿、{job.added} 道练习题草稿。
     </div>}
     {!active&&<fieldset disabled={busy}>
       <div className="actions">
         <label>准备范围　<select value={scope} onChange={e=>{choose(e.target.value);restore(undefined);show(false)}}>
           {Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}
         </select></label>
         {group&&<span>题目批次 {group}</span>}{!review&&<button className="primary" onClick={()=>show(true)}>查看准备清单</button>}
         <button onClick={()=>act(read)}>检查完整性</button>
       </div>
       {retry&&!resume&&<button onClick={()=>{choose(job.scope);restore(job.batch);show(false)}}>查看上次范围（{labels[job.scope]} {job.batch}）</button>}
       {review&&<div className="prepare-confirm">
         <strong>{labels[scope]} {group||(['questions','all'].includes(scope)?'· 全部批次':'')}</strong>
         <p>先备份并校验已有数据。{s.foundation?'补充 Python 基础内容和基础题库。':''}
           {s.professional?'补充专业目录。':''}
           {['all','courses'].includes(scope)?'最多新增 '+s.new+' 门课程草稿。':''}
           {['all','questions'].includes(scope)?'补齐目录后重检，导入合格练习题草稿。':''}</p>
         <p><strong>新增的配套导读将立即向全校公开。</strong>课程和候选题仍需审核发布。已有课程和题目将跳过，不会自动给班级开课。</p>
         <div className="actions"><button className="primary" onClick={start}>{resume?'确认并继续准备':'确认并开始准备'}</button>
         <button onClick={()=>show(false)}>取消</button></div>
       </div>}
       {first&&<div className="actions">
         <button onClick={()=>leave('settings')}>配置 AI 服务</button>
         <button onClick={()=>leave('offerings')}>管理全校课程</button>
         <button onClick={()=>leave('bank')}>审核练习题</button>
         <button onClick={()=>leave('')}>{job?.state==='done'?'完成设置':'稍后设置'}</button>
       </div>}
       {entry==='deployment'&&<div className="actions"><a href="#bank">审核练习题</a><a href="#offerings">管理全校课程</a><a href="#settings">配置 AI 服务</a></div>}
       {first&&<small>可随时从「部署与备份」继续。跳过 AI 设置也能管理教学资料。</small>}
     </fieldset>}
   </>}
 </div>
 if(first)return <section className="card">{panel}</section>
 return <details className="prepare-box" onToggle={e=>{if(e.target===e.currentTarget)open(e.currentTarget.open)}}>
   <summary>{entry==='deployment'?'教学资源初始化':entry==='questions'?'自动准备目录与练习题':'准备缺少的专业课程'}</summary>
   {expanded&&panel}
 </details>
}
