import {useState} from 'react'
import {api} from '../api'

type Item={id:string,title:string,subject:string,prior:string,missing:string[],duplicate:boolean,
 current?:{revision:number,status:string,selectable:number,reusable:number},
 lessons:{title:string,note:string,questions:number}[],links:{url:string,title:string,preview:boolean,scope:string}[]}
const labels:Record<string,string>={import:'导入草稿',publish:'审核并发布',permissions:'更新权限',archive:'归档'}
export function Professional({refresh}:{refresh:()=>void}){
 const [items,set]=useState<Item[]>([]),[ids,select]=useState<string[]>([]),[group,filter]=useState(''),
 [msg,say]=useState(''),[busy,lock]=useState(false),[student,S]=useState(true),[teacher,T]=useState(true),
 [action,choose]=useState('import')
 const visible=items.filter(x=>!group||x.subject===group)
 const allowed=(x:Item)=>action==='import'? !x.current&&!x.missing.length&&!x.duplicate:x.current?.status===(action==='publish'?'draft':'published')
 const available=visible.filter(allowed)
 async function load(save=false){
   lock(true);say('')
   try{
     if(save){
       const note=action==='import'?'课程先存为草稿。所选导读将立即作为全校资料发布，仅供本地检索。请确认已复核内容并备份。':action==='archive'?'停止新选课与引用，保留历史记录及导读。':'学生选课'+(student?'开启':'关闭')+'，教师引用'+(teacher?'开启':'关闭')+'。请确认已审核课程及资源。'
       if(!confirm(labels[action]+' '+ids.length+' 门？'+note))return
       const result=await api('/professional','POST',{action,ids,confirm:true,selectable:student,reusable:teacher,
         revisions:Object.fromEntries(items.filter(x=>x.current).map(x=>[x.id,x.current!.revision]))})
       say('已处理 '+result.changed.length+' 门，跳过 '+result.skipped.length+' 门。')
       refresh()
     }
     set(await api<Item[]>('/professional'));select([])
   }catch(e){say((e as Error).message)}finally{lock(false)}
 }
 return <details onToggle={e=>{if(e.currentTarget.open&&!items.length)void load()}} style={{margin:'12px 0',padding:'16px',background:'#f3f9f6',borderRadius:14}}>
 <summary style={{cursor:'pointer',fontWeight:700}}>专业课程资源包 · 37 门</summary>
 <p>先展开课程核对导读与公开课。题数来自题包草稿，学生只能练习已发布的题目。</p>
 {items.some(x=>x.missing.length>0)&&<p>缺少目录时，请在服务器本机进入 <a href="#bank">题库审核</a>，预检题包后准备基础内容及专业目录，再刷新。</p>}
 <fieldset disabled={busy} style={{border:0,padding:0,minWidth:0}}>
 <div className="sg-row">
 <select aria-label="课程分类" value={group} onChange={e=>{filter(e.target.value);select([])}}><option value="">全部分类</option>{[...new Set(items.map(x=>x.subject))].map(g=><option key={g}>{g}</option>)}</select>
 <select aria-label="批量操作" value={action} onChange={e=>{choose(e.target.value);select([])}}>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select>
 {['permissions','publish'].includes(action)&&<><label><input type="checkbox" checked={student} onChange={e=>S(e.target.checked)}/>学生可选</label><label><input type="checkbox" checked={teacher} onChange={e=>T(e.target.checked)}/>教师可引用</label></>}
 <button onClick={()=>load()}>刷新清单</button>
 <button onClick={()=>select(ids.length?[]:available.map(x=>x.id))}>{ids.length?'清空选择':'全选可操作课程'}</button>
 <button className="primary" disabled={!ids.length} onClick={()=>load(true)}>{labels[action]}（{ids.length}）</button></div>
 <p role="status">{busy?'处理中…':msg}</p>
 <div style={{maxHeight:'48vh',overflow:'auto'}}>
 {visible.map(x=><div key={x.id} style={{display:'flex',gap:10,alignItems:'baseline',borderTop:'1px solid #dae9e1',padding:'12px 0'}}>
 <input type="checkbox" aria-label={x.title} disabled={!allowed(x)} checked={ids.includes(x.id)} onChange={()=>select(ids.includes(x.id)?ids.filter(k=>k!==x.id):[...ids,x.id])}/>
 <details><summary style={{cursor:'pointer'}}><strong>{x.title}</strong> · {x.lessons.length} 课时 · {x.current?x.current.status==='draft'?'草稿':x.current.status==='archived'?'已归档':'已发布'+(x.current.selectable?' · 学生可选':'')+(x.current.reusable?' · 教师可引用':''):x.duplicate?'已有同名课程':x.missing.length?'待准备目录':'待导入'}</summary>
 <p>{x.subject} · {x.prior?'建议先学 '+x.prior:'无指定先修课'}</p>
 {x.links.map(v=><p key={v.url}><a href={v.url} target="_blank" rel="noreferrer">{v.title} ↗</a> · {v.preview?'曾验证预览播放':'请到原站核验'} · {v.scope}</p>)}
 {x.lessons.map(l=><p key={l.title}><b>{l.title}</b> · {l.note}（关联草稿 {l.questions} 题）</p>)}
 </details></div>)}</div></fieldset></details>
}

export function Prep({cid,sid,name}:{cid:string,sid:string,name:string}){
 const [result,show]=useState(''),[busy,lock]=useState(false)
 async function generate(cloud:boolean){
 if(cloud&&!confirm('将知识点与已授权资料交给当前模型辅助备课，可能产生费用。继续？'))return
 lock(true)
 try{
 const r=await api('/learning/courses/'+encodeURIComponent(cid)+'/tutor','POST',{skill_id:sid,level:3,mode:cloud?'cloud':'local',cloud_consent:cloud,question:'围绕'+name+'给出教学重点、一个课堂示例、容易混淆的概念和一道自检问题。'})
 show([r.model_called?r.explanation:'本地导读',...r.citations.map((c:{quote:string})=>c.quote),...r.hints].join('\n'))
 }catch(e){show((e as Error).message)}finally{lock(false)}
 }
 return <details><summary>备课参考 · {name}</summary><button type="button" disabled={busy} onClick={()=>generate(false)}>查看本地导读</button> <button type="button" disabled={busy} onClick={()=>generate(true)}>AI 辅助备课</button><p style={{whiteSpace:'pre-wrap'}}>{busy?'正在准备…':result}</p></details>
}
