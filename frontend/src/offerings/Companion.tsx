import {useState,useEffect} from 'react'
import {api} from '../api'
type Reference = {title:string,url:string,tip?:string}
export type Notes={qualityBatch?:number,hint?:string,extension?:string,deliverable?:string,second?:Reference,context:string,guide?:string,challenge?:string,reason?:string,workshop?:string,review?:string,issues?:string[],skill:string,title:string,note:string,question:string,answer:string,task:string,lab:string,solution:string,related:string,code?:string,video?:{tip?:string,scope?:string,probe?:string,pending?:boolean,b:string,p:number,title:string,url:string},reports:number}
type Group={id:string,title:string,enabled:boolean,items:Notes[]}
export function Companion({item:x,oid,lid,feedback}:{item:Notes,oid?:string,lid?:string,feedback:boolean}){
 const [video,start]=useState(false),[tab,set]=useState(0),[msg,say]=useState('')
 async function copy(value:string){try{await navigator.clipboard.writeText(value);say('已复制')}catch{say('请选中文字手动复制')}}
 const v=x.video
 return <section className="lesson-extra">
 <h3>{x.title}</h3><p>{x.note}</p>
 {v&&<div><strong>{v.scope||'分集参考'} · {v.title}</strong>{v.tip&&<p>{v.tip}</p>}
 <div className="sg-row">{v.probe!=='原站观看'&&<button type="button" onClick={()=>start(!video)}>{video?'收起播放器':'试播本节视频'}</button>}
 <a href={v.url} target="_blank" rel="noreferrer">前往哔哩哔哩 ↗</a></div>
 {video&&<iframe title={v.title} allowFullScreen referrerPolicy="no-referrer" style={{width:'100%',aspectRatio:'16 / 9',border:0}} src={'https://player.bilibili.com/player.html?bvid='+v.b+'&page='+v.p+'&autoplay=0'}/>}
  {x.second&&<p>配套讲解　<a href={x.second.url} target="_blank" rel="noreferrer">{x.second.title} ↗</a> {x.second.tip}</p>}
 <small>外部视频可能只覆盖部分内容，播放时可能需登录。若播放受限或分集有误，可前往原站观看。</small></div>}
 <div className="sg-row" style={{margin:'16px 0'}}>{['本节讲义','例题解析','动手实践'].map((label,i)=><button type="button" key={i} aria-pressed={tab===i} className={i===tab?'primary':''} onClick={()=>{set(i);say('')}}>{label}</button>)}</div>
 {tab===0?<><details><summary>课程背景</summary><p>{x.context}</p></details>
 {x.guide&&<><h4>{x.qualityBatch?'方法与示范':'本节拆解'}</h4><p style={{whiteSpace:'pre-line'}}>{x.guide}</p></>}<p>{x.related}</p><button type="button" onClick={()=>set(1)}>查看例题</button></>:tab===1?<><h3>{x.question}</h3>
 {x.hint&&<details><summary>先看提示</summary><p>{x.hint}</p></details>}<details><summary>展开解题思路</summary><p>{x.answer}</p></details>
  {x.challenge&&<><h3>换个情境试试</h3><p>{x.challenge}</p><details><summary>核对迁移题</summary><p>{x.reason}</p></details></>}
 <button type="button" onClick={()=>copy(x.title+'：'+x.question+' 请分步解释，并指出容易出错的条件。')}>复制提问</button></>:<>
 <h3>本节任务</h3><p>{x.task}</p>{x.workshop&&<><p style={{whiteSpace:'pre-line'}}>{x.workshop}</p><details><summary>参考结果与自查</summary>{!x.qualityBatch&&<p>{x.reason}</p>}<p>{x.review}</p></details></>}<button type="button" onClick={()=>copy(x.title+'\n'+[x.task,x.workshop].filter(Boolean).join('\n'))}>复制任务</button>
 {x.code&&<><h4>独立代码示例</h4><pre style={{overflowX:'auto'}}>{x.code}</pre><button type="button" onClick={()=>copy(x.code!)}>复制示例代码</button></>}
 <h3>课程综合案例</h3><p style={{whiteSpace:'pre-line'}}>{x.lab}</p><details><summary>核对案例思路</summary><p>{x.solution}</p></details>
 {x.extension&&<><p>{x.deliverable}</p><details><summary>核对进阶任务</summary><p>{x.extension}</p>
 <p>建议按 10 分自评。结论与依据 4 分，过程可复现 3 分，边界与局限 3 分。不计入测验成绩。</p></details></>}</>}
 {feedback&&oid&&lid&&<details style={{marginTop:14}}><summary>反馈本节问题</summary>{['视频无法播放','分集不匹配','讲义需修订'].map(issue=><button key={issue} type="button" onClick={async()=>{try{await api('/professional/feedback','POST',{offering:oid,lesson:lid,issue});say('已反馈给管理员')}catch(e){say((e as Error).message)}}}>{issue}</button>)}</details>}
 <p role="status">{msg}</p></section>
}
export function Quality({cid,refresh}:{cid?:string,refresh:()=>void}){
 const [q,search]=useState(''),[busy,wait]=useState(false)
 useEffect(()=>{void load()},[])
 const [data,set]=useState<Group[]>([]),[msg,say]=useState(''),[filter,select]=useState('全部')
 async function load(g?:Group){wait(true);try{
 if(g){if(!confirm((g.enabled?'暂停':'启用')+'《'+g.title+'》补充内容？对保留原始导读的班级和全校课程同时生效，不改变已学记录。'))return
 await api('/professional/supplements','PUT',{course:g.id,enabled:!g.enabled});refresh()}
 set(await api<Group[]>('/professional/supplements'));say('')
 }catch(e){say((e as Error).message)}finally{wait(false)}}
 const groups=data.filter(g=>!cid||g.id===cid)
 const all=groups.flatMap(g=>g.items)
 const matches=groups.map(g=>{
 const items=g.items.filter(x=>{
   if(!(g.title+x.title).toLowerCase().includes(q.trim().toLowerCase()))return false
   switch(filter){
    case '缺少分集': return !x.video
    case '拓展参考': return x.video?.scope==='拓展参考'
    case '有配套讲解': return !!x.second
    case '原站观看': return x.video?.probe==='原站观看'
    case '有反馈': return x.reports>0
    default: return true
   }
 })
 return {g,items}
 }).filter(row=>row.items.length>0)
 return <fieldset disabled={busy} className="sg-box">
 <h3>{cid?groups[0]?.title||'本课程':'内置课程'} · 讲义与视频</h3>
 <p role="status">{busy?'正在加载…':msg}</p>
 <p>共 {all.length} 课时 · 讲义 {all.filter(x=>x.guide||x.note).length} 节 · 视频入口 {all.filter(x=>x.video).length} 节 · 缺少视频 {all.filter(x=>!x.video).length} 节 · 历史反馈 {all.reduce((n,x)=>n+x.reports,0)} 条</p>
 <small>按内置资料统计，含已暂停内容。视频入口仅表示已配置，实际播放请逐节试播。</small>
 <p>安装后自动补充保留原始导读的课时。开关仅控制补充内容，原讲义和教师编辑保持不变。</p>
 <div className="sg-row"><input placeholder="搜索内置课程或课时" value={q} onChange={e=>search(e.target.value)}/><select value={filter} aria-label="资源类型" onChange={e=>select(e.target.value)}>{['全部','缺少分集','拓展参考','有配套讲解','原站观看','有反馈'].map(x=><option key={x}>{x}</option>)}</select>
 <button onClick={()=>load()}>刷新统计</button></div>
 <div style={{maxHeight:'52vh',overflow:'auto'}}>{!busy&&!matches.length&&<p>没有匹配的内置课时，请调整筛选或查看所有课程。</p>}{matches.map(({g,items})=>{
 return items.length?<details key={g.id}><summary>{g.title} · 分集 {g.items.filter(x=>x.video).length}/{g.items.length} · {g.enabled?'已启用':'已暂停'}</summary>
 <button onClick={()=>load(g)}>{g.enabled?'暂停补充内容':'启用补充内容'}</button>
 {items.map(x=><details key={x.skill}><summary>{x.title} · {x.video?(x.video.scope||x.video.probe||'已有分集'):'待补视频'} · 反馈 {x.reports}</summary>{x.issues?.map(i=><p key={i}>{i}</p>)}<Companion item={x} feedback={false}/></details>)}</details>:null})}</div></fieldset>
}
